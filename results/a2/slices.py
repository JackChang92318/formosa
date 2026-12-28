"""Read the TracePacket subset emitted by lv/src/liblv/trace.cc."""
import csv
import sys
from pathlib import Path

def fields(buf):
    pos=0
    def integer():
        nonlocal pos
        v=0
        for shift in range(0,70,7):
            x=buf[pos]
            pos+=1
            v|=(x&127)<<shift
            if x<128:
                return v
        raise ValueError("bad protobuf varint")
    while pos<len(buf):
        key=integer()
        kind=key&7
        if kind==0:
            value=integer()
        else:
            n=integer() if kind==2 else {1:8,5:4}[kind]
            value=buf[pos:pos+n]
            pos+=n
            assert pos<=len(buf)
        yield key>>3,value

def slices(path):
    tracks,opened={},{}
    for key,raw in fields(path.read_bytes()):
        if key!=1:
            continue
        packet=dict(fields(raw))
        if 60 in packet:
            d=dict(fields(packet[60]))
            if d.get(2,b"").startswith(b"kernel_state_buf["):
                tracks[d[1]]=d[2].decode()
        if 11 not in packet:
            continue
        event=dict(fields(packet[11]))
        uid=event.get(11)
        if uid not in tracks:
            continue
        if event.get(9)==1:
            assert uid not in opened
            opened[uid]=packet[8]
        elif event.get(9)==2:
            yield tracks[uid],opened.pop(uid),packet[8]
    assert tracks and not opened

if __name__=="__main__":
    rows=list(slices(next(Path(sys.argv[1]).rglob("trace.pftrace"))))
    assert rows
    w=csv.writer(sys.stdout)
    header=["track","begin_ns","end_ns","duration_ns"]
    if len(sys.argv)>2:
        launches=list(csv.DictReader(next(Path(sys.argv[2]).rglob("launches.csv")).open()))
        assert len(rows)==len(launches)
        header+=["begin_minus_start_ns","end_minus_retire_ns"]
    w.writerow(header)
    for i,(track,start,end) in enumerate(rows):
        extra=[]
        if len(sys.argv)>2:
            extra=[start-int(launches[i]['start_cycle'])*2.5,end-int(launches[i]['end_cycle'])*2.5]
        w.writerow([track,start,end,end-start,*extra])
