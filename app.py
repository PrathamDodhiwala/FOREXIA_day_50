from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import lru_cache
from pathlib import Path
import argparse,threading,webbrowser
from engine import *
from validate import run
def clean(x):
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple,np.ndarray)):return [clean(v) for v in x]
    if isinstance(x,np.generic):x=x.item()
    if isinstance(x,float) and not math.isfinite(x):return None
    return x
@lru_cache
def initial():
    m=MASTER.reset_index().to_dict('records');q=H.groupby('pair',sort=False).tail(1).to_dict('records');v=run()
    return dict(master=m,pairs=q,exposures=E.to_dict('records'),aggregate=AGG.to_dict('records'),contracts={k:len(v) for k,v in BOOK.items()},scenarios=SC.reset_index().to_dict('records'),validation=v.to_dict('records'),correlation=np.corrcoef(RET,rowvar=False),currencies=FOREIGN,days=len(LEVELS),history_rows=len(H),effective=read('effective_exchange_rates').to_dict('records'),risk=risk('historical',1,.95)['var'],es=risk('historical',1,.95)['es'])
def endpoint(op,p):
    if op=='market':
        h=H[H.pair==p['pair']].sort_values('date');n=int(p.get('days',252));h=h.tail(n)
        return h.to_dict('records')
    if op=='parity':
        a,b=p['base'],p['quote'];s=S[a]/S[b];t=float(p['t']);d=float(p['d']);f=float(p['f']);i=float(p['infl_d']);j=float(p['infl_f']);r=forward(s,s,t,d,f,1)
        return dict(spot=s,inverse=1/s,**r,ppp=s*math.exp((i-j)*t),real_domestic=math.exp(d-i)-1,triangle=S[a]/S['USD']*S['USD']/S[b]-s)
    if op=='pricing':
        s,k,t,d,f,v=[float(p[x]) for x in ('s','k','t','d','f','v')];typ=p['type'];n=float(p['n']);prem=price(s,k,t,d,f,v,typ);fw=forward(s,k,t,d,f,n)
        x=np.linspace(s*.75,s*1.25,81);return dict(premium=prem,quote=prem*n,inr=prem*n*S[p['quote']],greeks=greeks(s,k,t,d,f,v,typ),iv=solve_iv(s,k,t,d,f,float(p['observed']) if p.get('observed') is not None else prem,typ) if t>0 else None,**fw,axis=x,prices=[price(z,k,t,d,f,v,typ) for z in x],payoff=[max((1 if typ=='call' else -1)*(z-k),0) for z in x])
    if op=='contracts':return BOOK[p['book']]
    if op=='swap':
        x=next(x for x in BOOK[p['book']] if x['contract_id']==p['id']);return dict(contract=x,**swap_value(x,S,float(p.get('ds',0)),float(p.get('fs',0)),float(p.get('basis',0))))
    if op=='forecast':return forecast(p['pair'],int(p['horizon']))
    if op=='hedge':
        n,t,v=map(float,(p['n'],p['t'],p['v']));s=S[p['currency']];d=rd('INR',t);f=rd(p['currency'],t);axis=np.linspace(s*.75,s*1.25,81)
        return dict(axis=axis,series={k:[hedge(k,n,t,z,s,d,f,v)['hedged'] for z in axis] for k in ['unhedged','forward_full','forward_half','option','collar']},point=[hedge(k,n,t,s*(1+float(p['shock'])),s,d,f,v) for k in ['unhedged','forward_full','forward_half','option','collar','money_market','fx_swap','ccs','natural','rolling','diversified']])
    if op=='risk':
        r=risk(p['method'],int(p['horizon']),float(p['confidence']));loss=r.pop('losses');hist=np.histogram(loss,bins=40) if loss else ([],[])
        return dict(**r,hist=(hist[0].tolist() if loss else []),edges=(hist[1].tolist() if loss else []),component=(-W*MEAN+norm.ppf(.95)*W*(COV@W)/math.sqrt(W@COV@W)).tolist())
    if op=='stress':return stress(*[float(p[k]) for k in ['allshock','usd','ds','fs','vs','basis']])
    raise ValueError('UNKNOWN_OPERATION')
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(Path(__file__).parent/'web'),**kw)
    def send(self,x,status=200):
        b=json.dumps(clean(x),allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.path=='/api/data':
            try:self.send(initial())
            except Exception as e:self.send({'error':str(e)},500)
        else:super().do_GET()
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length',0))
            if n>1000000:raise ValueError('REQUEST_TOO_LARGE')
            self.send(endpoint(self.path[5:],json.loads(self.rfile.read(n))))
        except Exception as e:self.send({'error':str(e)},400)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--port',type=int,default=8050);a.add_argument('--no-browser',action='store_true');a=a.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler);url=f'http://127.0.0.1:{a.port}';print('FOREXIA — '+url,flush=True)
    if not a.no_browser:threading.Timer(.7,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
