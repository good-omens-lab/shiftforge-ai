"""Reactive MILP for outages starting at a decision boundary.
Rejects outages intersecting running jobs; no interrupted-job physics."""
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix
from integrated import predict, solve, rate, validate_inputs

def recover(original,d,e,now,outage,cap,due=8,late_penalty=5,change_penalty=.5):
    validate_inputs(d, e)
    machine,start,end=outage
    n,m=d.shape
    if not (0<=machine<m and 0<=now<=start<end and cap>=now):
        raise ValueError("Invalid outage or horizon")
    if sorted(r[0] for r in original)!=list(range(n)):
        raise ValueError("Expected one original operation per job")
    occupied = set()
    for j,k,s,b,*_ in original:
        if not 0 <= k < m or s < 0 or b-s != d[j,k]:
            raise ValueError("Invalid original machine or duration")
        for t in range(s,b):
            if (k,t) in occupied:
                raise ValueError("Overlapping original jobs")
            occupied.add((k,t))
    frozen=[r for r in original if r[2]<now]
    pending=[r for r in original if r[2]>=now]
    if any(k==machine and s<end and b>start for j,k,s,b,*_ in frozen):
        raise ValueError("Outage intersects running job; interruption policy required")
    if any(r[3]>cap for r in frozen): raise ValueError("Frozen job exceeds horizon")
    if not pending: return list(frozen)
    blocked={(k,t) for _,k,s,b,*_ in frozen for t in range(s,b)}
    blocked.update((machine,t) for t in range(start,min(end,cap)))
    candidates=[]; objective=[]
    for j,old_m,old_s,*_ in pending:
        for k in range(m):
            duration=int(d[j,k])
            for s in range(now,cap-duration+1):
                b=s+duration
                if any((k,t) in blocked for t in range(s,b)): continue
                c=float(e[j,k])*sum(rate(t) for t in range(s,b))/duration
                late=max(0,b-due)
                candidates.append((j,k,s,b,c,late))
                objective.append(c+late_penalty*late+change_penalty*(abs(s-old_s)+(k!=old_m)))
    ids={r[0]:i for i,r in enumerate(pending)}
    if not candidates: raise ValueError("No feasible candidate slots")
    p=len(pending); A=lil_matrix((p+m*cap,len(candidates)))
    for i,(j,k,s,b,*_) in enumerate(candidates):
        A[ids[j],i]=1; A[p+k*cap+s:p+k*cap+b,i]=1
    result=milp(objective,integrality=np.ones(len(candidates)),bounds=Bounds(0,1),constraints=LinearConstraint(A.tocsr(),np.r_[np.ones(p),np.zeros(m*cap)],np.ones(p+m*cap)),options={"time_limit":10})
    if result.status!=0: raise RuntimeError("Recovery not certified: "+result.message)
    out=frozen+[r for r,v in zip(candidates,result.x) if v>.5]
    assert sorted(r[0] for r in out)==list(range(n))
    assert all(r in out for r in frozen)
    assert all(b<=cap and not(k==machine and s<end and b>start) for j,k,s,b,*_ in out)
    for k in range(m):
        intervals=sorted((r[2],r[3]) for r in out if r[1]==k)
        assert all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:]))
    return sorted(out,key=lambda r:(r[2],r[1]))

if __name__=="__main__":
    d,e=predict(); _,original=solve(d,e)
    # Outage begins when an assigned future operation would start.
    target=max(original,key=lambda r:r[2]); now=target[2]
    recovered=recover(original,d,e,now,(target[1],now,now+3),max(r[3] for r in original)+6)
    print("Original:",original)
    print("Recovered:",recovered)
