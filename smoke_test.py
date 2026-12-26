import subprocess,sys,time,urllib.request,urllib.error,json
p=subprocess.Popen([sys.executable,'app.py','--no-browser','--port','8063'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
u='http://127.0.0.1:8063'
try:
    for i in range(60):
        try:
            with urllib.request.urlopen(u,timeout=.5) as r:assert r.status==200
            break
        except OSError:time.sleep(.25)
    else:raise RuntimeError('Server not running')
    def get(path):
        with urllib.request.urlopen(u+path) as r:return r.read()
    def call(op,x):
        with urllib.request.urlopen(urllib.request.Request(u+'/api/'+op,data=json.dumps(x).encode(),headers={'Content-Type':'application/json'})) as r:return json.load(r)
    d=json.loads(get('/api/data'));assert len(d['pairs'])==11 and len(d['validation'])==1225
    assert len(get('/style.css'))>100 and len(get('/app.js'))>100
    assert len(call('market',{'pair':'USD/INR','days':252}))==252
    assert call('pricing',dict(s=83,k=83,t=.5,d=.06,f=.04,v=.1,type='call',n=100000,quote='INR'))['iv']['status']=='SOLVED'
    assert abs(call('parity',dict(base='USD',quote='INR',t=1,d=.06,f=.04,infl_d=.045,infl_f=.025))['triangle'])<1e-10
    assert len(call('swap',dict(book='cross_currency_swap_contracts',id='X001'))['legs'])==1
    assert len(call('forecast',dict(pair='USD/INR',horizon=5))['metrics'])==3
    assert len(call('hedge',dict(currency='USD',n=100000,t=.5,v=.1,shock=-.1))['series'])==5
    assert call('risk',dict(method='historical',horizon=1,confidence=.95))['es']>0
    assert abs(call('stress',dict(allshock=0,usd=0,ds=0,fs=0,vs=0,basis=0))['portfolio_spot_pnl_inr'])<1e-6
    print('HTTP smoke checks passed.')
finally:p.terminate();p.wait()
