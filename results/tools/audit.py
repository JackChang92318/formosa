from pathlib import Path
import hashlib, json, csv, tomllib, re
base=Path('results/a1')
rows=list(csv.DictReader((base/'baseline.csv').open()))
assert len(rows)==len(set(r['case'] for r in rows))==84
assert list(csv.DictReader((base/'differences.csv').open()))==[]
a,b=[base/r for r in ['run1','run2']]
def read(p):
    return json.loads((p/'result.json').read_text())
x,y=read(a),read(b)
assert x['suite']==y['suite'] and x['commit']==y['commit']=='8cfb9d9788acb808349ea19f29c368241af3bbe4'
assert x['run']['runner_args']==y['run']['runner_args']==[]
same=0
for r in rows:
    n=r['case']
    ident=x['suite']['cases'][n]
    assert hashlib.sha256(json.dumps(ident,sort_keys=True).encode()).hexdigest()==r['input_hashes']
    assert (ident['config'] or 'default')==r['config']
    same+=int((a/n/'stats.toml').read_bytes()==(b/n/'stats.toml').read_bytes())
    for d in [a,b]:
        core=tomllib.loads((d/n/'stats.toml').read_text())['System']['PipelinedSM0']['PipelinedCore']
        for field in ['active_cycles','collect_queue_full_stall_cycles']:
            assert str(core[field]['val'])==r[field]
        assert json.loads((d/n/'case.json').read_text())['passed']
        assert all((d/n/f).is_file() for f in ['stdout.log','stderr.log'])
print('Validated all 84 identities, baseline counters, both commits and all raw log pairs.')
print('Byte-identical stats.toml pairs:',same)
for d in sorted(Path('results/logs').glob('a1-*/')):
    meta=(d/'meta').read_text()
    print(d.name,re.search(r'exit=\d+ seconds=\d+',meta).group())
