"""Local synthetic demonstration; run python unified.py."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from html import escape
from functools import lru_cache
import numpy as np
from integrated import predict, solve
from risk_aware import candidate
from uncertainty import replay
from recovery import recover

@lru_cache(maxsize=1)
def prepare():
    d,e=predict()
    fifo,nominal=solve(d,e)
    cap=max(r[3] for r in nominal)
    options=[nominal]+[candidate(d,e,cap,w) for w in (.1,.5,1,2,5)]
    def scenarios(seed):
        rng=np.random.default_rng(seed)
        return [d+(rng.random(d.shape)<.25) for _ in range(500)]
    def stats(rows,cases):
        a=np.array([replay(rows,x,e,due=cap) for x in cases])
        return float(a[:,2].mean()),float(a[:,1].mean()),float((a[:,1]==0).mean())
    selection=scenarios(2027)
    def score(rows):
        cost,late,_=stats(rows,selection)
        return cost+late
    chosen=min(options,key=score)
    holdout=scenarios(2028)
    return d,e,fifo,nominal,chosen,stats(nominal,holdout),stats(chosen,holdout)

def table(rows):
    return '<table><tr><th>Job</th><th>Machine</th><th>Start (min)</th><th>End (min)</th><th>Predicted INR</th></tr>'+''.join(f'<tr><td>J{j+1}</td><td>M{k+1}</td><td>{5*s}</td><td>{5*b}</td><td>{c:.2f}</td></tr>' for j,k,s,b,c,l in sorted(rows,key=lambda r:(r[1],r[2])))+'</table>'

def page(form=None):
    d,e,fifo,nominal,chosen,base_stats,risk_stats=prepare()
    cap=max(r[3] for r in chosen)
    target=max(chosen,key=lambda r:r[2])
    defaults={'machine':str(target[1]+1),'start':str(target[2]*5),'duration':'15'}
    values={k:(form or {}).get(k,[v])[0] for k,v in defaults.items()}
    result=''
    if form is not None:
        try:
            m,s,t=(int(values[k]) for k in ('machine','start','duration'))
            if not 1<=m<=d.shape[1] or not 0<=s<=cap*5 or not 5<=t<=60 or s%5 or t%5: raise ValueError('Use valid machine and five-minute increments.')
            out=recover(chosen,d,e,s//5,(m-1,s//5,(s+t)//5),cap+12,due=cap)
            changed=sum((r[1],r[2])!=(old[1],old[2]) for r in out for old in chosen if r[0]==old[0])
            result=f'<h2>Recovered schedule</h2><p>Changed jobs: {changed}; makespan: {5*max(r[3] for r in out)} min; predicted cost: INR {sum(r[4] for r in out):.2f}</p>'+table(out)
        except (ValueError,RuntimeError,AssertionError) as exc:
            result='<p role="alert">'+escape(str(exc))+'</p>'
    metrics='<table><tr><th>Holdout simulation</th><th>Nominal</th><th>Risk-aware</th></tr>'+''.join(f'<tr><td>{label}</td><td>{a*scale:.2f}</td><td>{b*scale:.2f}</td></tr>' for label,a,b,scale in zip(('Cost (INR)','Tardiness (min)','All on time (%)'),base_stats,risk_stats,(1,1,100)))+'</table>'
    fields=''.join(f'<label>{label}<input type="number" name="{k}" value="{escape(values[k])}" required></label>' for k,label in [('machine','Machine (1–3)'),('start','Outage start (min)'),('duration','Outage duration (min)')])
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ShiftForge AI</title><style>body{font:16px system-ui;max-width:1000px;margin:30px auto;padding:0 20px;color:#18333a}table{border-collapse:collapse;width:100%;margin-bottom:20px}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:left}label{display:block;margin:12px 0}input{margin-left:12px;padding:6px}button{padding:12px;background:#087f79;color:white;border:0;border-radius:5px}small{color:#52666a}</style><h1>ShiftForge AI</h1><p>Synthetic research demonstration — not industrially validated</p><h2>1. ML prediction</h2><p>Six jobs, three machines; predicted durations and energy for 18 combinations.</p><h2>2. Nominal schedule</h2>'+table(nominal)+'<h2>3. Risk-aware schedule</h2>'+metrics+table(chosen)+'<h2>4. Simulate outage</h2><form method="post">'+fields+'<button>Recover schedule</button></form>'+result+'<p><small>Single-operation jobs; fixed synthetic scenarios; outage cannot interrupt running jobs. Operator review required.</small></p></html>'

class Handler(BaseHTTPRequestHandler):
    def respond(self,form=None):
        try: body=page(form).encode()
        except Exception:
            self.send_error(500,"Prototype computation failed"); return
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self): self.respond()
    def do_POST(self):
        try: n=int(self.headers.get("Content-Length",0))
        except ValueError: self.send_error(400); return
        if not 0<=n<=4096: self.send_error(413); return
        self.respond(parse_qs(self.rfile.read(n).decode(),keep_blank_values=True))
if __name__=="__main__":
    print("Open http://127.0.0.1:8000")
    import os
    HTTPServer(("0.0.0.0",int(os.environ.get("PORT","8000"))),Handler).serve_forever()
