"""Independent audit of persisted evidence. Does not invoke a simulator."""
from pathlib import Path
import csv, hashlib, json, statistics, tomllib, xml.etree.ElementTree as ET

p=Path(__file__).resolve().parent
names=set((p.parent/'a2/ci-cases.txt').read_text().splitlines())
assert len(names)==9
keys={(n,i) for n in names for i in (1,2,4)}
def index(file):
    with (p/file).open() as f:
        rows=list(csv.DictReader(f))
    data={(r['case'],int(r['num_sm'])):r for r in rows}
    assert len(rows)==27 and set(data)==keys
    return data
table=index('scaling.csv')
details=index('utilization.csv')
base=json.loads((p.parent/'a2/ci/result.json').read_text())['suite']
config=(p/'measured.conf').read_text()
for expected in ['mode = "release"', 'builddir = "build-opencl"', '["fw-enable-trace"] = false','["lv-enable-perfetto"] = false']:
    assert expected in config
for i in (1,2,4):
    d=p/f'sm{i}'
    lua=p/f'sm{i}.lua'
    assert lua.read_text().strip()==f'return {{ num_sm = {i} }}'
    r=json.loads((d/'result.json').read_text())
    assert r['commit']=='7ba710c1cc5c586f6a58f78f39c14259c5912fd2'
    assert r['suite']==base and set(r['metrics'])==names
    assert r['run']['runner_args']==[f'--system-config=/workspace/results/a3/sm{i}.lua']
    assert r['run']['runner_inputs']['0']['sha256']==hashlib.sha256(lua.read_bytes()).hexdigest()
    assert 'exit=0 ' in next((p/'logs').glob(f'*-sm{i}-*/meta')).read_text()
    for name in names:
        case=d/name
        meta=json.loads((case/'case.json').read_text())
        assert meta['passed'] and meta['name']==name and meta['config']==base['cases'][name]['config']
        assert all((case/f).is_file() for f in ('stdout.log','stderr.log'))
        m=r['metrics'][name]
        t=tomllib.loads((case/'stats.toml').read_text())['System']
        row,detail=table[name,i],details[name,i]
        events=list(csv.DictReader((case/'launches.csv').open()))
        assert len(events)==t['cp']['kernel_launches']['val']>0
        durations=[int(e['end_cycle'])-int(e['start_cycle']) for e in events]
        elapsed=sum(durations)
        assert elapsed==t['cp']['kernel_elapsed_cycles']['val']==int(detail['elapsed'])==m['kernel_elapsed_cycles']
        assert sum(int(e['first_enq_cycle'])-int(e['start_cycle']) for e in events)==int(detail['launch_latency'])==t['cp']['kernel_launch_latency_cycles']['val']
        for e in events:
            assert e['status']=='ok' and int(e['start_cycle'])<=int(e['first_enq_cycle'])<=int(e['end_cycle'])
        assert all(int(a['end_cycle'])<=int(b['start_cycle']) for a,b in zip(events,events[1:]))
        assert int(events[-1]['end_cycle'])<=t['sim_cycles']['val']
        active=[]
        for e,dt in zip(events,durations):
            a,b=[list(map(int,e['active_cycles_'+k].split(';'))) for k in ('start','end')]
            assert len(a)==len(b)==i
            active.append([y-x for x,y in zip(a,b)])
            assert all(0<=v<=dt for v in active[-1])
        assert list(map(sum,zip(*active)))==list(map(int,detail['active_per_sm'].split(';')))
        assert sum(map(sum,active))/(elapsed*i)==float(detail['utilization'])
        speed=int(details[name,1]['elapsed'])/elapsed
        assert speed==float(row['speedup']) and speed/i==float(detail['efficiency'])
        sms=[t[f'PipelinedSM{j}'] for j in range(i)]
        for k in ('ICache','DCache'):
            h,miss=[sum(sm[k][x]['val'] for sm in sms) for x in ('total_hits','total_misses')]
            prefix='all_sm_'+k.lower()
            assert (h,miss)==(m[prefix+'_total_hits'],m[prefix+'_total_misses'])
            assert m[prefix+'_hit_rate']==(100*h/(h+miss) if h+miss else 'unavailable')
        for k in m:
            if k.startswith(('all_sm_total_', 'all_sm_committed_')):
                assert m[k]==sum(sm['PipelinedCore'][k[7:]]['val'] for sm in sms)
        assert int(detail['warp_instructions'])==m['all_sm_total_instret']
        h,miss=[t['L2Cache'][x]['val'] for x in ('total_hits','total_misses')]
        assert (h,miss)==(int(detail['l2_hits']),int(detail['l2_misses']))
        assert float(row['l2_hit_rate'])==100*h/(h+miss)
        payload=0
        for op in ('read_bytes','write_bytes'):
            whole,gated=['dram_'+k+op for k in ('','kernel_')]
            assert int(row[whole])==t[whole]['val']>=t[gated]['val']==int(row[gated])>=0
            payload+=int(row[gated])
        assert payload/elapsed==float(row['dram_bytes_per_cycle'])
    speed=[float(table[n,i]['speedup']) for n in names]
    print(i,'SM | verified',len(speed),'cases | geometric mean',statistics.geometric_mean(speed),'min',min(speed),'max',max(speed),'slower',sum(s<1 for s in speed))
for f in ['speedup','efficiency','activity','utilization','l2','traffic']:
    svg=ET.parse(p/(f+'.svg')).getroot()
    assert all(n.split('/')[0][7:] in ''.join(svg.itertext()) for n in names)
print('Verified 27 rows, two CSV key sets, launch windows, aggregations, six SVGs and input identities.')
