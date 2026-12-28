"""Dependency-free SVG plots of the measured scaling table."""
from pathlib import Path
import csv,math
p=Path('results/a3')
def plot(file,key,title,unit,out,limit=None):
    rows=list(csv.DictReader((p/file).open()))
    names=sorted({r['case'] for r in rows})
    data={(r['case'],int(r['num_sm'])):float(r[key]) for r in rows}
    limit=limit or math.ceil(max(data.values())*2)/2
    colors=['#8898ad','#1665ab','#008568']
    a=['<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="770" viewBox="0 0 1050 770" role="img">',
       f'<title>{title}</title><rect width="100%" height="100%" fill="white"/>',
       '<g font-family="Arial,sans-serif" fill="#142841" font-size="14">']
    def label(x,y,s,anchor='start',size=14):
        a.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}">{s}</text>')
    label(26,36,title,size=24)
    label(26,64,'FORMOSA  •  Pipelined SM  •  CI subset  •  release')
    for i,n in enumerate([1,2,4]):
        x=695+i*103
        a.append(f'<rect x="{x}" y="49" width="15" height="15" fill="{colors[i]}"/>')
        label(x+21,62,f'{n} SM' + ('s' if n>1 else ''))
    for j in range(6):
        x=205+148*j
        a.append(f'<path d="M{x} 90 V706" stroke="#dce3e9"/>')
        label(x,726,f'{limit*j/5:.2f}','middle')
    if key=='speedup':
        x=205+740/limit
        a.append(f'<path d="M{x} 90 V706" stroke="#9a4620" stroke-dasharray="4 3"/>')
        label(x,86,'1×','middle')
        for n in (2,4):
            x=205+740*n/limit
            a.append(f'<path d="M{x} 90 V706" stroke="{colors[n//2]}" stroke-dasharray="3 4"/>')
            label(x,86,f'Ideal {n}×','middle')
    for i,name in enumerate(names):
        y=100+68*i
        label(192,y+29,name.split('/')[0].removeprefix('opencl-'),'end',16)
        for j,n in enumerate([1,2,4]):
            v=data[name,n]
            w=v*740/limit
            a.append(f'<rect x="205" y="{y+17*j}" width="{w}" height="13" fill="{colors[j]}"/>')
            label(211+w,y+12+17*j,f'{v:.3f}',size=13)
    label(575,754,unit,'middle',16)
    a.append('</g></svg>')
    with (p/out).open('x') as f:
        f.write('\n'.join(a))
plot('scaling.csv','speedup','Kernel speedup relative to one SM','1-SM elapsed cycles / measured elapsed cycles (×)','speedup.svg',4)
plot('scaling.csv','dram_bytes_per_cycle','Kernel-window DRAM traffic intensity','L2 egress bytes per kernel cycle','traffic.svg')
plot('utilization.csv','utilization','Mean active fraction across SMs','Active SM-cycles / available SM-cycles during launches','utilization.svg',1)
plot('utilization.csv','efficiency','Scaling efficiency','Speedup / number of SMs (ideal = 1)','efficiency.svg',1)
plot('scaling.csv','l2_hit_rate','Shared L2 hit rate across the entire run','Hits / (hits + misses) × 100 (%)','l2.svg',100)
# Each value is active ticks divided by the sum of launch durations.
rows=list(csv.DictReader((p/'utilization.csv').open()))
a=['<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="610" viewBox="0 0 1020 610" font-family="Arial,sans-serif" fill="#142841"><rect width="100%" height="100%" fill="white"/>',
'<text x="30" y="39" font-size="24">Per-SM active fraction during kernel intervals</text>',
'<text x="30" y="67">Darker cells indicate a larger share of kernel cycles with at least one active warp.</text>']
for j,(n,i) in enumerate([(n,i) for n in (1,2,4) for i in range(n)]):
    x=218+j*112
    a.append(f'<text x="{x+53}" y="108" text-anchor="middle" font-size="14">{n} SM · #{i}</text>')
    for r,row in enumerate([x for x in rows if int(x["num_sm"])==n]):
        y=124+r*52
        if j==0:
            name=row['case'].split('/')[0].removeprefix('opencl-')
            a.append(f'<text x="30" y="{y+28}">{name}</text>')
        v=int(row['active_per_sm'].split(';')[i])/int(row['elapsed'])
        a.append(f'<rect x="{x}" y="{y}" width="106" height="46" fill="rgb({int(237-225*v)},{int(245-150*v)},{int(250-126*v)})"/>')
        ink='white' if v>.6 else '#102738'
        a.append(f'<text x="{x+53}" y="{y+29}" text-anchor="middle" fill="{ink}">{v:.1%}</text>')
with (p/'activity.svg').open('x') as out:
    out.write('\n'.join(a+['</svg>']))
