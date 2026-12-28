// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <cstdint>
#include <optional>
#include <sstream>
#include <stdexcept>
#include <vector>

namespace cp {

// Write-only CP register ABI shared with fw/cp_defs.h.
class LaunchLedger {
 public:
  using Counts = std::vector<int64_t>;
  enum Event : uint64_t { Start = 1, FirstEnqueue, End, Abort };
  struct Launch {
    uint64_t start;
    std::optional<uint64_t> first;
    Counts before;
  };

  bool open() const { return pending_.has_value(); }
  uint64_t elapsed = 0, latency = 0, completed = 0;

  void Write(uint64_t event, uint64_t cycle, const Counts &active) {
    if (cycle < last_) throw std::logic_error("CP time reversed");
    last_ = cycle;
    if (event == Start) {
      if (open()) throw std::logic_error("overlapping kernel starts");
      pending_ = Launch{cycle, std::nullopt, active};
      return;
    }
    if (!open()) throw std::logic_error("kernel event without start");
    auto &launch = *pending_;
    if (event == FirstEnqueue && !launch.first) {
      launch.first = cycle;
      return;
    }
    if (event == End && launch.first) {
      elapsed += cycle - launch.start;
      latency += *launch.first - launch.start;
      ++completed;
    } else if (event != Abort || launch.first) {
      throw std::logic_error("invalid kernel event order");
    }
    rows_ << ++index_ << (event == End ? ",ok," : ",aborted,")
          << launch.start << ',';
    if (launch.first) rows_ << *launch.first;
    rows_ << ',' << cycle << ',';
    Append(launch.before);
    rows_ << ',';
    Append(active);
    rows_ << '\n';
    pending_.reset();
  }

  std::string Csv() const {
    if (open()) throw std::logic_error("unclosed kernel interval");
    return "launch,status,start_cycle,first_enq_cycle,end_cycle,"
           "active_cycles_start,active_cycles_end\n" + rows_.str();
  }

 private:
  void Append(const Counts &counts) {
    for (size_t i = 0; i < counts.size(); ++i)
      rows_ << (i ? ";" : "") << counts[i];
  }
  uint64_t last_ = 0, index_ = 0;
  std::optional<Launch> pending_;
  std::ostringstream rows_;
};

}  // namespace cp
