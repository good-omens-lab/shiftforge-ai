"""Time-indexed MILP for synthetic single-operation scheduling."""
import random
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix
from scheduler import JOBS, POWER, tariff, metrics
from bounded import baseline, improve, validate

def solve(jobs, seconds=5):
    base=baseline(jobs); cap=metrics(base)['makespan']; limit=metrics(base)['tardiness']
    slots=[(j,m,s,s+d,p*sum(tariff(h) for h in range(s,s+d)),max(0,s+d-due)) for j,d,due in jobs for m,p in enumerate(POWER) for s in range(cap-d+1)]
    n=len(jobs); A=lil_matrix((n+len(POWER)*cap+1,len(slots))); ids={j:i for i,(j,_,_) in enumerate(jobs)}
    for k,(j,m,s,e,c,l) in enumerate(slots):
        A[ids[j],k]=1
        for h in range(s,e): A[n+m*cap+h,k]=1
        A[-1,k]=l
    lo=np.r_[np.ones(n),np.zeros(len(POWER)*cap+1)]
    hi=np.r_[np.ones(n+len(POWER)*cap),limit]
    result=milp([r[4] for r in slots],integrality=np.ones(len(slots)),bounds=Bounds(0,1),constraints=LinearConstraint(A.tocsr(),lo,hi),options={'time_limit':seconds,'mip_rel_gap':0.0})
    # A time-limited incumbent is not necessarily better than our baseline.
    validate(base,jobs)
    if result.x is None or result.status not in (0,1):
        return base,result.status
    rows=[r for r,x in zip(slots,result.x) if x>0.5]
    try:
        validate(rows,jobs)
        v=metrics(rows); b=metrics(base)
    except (AssertionError, ValueError, KeyError):
        return base,1
    if v['makespan']>cap or v['tardiness']>limit or v['cost']>b['cost']:
        return base,1
    return rows,result.status

def experiment():
    b=baseline(JOBS); r,status=solve(JOBS); print('original',metrics(b),metrics(improve(b)),metrics(r),'status',status)
    rng=random.Random(42); savings=[]; local=[]; statuses=[]
    for _ in range(100):
        jobs=[(str(i),rng.randint(1,4),rng.randint(5,16)) for i in range(10)]
        b=baseline(jobs); h=improve(b,jobs); r,status=solve(jobs); statuses.append(status)
        x,y,z=map(metrics,(b,h,r)); savings.append(100*(x['cost']-z['cost'])/x['cost']); local.append(100*(x['cost']-y['cost'])/x['cost'])
    print('mean global',np.mean(savings),'mean local',np.mean(local),'max',max(savings),'improved',sum(s>0 for s in savings),'better than local',sum(a>b+1e-9 for a,b in zip(savings,local)),'optimal',statuses.count(0))
if __name__=='__main__': experiment()
