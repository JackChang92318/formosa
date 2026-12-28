"""Audit raw per-launch samples independently of the modeled counters."""
import csv
import json
import sys
import tomllib
from pathlib import Path

def verify(directory, count):
    suite = json.loads((directory/'result.json').read_text())
    expected = set((Path(__file__).parent/'ci-cases.txt').read_text().splitlines())
    assert set(suite['metrics']) == set(suite['suite']['cases']) == expected
    for name in sorted(expected):
        case = directory/name
        meta = json.loads((case/'case.json').read_text())
        assert meta['passed'] and meta['name']==name and meta['sim_wall_seconds']>0
        metrics = suite['metrics'][name]
        assert metrics['sim_wall_seconds']==meta['sim_wall_seconds']
        system = tomllib.loads((case/'stats.toml').read_text())['System']
        cp = system['cp']
        assert metrics['sim_cycles']==system['sim_cycles']['val']
        for key in ['kernel_launches','kernel_elapsed_cycles','kernel_launch_latency_cycles']:
            assert metrics[key]==cp[key]['val']
        rows = list(csv.DictReader((case/'launches.csv').open()))
        assert len(rows)==metrics['kernel_launches']>=1
        elapsed=latency=previous=0
        last=[0]*count
        for i,row in enumerate(rows,1):
            assert int(row['launch'])==i and row['status']=='ok'
            start,first,end=(int(row[k+'_cycle']) for k in ('start','first_enq','end'))
            assert previous<=start<=first<=end<=metrics['sim_cycles']
            before,after=([int(v) for v in row['active_cycles_'+k].split(';')] for k in ('start','end'))
            assert len(before)==len(after)==count
            assert all(z<=x<=y and y-x<=end-start for z,x,y in zip(last,before,after))
            last,previous=after,end
            elapsed+=end-start
            latency+=first-start
        assert elapsed==metrics['kernel_elapsed_cycles']<=metrics['sim_cycles']
        assert latency==metrics['kernel_launch_latency_cycles']
        assert all(v<=system[f'PipelinedSM{i}']['PipelinedCore']['active_cycles']['val'] for i,v in enumerate(last))
        print(directory.name,name,len(rows),elapsed,latency,metrics['sim_cycles'],sep=',')
if __name__=='__main__':
    print('setting,case,launches,elapsed,latency,sim_cycles')
    for arg in sys.argv[1:]:
        folder,count=arg.split(':')
        verify(Path(folder),int(count))
