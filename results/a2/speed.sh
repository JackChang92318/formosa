set -eu
source results/a2/env.sh
task=(/nix/store/*-busybox-*/bin/taskset)
test "${#task[@]}" = 1
mkdir -p /tmp/affinity
ln -s "${task[0]}" /tmp/affinity/taskset
export PATH="/tmp/affinity:$PATH"
command -v taskset
taskset -c 2 python3 -c 'import os; print(os.sched_getaffinity(0)); assert os.sched_getaffinity(0)=={2}'
grep -m1 'model name' /proc/cpuinfo
for k in 1 2 3 4 5; do
  out=results/a2/speed$k
  test ! -e "$out"
  while true; do
    read -r load rest < /proc/loadavg
    echo "load $k $(date -Is) $load"
    if awk -v n="$load" 'BEGIN {exit !(n<0.5)}'; then break; fi
    sleep 10
  done
  echo "start $k $(date -Is) $load"
  taskset -c 2 xmake perf -j1 --ci -o "$out"
  echo "done $k $(date -Is) exit=$?"
done
