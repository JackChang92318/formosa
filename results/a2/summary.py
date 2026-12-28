from pathlib import Path
from statistics import median
import csv, json
p=Path("results/a2")
cols=['cycles_per_s','warp_instr_per_s']
samples={}
with (p/'individual.csv').open('x') as f:
    w=csv.writer(f)
    w.writerow(['case','trial','sim_cycles','total_instret','sim_wall_seconds',*cols])
    for i in range(1,6):
        d=json.loads((p/f'speed{i}/result.json').read_text())
        for n,m in sorted(d['metrics'].items()):
            s=m['sim_wall_seconds']
            x,y=m['sim_cycles'],m['total_instret']
            rates=x/s,y/s
            w.writerow([n,i,x,y,s,*rates])
            samples.setdefault(n,[]).append(rates)
assert len(samples)==9
with (p/'speed.csv').open('x') as f:
    w=csv.writer(f)
    w.writerow(['case']+[c+'_'+r for c in cols for r in ['median','min','max']])
    for name,rows in sorted(samples.items()):
        assert len(rows)==5
        w.writerow([name]+[func(col) for col in zip(*rows) for func in (median,min,max)])
