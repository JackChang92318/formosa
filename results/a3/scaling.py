"""Compute course columns plus separately reported efficiency and window utilization."""
from pathlib import Path
import hashlib,json,csv,statistics,tomllib
p=Path("results/a3")
runs={i:json.loads((p/f'sm{i}/result.json').read_text()) for i in (1,2,4)}
names=sorted(runs[1]['suite']['cases'])
assert set(names)==set(Path('results/a2/ci-cases.txt').read_text().splitlines())
keys=['l2_hit_rate','dram_read_bytes','dram_write_bytes','dram_kernel_read_bytes','dram_kernel_write_bytes','dram_bytes_per_cycle']
rows=[]
detail=[]
for n in names:
    baseline=runs[1]['metrics'][n]['kernel_elapsed_cycles']
    for i,r in runs.items():
        assert r['commit']=='7ba710c1cc5c586f6a58f78f39c14259c5912fd2'
        assert r['suite']==runs[1]['suite']
        assert r['run']['runner_inputs']['0']['sha256']==hashlib.sha256((p/f'sm{i}.lua').read_bytes()).hexdigest()
        m=r['metrics'][n]
        assert m['num_sm']==i
        folder=p/f'sm{i}'/n
        t=tomllib.loads((folder/'stats.toml').read_text())['System']
        l2=t['L2Cache']
        h,miss=[l2[k]['val'] for k in ('total_hits','total_misses')]
        assert m['l2_hit_rate']==100*h/(h+miss)
        events=list(csv.DictReader((folder/'launches.csv').open()))
        elapsed=sum(int(e['end_cycle'])-int(e['start_cycle']) for e in events)
        assert elapsed==m['kernel_elapsed_cycles']
        active=[0]*i
        for e in events:
            start,end=([int(x) for x in e['active_cycles_'+k].split(';')] for k in ['start','end'])
            for j in range(i):
                active[j]+=end[j]-start[j]
        for k in keys[1:5]:
            assert m[k]==t[k]['val']
        assert m[keys[-1]]==(m[keys[3]]+m[keys[4]])/elapsed
        assert m['all_sm_total_instret']==sum(t[f'PipelinedSM{j}']['PipelinedCore']['total_instret']['val'] for j in range(i))
        for cache in ['DCache','ICache']:
            for k in ['total_hits','total_misses']:
                assert m['all_sm_'+cache.lower()+'_'+k]==sum(t[f'PipelinedSM{j}'][cache][k]['val'] for j in range(i))
        speed=baseline/elapsed
        rows.append([n,i,speed]+[m[k] for k in keys])
        detail.append([n,i,elapsed,m['kernel_launch_latency_cycles'],speed/i,sum(active)/(elapsed*i),';'.join(map(str,active)),m['all_sm_total_instret'],h,miss])
for filename,header,body in [
    ('scaling.csv',['case','num_sm','speedup']+keys,rows),
    ('utilization.csv',['case','num_sm','elapsed','launch_latency','efficiency','utilization','active_per_sm','warp_instructions','l2_hits','l2_misses'],detail)]:
    with (p/filename).open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(header)
        writer.writerows(body)
for i in runs:
    speeds=[row[2] for row in rows if row[1]==i]
    print(i,statistics.geometric_mean(speeds),min(speeds),max(speeds),sum(s<1 for s in speeds))
for j,n in enumerate(names):
    print(n.split('/')[0],*[tuple(round(x,3) for x in (r[2],d[2],d[3],d[5],r[3],r[-1],r[6]+r[7])) for r,d in zip(rows[3*j:3*j+3],detail[3*j:3*j+3])])
