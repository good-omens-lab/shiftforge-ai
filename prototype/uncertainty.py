"""Synthetic paired stress test; buffers are not calibrated prediction intervals."""
import numpy as np
from integrated import predict, solve, rate

def replay(rows, actual, energy, due=8):
    free=[0]*actual.shape[1]; late=0; cost=0
    for j,m,s,_,_,_ in sorted(rows,key=lambda r:r[2]):
        start=max(s,free[m]); end=start+int(actual[j,m]); free[m]=end
        late+=max(0,end-due)
        cost+=energy[j,m]*sum(rate(t) for t in range(start,end))/(end-start)
    return max(free)*5,late*5,cost

def experiment():
    d,e=predict(); rng=np.random.default_rng(2026)
    cases=[d+(rng.random(d.shape)<.25) for _ in range(500)]
    for buffer in (0,1):
        _,rows=solve(d+buffer,e)
        results=np.array([replay(rows,a,e) for a in cases])
        print(dict(buffer_minutes=5*buffer,planned_minutes=5*max(r[3] for r in rows),planned_cost=round(sum(r[4] for r in rows),4),on_time=int(sum(results[:,1]==0)),mean_tardiness=round(results[:,1].mean(),3),mean_makespan=round(results[:,0].mean(),3),mean_cost=round(results[:,2].mean(),4)))
if __name__=='__main__': experiment()
