from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from html import escape
import scheduler, bounded, global_solver

DEFAULT='\n'.join(f'{j},{d},{due}' for j,d,due in scheduler.JOBS)

def run(jobs_text,power_text,peak,off):
    jobs=[]
    for line in jobs_text.strip().splitlines():
        j,d,due=line.split(','); jobs.append((j.strip(),int(d),int(due)))
    power=tuple(map(int,power_text.split(',')))
    if not 1<=len(jobs)<=20 or len({j for j,_,_ in jobs})!=len(jobs) or any(not j or not 1<=d<=8 or not 1<=due<=100 for j,d,due in jobs): raise ValueError('Use 1–20 unique jobs, duration 1–8 hours, due hour 1–100.')
    if len(power)!=3 or any(not 1<=p<=100 for p in power) or not 1<=peak<=100 or not 1<=off<=100: raise ValueError('Use three machine powers and tariffs between 1 and 100.')
    # Single-threaded demo: temporarily configure existing modules, restore even on failure.
    modules=(scheduler,bounded,global_solver); saved=[(m.POWER,m.tariff) for m in modules]
    try:
        for m in modules: m.POWER=power; m.tariff=lambda h: peak if 4<=h<10 else off
        base=bounded.baseline(jobs); opt,status=global_solver.solve(jobs)
        return base,opt,scheduler.metrics(base),scheduler.metrics(opt),status
    finally:
        for m,(p,t) in zip(modules,saved): m.POWER=p; m.tariff=t

def gantt(rows,cap):
    out=''
    for m in range(3):
        out+=f'<div class="lane"><b>M{m+1}</b><div class="track">'
        for j,k,s,e,*_ in rows:
            if k==m: out+=f'<span style="left:{100*s/cap}%;width:{100*(e-s)/cap}%" title="{escape(j)}: {s}–{e}h">{escape(j)}</span>'
        out+='</div></div>'
    return out+f'<small>0 to {cap} hours · hover over jobs for timing</small>'

def page(form=None):
    f=form or {}; jobs=f.get('jobs',[DEFAULT])[0]; power=f.get('power',['10,12,15'])[0]; peak=f.get('peak',['10'])[0]; off=f.get('off',['6'])[0]; result=''
    if form is not None:
        try:
            b,o,x,y,status=run(jobs,power,int(peak),int(off)); cap=x['makespan']; result=f'<h2>Results</h2><p>Solver status: {status} (0 = optimal; other statuses not certified).</p><table><tr><th>Metric</th><th>FIFO</th><th>Optimized</th></tr>'+''.join(f'<tr><td>{k}</td><td>{x[k]}</td><td>{y[k]}</td></tr>' for k in x)+f'</table><h3>FIFO</h3>{gantt(b,cap)}<h3>Optimized</h3>{gantt(o,cap)}'
        except (ValueError,AssertionError) as e: result='<p role="alert">Invalid input or solver validation failed: '+escape(str(e))+'</p>'
    return f'''<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ShiftForge AI</title><style>body{{font:16px system-ui;max-width:850px;margin:32px auto;padding:0 18px;color:#19333b}}textarea,input{{font:inherit;padding:8px;border:1px solid #aab9bc;border-radius:5px}}label{{display:block;margin:12px 0}}button{{background:#087f79;color:white;border:0;padding:12px 20px;border-radius:6px;font:inherit}}table{{width:100%;border-collapse:collapse}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #ddd}}.lane{{display:flex;gap:12px;margin:8px 0}}.track{{position:relative;background:#e8eeee;height:30px;flex:1}}.track span{{position:absolute;background:#087f79;color:white;text-align:center;overflow:hidden;height:28px;line-height:28px;border-right:1px solid white;box-sizing:border-box}}small{{color:#52666a}}</style><h1>ShiftForge AI</h1><p>Scheduling laboratory · synthetic inputs · deterministic MILP, no ML yet</p><form method="post"><label>Jobs (ID, duration hours, due hour)<br><textarea name="jobs" rows="10" cols="30">{escape(jobs)}</textarea></label><label>Machine power (kW, three values) <input name="power" value="{escape(power)}"></label><label>Peak tariff (INR/kWh, hours 4–10) <input name="peak" value="{escape(peak)}"></label><label>Off-peak tariff <input name="off" value="{escape(off)}"></label><button>Run optimization</button></form>{result}<p><small>Single-operation interchangeable machines; no idle power or breakdown modeling. Local demonstration only.</small></p></html>'''

class Handler(BaseHTTPRequestHandler):
    def send_page(self,body):
        data=body.encode(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self): self.send_page(page())
    def do_POST(self):
        n=int(self.headers.get('Content-Length',0))
        if n>16000: self.send_error(413); return
        self.send_page(page(parse_qs(self.rfile.read(n).decode(),keep_blank_values=True)))
if __name__=='__main__':
    print('Open http://127.0.0.1:8000'); HTTPServer(('127.0.0.1',8000),Handler).serve_forever()
