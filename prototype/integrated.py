"""Synthetic ML-to-MILP integration. Five-minute slots; no industrial validation."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix
from math import ceil

def predict():
    rng=np.random.default_rng(42)
    x=np.column_stack([rng.integers(0,3,600),rng.uniform(100,500,600),rng.uniform(500,3000,600)])
    duration=x[:,2]/x[:,1]*(1+.2*x[:,0])+1
    energy=duration*(2+.7*x[:,0])/60
    models=[HistGradientBoostingRegressor(random_state=42).fit(x,y) for y in (duration,energy)]
    q=np.array([[m,feed,path] for feed,path in [(150,2200),(200,1800),(120,2500),(300,1000),(180,2800),(250,2400)] for m in range(3)])
    d,e=[model.predict(q).reshape(6,3) for model in models]
    return np.ceil(d/5).astype(int),e

def rate(t): return 10 if 2<=t<6 else 6

def validate_inputs(d, e):
    if d.ndim != 2 or not d.size or d.shape != e.shape:
        raise ValueError("Expected matching non-empty job by machine matrices")
    if not np.issubdtype(d.dtype, np.integer) or np.any(d <= 0):
        raise ValueError("Use positive integer slot counts")
    if not np.isfinite(e).all() or np.any(e <= 0):
        raise ValueError("Use finite positive energy estimates")

def solve(d,e):
    validate_inputs(d, e)
    n,m=d.shape; due=[8]*n; rows=[]; free=[0]*m
    def slot(j,k,s):
        end=s+int(d[j,k]); return (j,k,s,end,float(e[j,k])*sum(rate(t) for t in range(s,end))/(end-s),max(0,end-due[j]))
    for j in range(n):
        k=min(range(m),key=lambda k:(free[k],k)); r=slot(j,k,free[k]); rows.append(r); free[k]=r[3]
    cap=max(free); late=sum(r[5] for r in rows)
    slots=[slot(j,k,s) for j in range(n) for k in range(m) for s in range(cap-int(d[j,k])+1)]
    A=lil_matrix((n+m*cap+1,len(slots)))
    for i,(j,k,s,b,c,l) in enumerate(slots):
        A[j,i]=1; A[n+k*cap+s:n+k*cap+b,i]=1; A[-1,i]=l
    result=milp([r[4] for r in slots],integrality=np.ones(len(slots)),bounds=Bounds(0,1),constraints=LinearConstraint(A.tocsr(),np.r_[np.ones(n),np.zeros(m*cap+1)],np.r_[np.ones(n+m*cap),late]),options={'time_limit':10,'mip_rel_gap':0})
    # Keep the feasible FIFO schedule if optimization cannot certify an improvement.
    opt=rows
    if result.status in (0,1) and result.x is not None:
        candidate=[r for r,v in zip(slots,result.x) if v>.5]
        if sorted(r[0] for r in candidate)==list(range(n)) and max(r[3] for r in candidate)<=cap and sum(r[5] for r in candidate)<=late and sum(r[4] for r in candidate)<=sum(r[4] for r in rows)+1e-8:
            if all(all(x[1]<=y[0] for x,y in zip(a,a[1:])) for a in (sorted((r[2],r[3]) for r in candidate if r[1]==k) for k in range(m))):
                opt=candidate
    for schedule in (rows,opt):
        assert sorted(r[0] for r in schedule)==list(range(n))
        assert all(r[3]-r[2]==d[r[0],r[1]] for r in schedule)
        for k in range(m):
            a=sorted((r[2],r[3]) for r in schedule if r[1]==k); assert all(x[1]<=y[0] for x,y in zip(a,a[1:]))
        assert max(r[3] for r in schedule)<=cap and sum(r[5] for r in schedule)<=late
    assert sum(r[4] for r in opt)<=sum(r[4] for r in rows)+1e-8
    return rows,opt

def main():
    d,e=predict(); print('Predicted duration slots:',d.tolist()); print('Predicted kWh:',e.round(3).tolist())
    for name,rows in zip(('FIFO','MILP'),solve(d,e)):
        print(name, 'cost',round(sum(r[4] for r in rows),4),'kWh',round(sum(e[r[0],r[1]] for r in rows),4),'minutes',5*max(r[3] for r in rows),'tardiness minutes',5*sum(r[5] for r in rows))
    print('All feasibility assertions passed; optimality not guaranteed.')
if __name__=='__main__': main()
