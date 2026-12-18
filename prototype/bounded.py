"""Local search preserving baseline makespan and total tardiness."""
from scheduler import JOBS, POWER, tariff, metrics
import random

def improve(rows, jobs=JOBS):
    rows=list(rows); cap=max(r[3] for r in rows); due={j:t for j,d,t in jobs}
    while True:
        best=None
        for i,(j,m,s,e,c,l) in enumerate(rows):
            d=e-s
            for k,p in enumerate(POWER):
                for a in range(cap-d+1):
                    b=a+d; late=max(0,b-due[j]); cost=p*sum(tariff(h) for h in range(a,b))
                    if late>l or cost>=c: continue
                    if any(q!=i and r[1]==k and a<r[3] and b>r[2] for q,r in enumerate(rows)): continue
                    candidate=(c-cost,i,(j,k,a,b,cost,late))
                    if best is None or candidate>best: best=candidate
        if best is None: return rows
        rows[best[1]]=best[2]

def baseline(jobs):
    rows=[]
    for j,d,due in jobs:
        s,m=min((max((r[3] for r in rows if r[1]==m),default=0),m) for m in range(len(POWER)))
        e=s+d; rows.append((j,m,s,e,POWER[m]*sum(tariff(h) for h in range(s,e)),max(0,e-due)))
    return rows

def validate(rows,jobs):
    assert len(rows)==len(jobs)==len({r[0] for r in rows})
    for j,d,due in jobs:
        _,m,s,e,c,l=next(r for r in rows if r[0]==j)
        assert 0<=s<e and e-s==d and c==POWER[m]*sum(tariff(h) for h in range(s,e)) and l==max(0,e-due)
    for m in range(len(POWER)):
        a=sorted((r[2],r[3]) for r in rows if r[1]==m)
        assert all(x[1]<=y[0] for x,y in zip(a,a[1:]))

def experiment():
    base=baseline(JOBS); new=improve(base); print('original',metrics(base),'bounded',metrics(new))
    rng=random.Random(42); savings=[]
    for _ in range(100):
        jobs=[(str(i),rng.randint(1,4),rng.randint(5,16)) for i in range(10)]
        b=baseline(jobs); n=improve(b,jobs); validate(b,jobs); validate(n,jobs)
        x,y=metrics(b),metrics(n)
        assert y['makespan']<=x['makespan'] and y['tardiness']<=x['tardiness'] and y['cost']<=x['cost']
        savings.append(100*(x['cost']-y['cost'])/x['cost'])
    print('100 scenarios; improved',sum(s>0 for s in savings),'mean percent',sum(savings)/len(savings),'max',max(savings))
if __name__=='__main__': experiment()
