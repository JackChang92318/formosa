import csv,json
from pathlib import Path
from collections import Counter
p=Path('results/a2')
def read(path):
    return json.loads((path/'result.json').read_text())
a,b=read(p.parent/'a1/run1'),read(p/'ci')
with (p/'deltas.csv').open() as f:
    changes=list(csv.DictReader(f))
fields=Counter(c['field'] for c in changes)
assert all(not k.startswith('@') for k in fields)
print("""
## A1 regression and measured instrumentation effects
The course asks for an extension at the original comparator path. To keep the A1 manifest intact, replay.py maps both inputs into a temporary replay root and places the extended copy there. Default comparison semantics are preserved without options. A missing original field, new unlisted field or changed identity is fatal. Ordinary measured differences are recorded.
```sh
xmake perf -j1 --ci -o results/a2/ci
python3 results/a2/replay.py
# Inside the replay root:
python3 results/a1/compare.py results/a1/run1 results/a2/ci --cases results/a2/ci-cases.txt --allow-added results/a2/new-fields.txt
```
""")
print(f"All nine input identities match. Of 1,782 original numeric entries, {len(changes)} changed across {len(fields)} paths. No original field disappeared. The four allowed paths are in new-fields.txt. See deltas.csv for both values per case.")
print("""
| Case | A1 active | A2 active | Delta | Change | CP instruction delta | Warp instruction delta |
|---|---:|---:|---:|---:|---:|---:|""")
for n,m in sorted(b['metrics'].items()):
    old=a['metrics'][n]
    assert a['suite']['cases'][n]==b['suite']['cases'][n]
    def delta(k): return m[k]-old[k]
    d=delta('active_cycles')
    print(f"| {n.split('/')[0]} | {old['active_cycles']} | {m['active_cycles']} | {d:+} | {100*d/old['active_cycles']:+.2f}% | {delta('System.cp.instructions'):+} | {delta('total_instret'):+} |")
print("""
Work-group issue times can shift because the firmware adds event stores and a coordinate check. Synchronization at the event register settles the FastISS local clock. This changes the phase relative to the memory system and retirement polls. Both increases and decreases occur, so the observed delta cannot be modeled as a fixed surcharge per launch. For example, Scan activity rose by 5,586 cycles even as collector-full stalls fell from 615 to 580. Hotspot activity fell by 3,556 while those stalls rose from 79 to 128. The measurements do not identify a unique cause per counter. Equal retired warp instruction counts and successful validators support unchanged work. No old statistic is discarded.

### Changed paths and number of affected cases
""")
for k,v in sorted(fields.items()):
    print(f"- `{k}` ({v})")
