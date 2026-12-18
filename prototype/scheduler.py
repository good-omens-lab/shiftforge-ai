"""Synthetic scheduling baseline; standard library only."""
JOBS = [(f'J{i+1}', d, due) for i,(d,due) in enumerate([(3,8),(2,7),(4,12),(1,6),(3,11),(2,10),(4,15),(2,13),(1,9),(3,16)])]
POWER = (10,12,15)
HORIZON = 24

def tariff(h):
    return 10 if 4 <= h < 10 else 6

def schedule(aware=False, outage=None, frozen=()):
    rows = list(frozen)
    for job,d,due in JOBS:
        if any(r[0]==job for r in rows): continue
        choices=[]
        for m,p in enumerate(POWER):
            for s in range(HORIZON-d+1):
                e=s+d
                if any(r[1]==m and s<r[3] and e>r[2] for r in rows): continue
                if outage and m==outage[0] and s<outage[2] and e>outage[1]: continue
                if outage and s<outage[1]: continue
                cost=p*sum(tariff(h) for h in range(s,e))
                late=max(0,e-due)
                key=(late,cost,e,m) if aware else (s,m)
                choices.append((key,(job,m,s,e,cost,late)))
        if not choices: raise ValueError(f'No feasible slot for {job}')
        rows.append(min(choices)[1])
    return rows

def metrics(rows):
    return dict(cost=sum(r[4] for r in rows),kwh=sum(POWER[r[1]]*(r[3]-r[2]) for r in rows),tardiness=sum(r[5] for r in rows),makespan=max(r[3] for r in rows),jobs=len(rows))

if __name__=='__main__':
    base=schedule(); aware=schedule(True)
    # Outage begins at hour 3; choose machine with no running operation at that time.
    outage=(0,3,7)
    frozen=[r for r in aware if r[2]<3]
    if any(r[1]==0 and r[3]>3 for r in frozen): raise ValueError('Outage interrupts active job; unsupported')
    print('FIFO',metrics(base)); print('Energy-aware',metrics(aware)); print('Recovery',metrics(schedule(True,outage,frozen)))
