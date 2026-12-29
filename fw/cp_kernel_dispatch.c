/*
 * SPDX-FileCopyrightText: 2026 CASLab, National Cheng Kung University
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#include "cp_kernel_dispatch.h"

#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#include "cp_cache.h"
#include "cp_completion.h"
#include "cp_context.h"
#include "cp_defs.h"
#include "cp_hwinfo.h"
#include "cp_lmem_allocator.h"
#include "cp_log.h"
#include "cp_moving_average.h"
#include "cp_panic.h"
#include "cp_stack_remap.h"
#include "cp_wgi_buffer.h"

/* clang-format off */
#include "FreeRTOS.h" // IWYU pragma: keep
#include "task.h"
/* clang-format on */

static int wait_for_stack_remap_slot(volatile struct sm_mmio *sm,
                                     uint64_t stack_base, int *slot) {
  int status;
  do {
    status = cp_stack_remap_configure(sm, stack_base, slot);
    if (status == kCpStackRemapFull) {
      taskYIELD();
    }
  } while (status == kCpStackRemapFull);
  return status;
}

static void signal_kernel_failure(KernelDispatchPacket *packet,
                                  FsaCompletionResult result) {
  FsaKernelStatus status = {
      .mcause = 0,
      .mepc = 0,
      .mtval = 0,
  };
  if (packet->kernel_status != 0) {
    memcpy((void *)packet->kernel_status, &status, sizeof(status));
  }
  cp_publish_completion(packet->completion_token, result);
}

static bool valid_kernel_dispatch_packet(const KernelDispatchPacket *packet) {
  const uint16_t flags = packet->dim_reserved0;
  const uint16_t allowed_flags = FSA_KERNEL_DISPATCH_DIM_MASK |
                                 FSA_KERNEL_DISPATCH_HAS_PRINTF_META |
                                 FSA_KERNEL_DISPATCH_STACK_REMAP;
  const uint16_t dim = flags & FSA_KERNEL_DISPATCH_DIM_MASK;
  if (dim < 1 || dim > 3 || (flags & ~allowed_flags) != 0) return false;
  return packet->local_size_x != 0 && packet->local_size_y != 0 &&
         packet->local_size_z != 0 && packet->num_groups_x != 0 &&
         packet->num_groups_y != 0 && packet->num_groups_z != 0;
}

static inline bool update_id(int num_x, int num_y, int num_z, int *x, int *y,
                             int *z) {
  (*z)++;
  if (*z < num_z) {
    return true;
  }
  *z = 0;
  (*y)++;
  if (*y < num_y) {
    return true;
  }
  *y = 0;
  (*x)++;
  if (*x < num_x) {
    return true;
  }
  return false;
}

/**
 * @brief Try to find a free SM and allocate local memory on it if needed.
 *
 * @param local_mem_size The size of local memory to allocate for this SM, or 0
 * if no local memory is needed.
 * @param smp Output pointer to store the allocated SM's MMIO pointer.
 * @param sm_id_out Output pointer to store the allocated SM's ID.
 * @param local_mem_base_out Output pointer to store the base address of the
 * allocated local memory (valid only if local_mem_size > 0).
 * @return true if an SM is successfully allocated, false if no SM is available
 * or local memory allocation fails.
 */
static bool sm_alloc(uint64_t local_mem_size, volatile struct sm_mmio **smp,
                     size_t *sm_id_out, uint64_t *local_mem_base_out) {
  static size_t prev_sm_id = 0;
  for (size_t i = 0; i < g_num_sm; i++) {
    size_t sm_id = (prev_sm_id + i) % g_num_sm;
    volatile struct sm_mmio *sm = sm_mmio_at((unsigned)sm_id);
    DPRINTF("[D]SMCheck:%zu %lu(%p)\r\n", sm_id, sm->ENQ_VALID, &sm->ENQ_VALID);
    if (!sm->ENQ_VALID) {
      // Found an available SM. Try to allocate local memory if needed.
      uint64_t local_mem_base = 0;
      if (local_mem_size != 0 &&
          cp_lmem_allocator_alloc(sm_id, local_mem_size, &local_mem_base) !=
              0) {
        // Failed to allocate local memory on this SM. Try the next one.
        DPRINTF("[D]SMLmemAllocFail:%zu\r\n", sm_id);
        continue;
      }
      DPRINTF("[D]SMAlloc: SM%zu, local_mem_size=%lu, local_mem_base=0x%lx\r\n",
              sm_id, local_mem_size, local_mem_base);
      *smp = sm;
      *sm_id_out = sm_id;
      *local_mem_base_out = local_mem_base;
      prev_sm_id = (sm_id + 1) % g_num_sm;
      return true;
    }
  }
  return false;
}

/* CPU 透過 OpenCL 要求 GPU 執行 Kernel 時，CP 會收到一份 KernelDispatchPacket。
 * 可以把它想像成 CPU 交給 GPU 的工作訂單，裡面包含:
 * 要執行的 Kernel 程式位址。
 * Work-group 的數量。
 * 每個 Work-group 的大小。
 * Kernel 的參數。
 * Local Memory 的需求。
 * 完成工作的通知資訊。
 * 而 handle_kernel_dispatch_packet()
 * 就是負責處理這份訂單的函式，正是我們未來新增 start 計時事件的位置。*/
void handle_kernel_dispatch_packet(KernelDispatchPacket *packet) {
  /* 在 Kernel Dispatch 的最前面記錄 START，確保包含：
   *  Packet Validation
   * Cache Invalidation
   *  Kernel State Allocation
   * Work-group 資源準備
   * 如果 Packet Validation 失敗，就發出 ABORT 關閉計時區間。 */
  cp_kernel_event(kKernelEventStart);

  /* 這段負責檢查 CPU 傳來的工作是否符合 GPU
   * 的執行條件，如果不符合，就直接拒絕執行。 這也是為什麼 A2 需要 abort
   * 事件。因為我們在函式入口就開始計時，如果 Kernel
   * 不合法而直接返回，我們必須關閉計時區間。*/
  if (!valid_kernel_dispatch_packet(packet)) {
    cp_kernel_event(kKernelEventAbort);
    signal_kernel_failure(packet, kFsaKernelCompletionBadDimension);
    return;
  }

  int kid = -1;

  /* L1 D-caches are not coherent with each other. With several SMs, a launch
   * must not observe lines that a previous kernel overwrote from another SM,
   * so drop every SM's D-cache before any work-group starts. They hold no
   * dirty lines: several SMs require write-through L1s, as line write-backs
   * would lose other SMs' updates. A single L1 needs nothing. */
  if (g_num_sm > 1) {
    cp_cache_operation_start_and_wait(0, 0, kCacheOpInvalidate,
                                      kCacheTargetDCache);
  }

  /* GPU 需要保存 Kernel 的執行進度，因此 CP 會分配一個 Kernel State
   * Buffer，可以把它想像成一張工作進度紀錄表。 kid:Kernel State Buffer 的編號
   * in_use:這個紀錄是否正在使用
   * completion_token:完成通知的識別資訊
   * wg_left:剩餘尚未完成的 Work-group 數量
   * result:Kernel 執行結果
   * status:Kernel 執行狀態
   */
  DPRINTF("[D]KallocStart\r\n");
  CP_WAIT_UNTIL((kid = cp_kernel_state_buf_alloc()) >= 0);
  DPRINTF("[D]KallocEnd:%d\r\n", kid);

  struct WGInfo wginfo = {0};

  int num_x = packet->num_groups_x;
  int num_y = packet->num_groups_y;
  int num_z = packet->num_groups_z;

  kernel_state_buf[kid].in_use = 1;
  kernel_state_buf[kid].completion_token = packet->completion_token;

  /* 有一個三維的 Work-group 配置：wg_left = num_x * num_y * num_z
   * 每當一個 Work-group 完成，wg_left 就會減少 1。
   * 當它變成 0 時，CP 就知道整個 Kernel 的 Work-group 都完成了(end)。
   */
  kernel_state_buf[kid].wg_left = num_x * num_y * num_z;
  kernel_state_buf[kid].result = FSA_COMPLETION_RESULT_SUCCESS;
  kernel_state_buf[kid].status = (FsaKernelStatus){0};

  if (kernel_state_buf[kid].wg_left == 0) {
    /* 提前返回路徑都會產生ABORT事件 */
    cp_kernel_event(kKernelEventAbort);
    signal_kernel_failure(packet, kFsaKernelCompletionBadDimension);
    cp_kernel_state_buf_free(kid);
    return;
  }

  DPRINTF("[D]Kstate kid=%d wg_left=%u compl=0x%lx status=0x%lx\r\n", kid,
          kernel_state_buf[kid].wg_left,
          (unsigned long)kernel_state_buf[kid].completion_token,
          packet->kernel_status);
  wginfo.dim = packet->dim_reserved0 & FSA_KERNEL_DISPATCH_DIM_MASK;
  wginfo.local_size[0] = packet->local_size_x;
  wginfo.local_size[1] = packet->local_size_y;
  wginfo.local_size[2] = packet->local_size_z;
  wginfo.num_groups[0] = num_x;
  wginfo.num_groups[1] = num_y;
  wginfo.num_groups[2] = num_z;
  wginfo.global_offset[0] = packet->global_offset_x;
  wginfo.global_offset[1] = packet->global_offset_y;
  wginfo.global_offset[2] = packet->global_offset_z;
  wginfo.num_threads = (uint32_t)packet->local_size_x *
                       (uint32_t)packet->local_size_y *
                       (uint32_t)packet->local_size_z;
  wginfo.trampoline = packet->kernel_trampoline;
  if ((packet->dim_reserved0 & FSA_KERNEL_DISPATCH_HAS_PRINTF_META) != 0) {
    FsaKernelDispatchPrintfMeta printf_meta;
    memcpy(&printf_meta, (const void *)packet->kernarg_address,
           sizeof(printf_meta));
    wginfo.printf_buffer = printf_meta.printf_buffer;
    wginfo.printf_buffer_position = printf_meta.printf_buffer_position;
    wginfo.printf_buffer_capacity = printf_meta.printf_buffer_capacity;
    wginfo.reserved0 = 0;
    wginfo.kargs = packet->kernarg_address + sizeof(printf_meta);
  } else {
    wginfo.printf_buffer = 0;
    wginfo.printf_buffer_position = 0;
    wginfo.printf_buffer_capacity = 0;
    wginfo.reserved0 = 0;
    wginfo.kargs = packet->kernarg_address;
  }
  wginfo.stack_size = PER_THREAD_STACK_SIZE;
  wginfo.local_memory_size = packet->local_mem_size;

  /* 當 CPU 要求 GPU 執行一個 Kernel，CP 必須將其中的所有 Work-group 分派出去。
   * 每次迴圈處理一個 Work-group，直到所有 Work-group 都被分派出去。
   */
  int x = 0, y = 0, z = 0;
  /* Iterate through all wg id */
  do {
    wginfo.wg_id[0] = x;
    wginfo.wg_id[1] = y;
    wginfo.wg_id[2] = z;

    int wbid = -1;

    // 如果目前沒有可用的 Work-group Buffer，CP
    // 就需要等待資源釋放，是一種資源不足造成的等待。
    CP_WAIT_UNTIL((wbid = cp_wgi_buf_alloc()) >= 0);
    wgi_buf[wbid].kid = kid;
    wgi_buf[wbid].wbid = wbid;

    /* kernel_state_buf:記錄整個 Kernel 的執行進度
     * wgi_buf:記錄個別 Work-group 的執行資訊
     */
    wgi_buf[wbid].kernel_status_ptr = packet->kernel_status;

    memcpy(&wgi_buf[wbid].wginfo, &wginfo, sizeof(wginfo));

    DPRINTF("[D]WGI slot=%d kid=%d wbid=%d entry=0x%lx kargs=0x%lx\r\n", wbid,
            kid, wbid, packet->kernel_object, wginfo.kargs);

    /* Launch */
    /* sm 並不是一般的資料結構，而是對應 SM 的 MMIO 暫存器。*/
    /* volatile 告訴
     * Compiler，這些存取具有不能任意省略的副作用，因此不能像一般記憶體變數一樣將存取最佳化掉，他本身不等於
     * Memory Fence，不能單獨保證所有硬體存取順序。*/
    volatile struct sm_mmio *sm = sm_mmio_at(0);
    size_t sm_id = 0;
    uint64_t local_mem_base = 0;
    DPRINTF("[D]ENQStart\r\n");
    CP_WAIT_UNTIL(
        sm_alloc(wginfo.local_memory_size, &sm, &sm_id, &local_mem_base));
    DPRINTF("[D]ENQEnd\r\n");

    wgi_buf[wbid].smid = sm_id;
    wgi_buf[wbid].wginfo.local_memory_base = local_mem_base;
    wgi_buf[wbid].wginfo.stack_base =
        STACK_BASE +
        wbid * cp_hwinfo_threads_per_core(sm_id) * PER_THREAD_STACK_SIZE;

    if ((packet->dim_reserved0 & FSA_KERNEL_DISPATCH_STACK_REMAP) != 0) {
      int stack_remap_slot = -1;
      int stack_remap_status = wait_for_stack_remap_slot(
          sm, wgi_buf[wbid].wginfo.stack_base, &stack_remap_slot);
      if (stack_remap_status != kCpStackRemapOkay) {
        cp_panic(
            "Invalid stack remap configuration for SM %lu, "
            "stack base 0x%lx",
            (unsigned long)sm_id,
            (unsigned long)wgi_buf[wbid].wginfo.stack_base);
      }
      wgi_buf[wbid].stack_remap_slot = stack_remap_slot;
    }

    /* ENQ_KERNEL_PC:Kernel 程式入口位址
     * ENQ_INFO_PTR:Work-group 資訊位址
     * ENQ_NUM_THREADS:Work-group 的 Thread 數量
     * ENQ_VALID:通知 SM 有新的工作
     */
    sm->ENQ_KERNEL_PC = packet->kernel_object;
    sm->ENQ_INFO_PTR = (uint64_t)&wgi_buf[wbid];
    sm->ENQ_NUM_THREADS = wginfo.num_threads;
    asm volatile("fence w, w" ::: "memory");

    /* 整個 Kernel 可能包含很多 Work-group，但 first_enq 只能記錄一次。
     * "x == 0 && y == 0 && z == 0"，代表正在分派迴圈中的第一個 Work-group。
     */
    if (x == 0 && y == 0 && z == 0) {
      cp_kernel_event(kKernelEventFirstEnq);
    }

    sm->ENQ_VALID = 1;

  } while (update_id(num_x, num_y, num_z, &x, &y, &z));
}
