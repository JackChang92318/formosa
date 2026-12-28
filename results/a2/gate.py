from pathlib import Path
import csv,json,statistics,re
p=Path('results/a2')
expected=set((p/'ci-cases.txt').read_text().splitlines())
assert len(expected)==9
rows=list(csv.DictReader((p/'speed.csv').open()))
assert len(rows)==9 and {r['case'] for r in rows}==expected
log=next((p/'logs').glob('a2-speed-*/raw.log')).read_text()
loads=re.findall(r'^start (\d) (\S+) (\S+)',log,re.M)
assert len(loads)==5 and all(float(x[2])<.5 for x in loads)
assert log.count('exit=0')==5 and '{2}' in log
for name in ['accept-sm1','accept-sm2','ci']+[f'speed{k}' for k in range(1,6)]:
    r=json.loads((p/name/'result.json').read_text())
    assert r['commit']=='68a0388d9a43e587f8cccbedd1904b6aaa5ec708' and set(r['metrics'])==expected
    assert r['suite']==json.loads((p/'ci/result.json').read_text())['suite']
for row in rows:
    for col,key in [('cycles_per_s','sim_cycles'),('warp_instr_per_s','total_instret')]:
        rates=[]
        for i in range(1,6):
            case=p/f'speed{i}'/row['case']
            assert (case/'stats.toml').read_bytes()==(p/'ci'/row['case']/'stats.toml').read_bytes()
            wall=json.loads((case/'case.json').read_text())['sim_wall_seconds']
            m=json.loads((case.parents[len(Path(row['case']).parts)-1]/'result.json').read_text())['metrics'][row['case']]
            rates.append(m[key]/wall)
        for op,fn in [('median',statistics.median),('min',min),('max',max)]:
            assert float(row[col+'_'+op])==fn(rates)
assert 'exit=0' in (p/'replay.log').read_text()
print('Verified 8 nine-case suites, 45 host samples and all median/min/max rates.')
