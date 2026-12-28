#include "launch_ledger.h"
#include <cassert>
using cp::LaunchLedger;
int main() {
  LaunchLedger l;
  auto rejects = [](auto f) {
    try { f(); } catch (const std::logic_error &) { return true; }
    return false;
  };
  assert(rejects([&] { l.Write(3, 0, {}); }));
  l.Write(1, 2, {0,0});
  assert(rejects([&] { l.Csv(); }));
  assert(rejects([&] { l.Write(1, 2, {}); }));
  assert(rejects([&] { l.Write(3, 2, {}); }));
  l.Write(4, 3, {0,0});
  assert(!l.open() && !l.completed && !l.elapsed && !l.latency);
  assert(l.Csv().find("1,aborted,2,,3,0;0,0;0") != std::string::npos);
  l.Write(1, 4, {1,2});
  l.Write(2, 7, {});
  assert(rejects([&] { l.Write(2, 7, {}); }));
  assert(rejects([&] { l.Write(3, 6, {}); }));
  l.Write(3, 14, {7,9});
  assert(l.completed == 1 && l.elapsed == 10 && l.latency == 3);
  l.Write(1, 14, {7,9});
  l.Write(2, 14, {});
  l.Write(3, 30, {8,15});
  assert(l.completed == 2 && l.elapsed == 26 && l.latency == 3);
  assert(l.Csv().find("3,ok,14,14,30,7;9,8;15") != std::string::npos);
}
