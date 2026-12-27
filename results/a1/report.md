# A1: Baseline Measurement and Reproducibility

## 1. Objective

本實驗旨在建立 FORMOSA GPGPU 原始架構的效能基準，
並驗證相同軟體版本、模擬器組態及輸入條件下，
效能統計資料是否具有可重現性。

實驗結果將作為後續 A2 Kernel Elapsed Cycles
與 A3 Multi-SM Scaling 研究的比較基礎。

## 2. Experimental Environment

### 2.1 Software Versions

| Item | Version |
|---|---|
| FORMOSA Commit | 8cfb9d9788acb808349ea19f29c368241af3bbe4 |
| Docker Engine | 29.10.2 |
| xmake | 3.0.4 |
| Build Mode | Release |
| Workflow | OpenCL |
| Simulator | simtix.pipelined_sm |
| Formosa LLVM | f5837fa686b00a2dc4c8cdf79b900b39189e8fdb |
| Formosa PoCL | 5d5b8b9e6184938bfe1a5817a48d3e6d8c5fb415 |
| Formosa Mesa | a3dc4c344de16e4f7a016030415c343b0bceaaa5 |

Docker Image Digest:

    sha256:a443b4248538a1fee79bb797a50a432bf1ea5ca84841057c88179a687e7a1573

Flake Lock SHA-256:

    a37f135aea8b61f670102817cb61f224393f58872ece60041f747dff9c6c2ecb

### 2.2 Host Resource Configuration

| Item | Configuration |
|---|---|
| Host CPU | Intel Core i5-12500H |
| WSL2 Memory Limit | 2 GB |
| WSL2 Processors | 4 |
| WSL2 Swap | 2 GB |
| Container Memory Limit | 1500 MiB |
| Container Memory + Swap | 2500 MiB |
| Container CPU Quota | 2 |
| Parallel Test Jobs | 1 |

完整環境資訊另記錄於 results/versions.txt。

## 3. Experimental Methodology

### 3.1 Initial Verification

正式量測前，先執行 CI Benchmark 子集，
確認 OpenCL Runtime、Simtix 與相關軟體堆疊可以正常運作。

最初測試因 Docker 容器缺少 /tmp 目錄而失敗。

建立 /tmp 並設定權限為 1777 後，
CI 測試成功通過全部 9 個案例。

此項修正不需要修改 FORMOSA 原始碼。

### 3.2 Baseline Measurement

在相同實驗條件下執行兩次完整 Benchmark Suite。

Run 1:

    xmake perf -j1 -o results/a1/run1

Run 2:

    xmake perf -j1 -o results/a1/run2

使用獨立的輸出目錄保存兩次實驗資料，
避免後續測試覆寫先前的結果。

## 4. Experimental Results

### 4.1 Benchmark Validation

| Item | Run 1 | Run 2 |
|---|---:|---:|
| Total Cases | 84 | 84 |
| Passed Cases | 84 | 84 |
| Failed Cases | 0 | 0 |
| Pass Rate | 100% | 100% |
| Test Execution Time (s) | 1172.232 | 1238.389 |
| Wall Time (s) | 1178.852 | 1245.327 |

兩次完整測試皆成功通過所有 Benchmark。

### 4.2 Reproducibility Verification

使用 compare.py 比較兩次測試的 result.json。

比較內容包含：

- FORMOSA Commit
- Schema Version
- SM Configuration
- Benchmark Case Metadata
- Input Information
- Collected Performance Metrics

| Item | Result |
|---|---:|
| Compared Cases | 84 |
| Compared Metric Fields | 17220 |
| Total Differences | 0 |
| Agreement of Compared Metric Fields | 100% |

兩次實驗中的所有已比較效能統計欄位均一致。

differences.csv 僅包含標題列，
表示未偵測到需要記錄及解釋的欄位差異。

本次比較未將 Host Wall Time 及個別 CI 執行識別資訊
作為必須完全相同的模擬效能統計欄位。

本次完整測試未排除任何已收集的 Benchmark 案例。

### 4.3 Host Wall Time

Run 1 Wall Time: 1178.852 seconds

Run 2 Wall Time: 1245.327 seconds

Difference: 66.475 seconds

Relative Difference: approximately 5.64%

Host Wall Time 存在差異，但所有已比較的
模擬器效能統計欄位仍然一致。

因此，Host Wall Time 的差異不能直接解讀為
被模擬 GPGPU 架構的效能差異。

本實驗未進一步量測造成 Host Wall Time 差異的具體原因。

## 5. Baseline Dataset

使用 create_baseline.py 從 Run 1 的 result.json
產生 baseline.csv。

CSV 包含以下欄位：

| Field | Description |
|---|---|
| case | Benchmark case identifier |
| config | Benchmark configuration |
| input_hashes | SHA-256 identifier of sorted case metadata |
| active_cycles | Pipelined core active cycle counter |
| collect_queue_full_stall_cycles | Collect queue full stall cycle counter |

其中 input_hashes 使用排序後的 Case Metadata JSON
計算 SHA-256，確保相同案例資訊能產生相同識別值。

### 5.1 Metric Sources

Active Cycles:

    System.PipelinedSM0.PipelinedCore.active_cycles

Collect Queue Full Stall Cycles:

    System.PipelinedSM0.PipelinedCore.collect_queue_full_stall_cycles

官方 collect_opencl_stats.py 已提供 active_cycles 的別名，
但未提供 collect_queue_full_stall_cycles 的簡短別名。

因此，資料整理程式使用完整的 dotted path
取得 Collect Queue Full Stall Cycles。

### 5.2 Baseline Data Examples

| Benchmark | Active Cycles | Collect Queue Full Stall Cycles |
|---|---:|---:|
| Activation | 189227 | 1896 |
| Attention | 4834669 | 120760 |
| Batched GEMM | 40151 | 820 |
| Bias ReLU | 11945 | 177 |
| Conv2D | 121942 | 1601 |

baseline.csv 共包含 84 筆實驗資料，
加上標題列，總計 85 行。

所有 84 個案例皆具有指定的 Collect Queue Counter，
未使用預設零值取代缺失資料。

## 6. Conclusion

在固定 FORMOSA 版本、Docker Image、工具鏈、
模擬架構與 Benchmark 條件下，
兩次完整實驗皆通過全部 84 個 Benchmark。

比較 17220 個效能統計欄位後，
未發現任何差異。

本結果支持目前指定實驗條件下的可重現性，
並建立後續 Kernel Elapsed Cycles 與 Multi-SM
效能研究所需的 Baseline。

本階段僅建立及驗證效能基準，
尚未對 FORMOSA GPU 微架構進行最佳化或功能修改。

## 7. Artifacts

- results/versions.txt
- results/a1/run1/result.json
- results/a1/run2/result.json
- results/a1/run1.log
- results/a1/run2.log
- results/a1/compare.py
- results/a1/create_baseline.py
- results/a1/differences.csv
- results/a1/baseline.csv
- results/a1/report.md
