"""Fixed-horizon synthetic candidate selection; not calibrated industrial risk."""
import numpy as np
from integrated import predict, solve, rate
from uncertainty import replay
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix

def candidate(d,e,cap,weight):
    n,m=d.shape
    rows=[(j,k,s,s+int(d[j,k]),float(e[j,k])*sum(rate(t) for t in range(s,s+int(d[j,k])))/int(d[j,k]),0) for j in range(n) for k in range(m) for s in range(cap-int(d[j,k])+1)]
    A=lil_matrix((n+m*cap,len(rows)))
    for i,(j,k,s,b,c,l) in enumerate(rows):
        A[j,i]=1; A[n+k*cap+s:n+k*cap+b,i]=1
    r=milp([c+weight*b for j,k,s,b,c,l in rows],integrality=np.ones(len(rows)),bounds=Bounds(0,1),constraints=LinearConstraint(A.tocsr(),np.r_[np.ones(n),np.zeros(m*cap)],np.ones(n+m*cap)),options={'time_limit':10,'mip_rel_gap':0})
    if r.status!=0: raise RuntimeError(r.message)
    out=[row for row,v in zip(rows,r.x) if v>.5]
    assert sorted(row[0] for row in out)==list(range(n))
    assert max(row[3] for row in out)<=cap
    for k in range(m):
        a=sorted((row[2],row[3]) for row in out if row[1]==k)
        assert all(x[1]<=y[0] for x,y in zip(a,a[1:]))
    return out

def experiment():
    d,e=predict(); _,nominal=solve(d,e); cap=max(r[3] for r in nominal)
    def cases(seed):
        rng=np.random.default_rng(seed); return [d+(rng.random(d.shape)<.25) for _ in range(500)]
    def stats(rows,scenarios):
        a=np.array([replay(rows,s,e,due=cap) for s in scenarios]); return dict(cost=float(a[:,2].mean()),late=float(a[:,1].mean()),on_time=float((a[:,1]==0).mean()),makespan=float(a[:,0].mean()))
    options=[('nominal',nominal)]+[(str(w),candidate(d,e,cap,w)) for w in (.1,.5,1,2,5)]
    selection=cases(2027); holdout=cases(2028)
    chosen=min(options,key=lambda x:stats(x[1],selection)['cost']+stats(x[1],selection)['late'])
    print('cap_minutes',cap*5,'selected',chosen[0])
    for name,rows in [('nominal',nominal),chosen]: print(name,stats(rows,holdout))
if __name__=='__main__': experiment()
