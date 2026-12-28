"""Check all existing statistics, including nested arrays and NaN markers."""
from pathlib import Path
import csv
import json
import tomllib

root=Path('results')
p=root/'a3'
def read(d):
    return json.loads((d/'result.json').read_text())

def canon(v):
    return json.dumps(v,sort_keys=True)

def check(old,new):
    if isinstance(old,dict):
        assert old.keys()<=new.keys(),old.keys()-new.keys()
        return sum(check(v,new[k]) for k,v in old.items())
    assert canon(old)==canon(new),(old,new)
    return 1

baseline=read(root/'a1/run1')
a2=read(root/'a2/ci')
deltas={(r['case'],r['field']):(r['run1'],r['run2']) for r in csv.DictReader((root/'a2/deltas.csv').open())}
for count in [1,2]:
    previous=root/f'a2/accept-sm{count}'
    current=p/f'sm{count}'
    old,new=read(previous),read(current)
    assert old['suite']==new['suite']==a2['suite']
    assert old['run']['runner_inputs'].keys()==new['run']['runner_inputs'].keys()
    assert old["run"]["runner_inputs"]["0"]["sha256"] == new["run"]["runner_inputs"]["0"]["sha256"]
    print('SM',count)
    for n,m in new['metrics'].items():
        assert json.loads((current/n/'case.json').read_text())['passed']
        raw=tomllib.loads((current/n/'stats.toml').read_text())
        leaves=check(tomllib.loads((previous/n/'stats.toml').read_text()),raw)
        assert (previous/n/'launches.csv').read_bytes()==(current/n/'launches.csv').read_bytes()
        for k,v in old['metrics'][n].items():
            if k!='sim_wall_seconds':
                assert canon(m[k])==canon(v),(n,k,v,m[k])
        if count==1:
            check(tomllib.loads((root/'a2/ci'/n/'stats.toml').read_text()),raw)
            assert baseline['suite']['cases'][n]==new['suite']['cases'][n]
            for k,v in baseline['metrics'][n].items():
                if not k.startswith('System.'):
                    continue
                assert k in m
                if v!=m[k]:
                    assert deltas[n,k]==(str(v),str(m[k])),(n,k)
                    del deltas[n,k]
        print(n,leaves,'original TOML leaves preserved')
assert not deltas
print('PASS: all A1 differences exactly reconciled with A2, no new drift.')
