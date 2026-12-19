"""Local synthetic demonstration; run python unified.py."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit
import app as custom_app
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
    def gantt(rows,horizon=None):
        horizon=horizon or max(r[3] for r in rows)
        lanes=[]
        for machine in range(d.shape[1]):
            bars=''.join(f'<span class="job j{j%6}" style="left:{100*s/horizon:.3f}%;width:{100*(b-s)/horizon:.3f}%" title="J{j+1}: {5*s}–{5*b} min">J{j+1}</span>' for j,k,s,b,*_ in rows if k==machine)
            lanes.append(f'<div class="lane"><b>M{machine+1}</b><div class="track">{bars}</div></div>')
        return ''.join(lanes)+f'<small>0 — {5*horizon} min</small>'
    if form is not None and result.startswith('<h2>Recovered schedule</h2>'):
        horizon=max(max(r[3] for r in chosen),max(r[3] for r in out))
        result+='<div class="comparison"><div class="chart"><h3>Before outage</h3>'+gantt(chosen,horizon)+'</div><div class="chart"><h3>After recovery</h3>'+gantt(out,horizon)+'</div></div><p>Both timelines share the same time scale. Review revised assignments before execution.</p>'
    def explain():
        baseline={r[0]:r for r in fifo}
        rows=[]
        for j,k,s,b,cost,*_ in sorted(nominal,key=lambda r:r[0]):
            old=baseline[j]
            rows.append(f'<tr><td>J{j+1}</td><td>M{old[1]+1} → M{k+1}</td><td>{5*old[2]} → {5*s}</td><td>{old[4]:.2f} → {cost:.2f}</td><td>{cost-old[4]:+.2f}</td></tr>')
        return '<p>Nominal MILP minimizes modeled electricity cost subject to production constraints. Individual jobs may cost more when the overall schedule benefits.</p><table><tr><th>Job</th><th>Machine</th><th>Start (min)</th><th>Cost (INR)</th><th>Cost change</th></tr>'+''.join(rows)+'</table>'+f'<p>Risk-aware holdout trade-off: mean tardiness changes by {(risk_stats[1]-base_stats[1]):+.2f} min and mean cost by INR {risk_stats[0]-base_stats[0]:+.2f}. These are observed synthetic outcomes, not causal explanations or guarantees.</p>'
    def playback(rows):
        import json
        data=json.dumps([[int(j)+1,int(k)+1,int(s)*5,int(b)*5] for j,k,s,b,*_ in rows])
        return '<div id="factory" data-jobs="'+escape(data,quote=True)+'"><p id="clock" aria-live="polite">Minute 0</p><div id="machines" class="kpis"></div><label>Simulation time <input id="minute" type="range" min="0" max="'+str(5*max(r[3] for r in rows))+'" value="0"></label><button type="button" id="play">Play schedule</button></div>'
    script="""<script>const f=document.getElementById('factory'),jobs=JSON.parse(f.dataset.jobs),slider=document.getElementById('minute'),play=document.getElementById('play');let timer=null;function draw(){const t=Number(slider.value);document.getElementById('clock').textContent='Minute '+t;document.getElementById('machines').replaceChildren(...[1,2,3].map(m=>{const el=document.createElement('div');el.className='kpi';const job=jobs.find(j=>j[1]===m&&j[2]<=t&&t<j[3]);el.innerHTML='<svg viewBox="0 0 180 130" aria-hidden="true"><path d="M20 30L48 10H155L130 30Z" fill="#526c83"/><path d="M130 30L155 10V95L130 115Z" fill="#253b50"/><rect x="20" y="30" width="110" height="85" rx="5" fill="#344e65" stroke="'+(job?'#46e0bf':'#8196aa')+'"/><rect x="30" y="40" width="65" height="55" rx="4" fill="#101d2c"/><path d="M62 44V65L55 75H69L62 65" stroke="#b9cddd" stroke-width="4" fill="none"/><rect x="103" y="43" width="17" height="22" rx="3" fill="'+(job?'#46e0bf':'#8196aa')+'"/>'+(job?'<rect x="45" y="80" width="35" height="12" rx="3" fill="#e8b35d"/>':'')+'</svg><strong>CNC 0'+m+'</strong><span>'+(job?'PROCESSING J'+job[0]:'IDLE')+'</span>';return el}));}slider.addEventListener('input',draw);play.addEventListener('click',()=>{if(timer){clearInterval(timer);timer=null;play.textContent='Play schedule';return}if(Number(slider.value)>=Number(slider.max))slider.value=0;play.textContent='Pause';timer=setInterval(()=>{slider.value=Number(slider.value)+1;draw();if(Number(slider.value)>=Number(slider.max)){clearInterval(timer);timer=null;play.textContent='Replay schedule'}},350)});draw();</script>"""
    base_cost=sum(r[4] for r in fifo)
    opt_cost=sum(r[4] for r in nominal)
    savings=100*(base_cost-opt_cost)/base_cost if base_cost else 0
    css="""*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#eef3f7;color:#182b40;font:15px system-ui,sans-serif}header{background:#11243a;color:white;padding:22px max(5vw,18px)}header strong{font-size:25px}header p{color:#b9d2df;margin:5px 0}nav{display:flex;gap:18px;flex-wrap:wrap;margin-top:18px}nav a{color:#a9e9df;text-decoration:none}main{max-width:1200px;margin:auto;padding:24px 18px}h1,h2,h3{margin-top:0}h2{font-size:20px}section{background:white;border:1px solid #dbe4eb;border-radius:14px;padding:22px;margin:18px 0;overflow:auto;scroll-margin-top:15px}.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px}.kpi{background:#fff;border:1px solid #dbe4eb;border-radius:12px;padding:18px}.kpi strong{display:block;font-size:28px;color:#087f79;margin-top:8px}.muted,small{color:#526779}.notice{background:#e4f5f1;padding:12px;border-radius:8px}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{padding:10px;text-align:left;border-bottom:1px solid #e3ebef;white-space:nowrap}th{background:#f2f6f8}form{display:flex;gap:12px;flex-wrap:wrap;align-items:end}label{display:grid;gap:6px}input{width:150px;padding:10px;border:1px solid #aebfcb;border-radius:6px;font:inherit}button{padding:11px 18px;background:#087f79;color:white;border:0;border-radius:7px;font:inherit;cursor:pointer}.lane{display:flex;align-items:center;gap:10px;margin:9px 0}.track{position:relative;flex:1;height:32px;background:#edf2f5;border-radius:5px}.job{position:absolute;top:2px;height:28px;line-height:28px;text-align:center;color:white;overflow:hidden;border-right:2px solid white;border-radius:4px;font-size:12px}.j0,.j3{background:#087f79}.j1,.j4{background:#4168a2}.j2,.j5{background:#7857a4}footer{padding:20px;color:#526779}p[role=alert]{color:#a22b35}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #e3a83b;outline-offset:2px}"""
    css += """#factory{background:#101e30;color:#dceaf4;padding:24px;border-radius:14px;background-image:linear-gradient(#ffffff08 1px,transparent 1px),linear-gradient(90deg,#ffffff08 1px,transparent 1px);background-size:24px 24px}#factory .kpi{background:#182d42;border-color:#38556c;text-align:center}#factory .kpi strong{color:#e0edf6;font-size:18px}#factory .kpi span{display:block;color:#64dec5;font-size:12px;letter-spacing:1px}#factory svg{width:100%;max-width:220px}#factory input{width:100%}#factory button{margin-top:12px}"""
    css += """header{background:linear-gradient(115deg,#102438,#173d50);border-bottom:4px solid #20b5a0}header strong{letter-spacing:-.8px}main{max-width:1440px}h1{font-size:clamp(26px,4vw,42px);letter-spacing:-1.5px;margin-bottom:10px}.kpi{box-shadow:0 4px 18px #10243808;border-top:3px solid #159c90}.kpi strong{font-variant-numeric:tabular-nums}section{box-shadow:0 6px 24px #10243809}.comparison{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}.chart{padding:16px;background:#f7fafb;border-radius:10px}.bar{height:24px;border-radius:5px;background:#456e9a;margin:6px 0 15px}.bar.opt{background:#087f79}.eyebrow{font-size:12px;letter-spacing:2px;font-weight:700;color:#087f79;text-transform:uppercase}.track{background:repeating-linear-gradient(90deg,#edf2f5 0,#edf2f5 calc(25% - 1px),#cdd9e2 calc(25% - 1px),#cdd9e2 25%)}@media print{header nav,button,input,form{display:none}section{break-inside:avoid;box-shadow:none}body{background:white}}@media(max-width:600px){section{padding:14px}nav{gap:12px}input{width:100%}form label{flex:1 1 130px}form button{width:100%}}"""
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ShiftForge AI | Production intelligence</title><style>{css}</style><header><strong>ShiftForge AI</strong><p>Good Omens · IIT Patna | Production intelligence</p><nav><a href="#overview">Overview</a><a href="#schedule">Scheduling</a><a href="#factory-view">Factory simulation</a><a href="#energy">Energy</a><a href="#explain">Decision intelligence</a><a href="#risk">Risk analysis</a><a href="#recovery">Outage recovery</a><a href="/custom">Custom CSV lab</a></nav></header><main><p class="eyebrow">Operations intelligence / Research prototype</p><h1 id="overview">Production control center</h1><p><button type="button" onclick="window.print()">Print / save PDF report</button></p><details><summary>Guided jury demonstration</summary><ol><li>Compare FIFO and optimized costs.</li><li>Replay the factory schedule.</li><li>Review the 500 holdout scenarios.</li><li>Simulate an outage and inspect the recovered schedule.</li></ol></details><p class="notice">Synthetic research demonstration · Not industrially validated · Operator review required</p><div class="kpis"><div class="kpi">Optimized cost<strong>₹{opt_cost:.2f}</strong></div><div class="kpi">Cost reduction vs FIFO<strong>{savings:.1f}%</strong></div><div class="kpi">Nominal makespan<strong>{5*max(r[3] for r in nominal)} min</strong></div><div class="kpi">Jobs / machines<strong>{d.shape[0]} / {d.shape[1]}</strong></div></div><section id="schedule"><h2>Production scheduling</h2><p class="muted">ML prediction: duration and energy for {d.size} job-machine combinations.</p><div class="comparison"><div class="chart"><h3>FIFO baseline</h3>{gantt(fifo)}</div><div class="chart"><h3>Nominal schedule — optimized</h3>{gantt(nominal)}</div></div>{table(nominal)}</section><section id="factory-view"><h2>Factory simulation</h2><p>Replay the actual risk-aware schedule. Simulated time, not live machine telemetry.</p>{playback(chosen)}</section><section id="energy"><h2>Energy cost comparison</h2><div class="chart"><strong>FIFO · ₹{base_cost:.2f}</strong><div class="bar" style="width:{100*base_cost/max(base_cost,opt_cost,1e-9):.2f}%"></div><strong>Optimized · ₹{opt_cost:.2f}</strong><div class="bar opt" style="width:{100*opt_cost/max(base_cost,opt_cost,1e-9):.2f}%"></div><small>Predicted synthetic electricity costs · common scale</small></div><table><tr><th>Strategy</th><th>Predicted cost (INR)</th></tr><tr><td>FIFO</td><td>{base_cost:.2f}</td></tr><tr><td>Nominal MILP</td><td>{opt_cost:.2f}</td></tr></table></section><section id="explain"><h2>Decision intelligence</h2>{explain()}</section><section id="risk"><h2>Risk-aware schedule</h2><p class="muted">500 synthetic holdout scenarios</p>{metrics}{gantt(chosen)}{table(chosen)}</section><section id="recovery"><h2>Simulate outage — machine recovery</h2><p>Choose a machine and outage window in five-minute increments.</p><form method="post" action="/#recovery">{fields}<button>Recover schedule</button></form>{result}</section><footer>Single-operation jobs · Fixed synthetic scenarios · Outages cannot interrupt running jobs.</footer></main>{script}</html>'


class Handler(BaseHTTPRequestHandler):
    def respond(self,form=None):
        try: body=page(form).encode()
        except Exception:
            self.send_error(500,"Prototype computation failed"); return
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def custom(self,form=None):
        body=custom_app.page(form).replace("<h1>ShiftForge AI</h1>",'<p><a href="/">Back to control center</a></p><h1>Custom CSV scheduling lab</h1><p>Deterministic solver only; separate from the synthetic ML model.</p><label>Load CSV file (no header; ID, duration hours, due hour)<input type="file" accept=".csv,text/csv" id="csvfile"></label><script>document.getElementById("csvfile").addEventListener("change",async e=>{const f=e.target.files[0];if(!f)return;if(f.size>3000){alert("CSV must be under 3000 bytes");return}document.querySelector("textarea[name=jobs]").value=await f.text()})</script>').encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def api(self):
        import json
        d,e,fifo,nominal,chosen,nstats,rstats=prepare()
        def schedule(rows):
            return [{"job":int(j)+1,"machine":int(k)+1,"start_min":int(s)*5,"end_min":int(b)*5,"cost_inr":float(cost),"energy_kwh":float(e[j,k])} for j,k,s,b,cost,*_ in rows]
        def metrics(rows):
            horizon=int(max(r[3] for r in rows))
            load=[0.0]*horizon
            for j,k,s,b,*_ in rows:
                for t in range(s,b): load[t]+=float(e[j,k])*12/(b-s)
            return {"cost_inr":float(sum(r[4] for r in rows)),"makespan_min":horizon*5,"energy_kwh":float(sum(e[r[0],r[1]] for r in rows)),"peak_processing_kw":max(load),"processing_load_kw":load}
        body=json.dumps({"schema_version":"1.0","scenario":"synthetic-six-job","synthetic":True,"schedules":{name:{"jobs":schedule(rows),"metrics":metrics(rows)} for name,rows in (("fifo",fifo),("nominal",nominal),("risk_aware",chosen))},"holdout":{"scenarios":500,"nominal":{"cost_inr":float(nstats[0]),"mean_tardiness_min":float(nstats[1]),"all_on_time_fraction":float(nstats[2])},"risk_aware":{"cost_inr":float(rstats[0]),"mean_tardiness_min":float(rstats[1]),"all_on_time_fraction":float(rstats[2])}}}).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def recovery_api(self,form):
        import json
        try:
            d,e,fifo,nominal,chosen,_,_=prepare()
            cap=max(r[3] for r in chosen)
            m,s,t=(int(form[k][0]) for k in ("machine","start","duration"))
            if not 1<=m<=d.shape[1] or not 0<=s<=cap*5 or not 5<=t<=60 or s%5 or t%5:
                raise ValueError("Use valid machine and five-minute increments.")
            out=recover(chosen,d,e,s//5,(m-1,s//5,(s+t)//5),cap+12,due=cap)
            def rows(items):
                return [{"job":int(j)+1,"machine":int(k)+1,"start_min":int(a)*5,"end_min":int(b)*5,"cost_inr":float(cost)} for j,k,a,b,cost,*_ in items]
            payload={"synthetic":True,"before":rows(chosen),"after":rows(out),"makespan_min":int(max(r[3] for r in out))*5,"cost_inr":float(sum(r[4] for r in out))}
            status=200
        except (KeyError,IndexError,ValueError,RuntimeError,AssertionError) as exc:
            payload={"error":str(exc)}
            status=422
        body=json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.end_headers()
    def do_GET(self):
        if urlsplit(self.path).path=="/healthz":
            body=b"ok"
            self.send_response(200)
            self.send_header("Content-Type","text/plain")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if urlsplit(self.path).path=="/api/v1/benchmark": self.api()
        elif urlsplit(self.path).path=="/control-room":
            from pathlib import Path
            body=Path(__file__).with_name("control-room.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif urlsplit(self.path).path=="/custom": self.custom()
        else: self.respond()
    def do_POST(self):
        try: n=int(self.headers.get("Content-Length",0))
        except ValueError: self.send_error(400); return
        if not 0<=n<=4096: self.send_error(413); return
        form=parse_qs(self.rfile.read(n).decode(),keep_blank_values=True)
        if urlsplit(self.path).path=="/api/v1/recovery": self.recovery_api(form)
        elif urlsplit(self.path).path=="/custom": self.custom(form)
        else: self.respond(form)
if __name__=="__main__":
    print("Open http://127.0.0.1:8000")
    import os
    HTTPServer(("0.0.0.0",int(os.environ.get("PORT","8000"))),Handler).serve_forever()
