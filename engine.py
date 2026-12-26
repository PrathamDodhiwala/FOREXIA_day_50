"""Independent FOREXIA pricing and risk engine. Synthetic inputs, INR reporting."""
from pathlib import Path
from functools import lru_cache
import math,json
import numpy as np
import pandas as pd
from scipy.special import ndtr
from scipy.stats import norm
from scipy.optimize import brentq
DATA=Path(__file__).parent/'finance'
@lru_cache
def read(name):return pd.read_csv(DATA/(name+'.csv'))
MASTER=read('currency_master').set_index('currency')
S=MASTER.inr_per_unit.to_dict()
CUR=read('source_swapex_curve')
H=read('historical_fx_rates')
PAIRS=list(H.pair.unique())
FOREIGN=[c for c in S if c!='INR']
E=read('corporate_currency_exposures').copy()
E['inr_equivalent']=E.amount_foreign*E.currency.map(S);E['gross_inr']=E.inr_equivalent.abs()
E['current_value_inr']=np.where(E.derivative_flag,0,E.inr_equivalent)
AGG=E.groupby('currency').agg(net_inr=('inr_equivalent','sum'),gross_inr=('gross_inr','sum'),net_foreign=('amount_foreign','sum'),current_value_inr=('current_value_inr','sum')).reset_index()
AGG['gross_weight']=AGG.gross_inr/AGG.gross_inr.sum()
LEVELS=H.pivot(index='date',columns='pair',values='close')[[c+'/INR' for c in FOREIGN]].to_numpy()
RET=LEVELS[1:]/LEVELS[:-1]-1
W=AGG.set_index('currency').loc[FOREIGN,'net_inr'].to_numpy()
COV=np.cov(RET,rowvar=False);MEAN=RET.mean(axis=0)
def rd(c,t):return float(np.interp(t,CUR.years,CUR.continuous_zero_rate)) if c=='INR' else float(MASTER.loc[c,'rate_1y'])
def finite(*x):return all(math.isfinite(float(a)) for a in x)
def check(s,k,t,d,f,v,typ):
    if not finite(s,k,t,d,f,v) or min(s,k)<=0 or min(t,v)<0 or typ not in ('call','put'):raise ValueError('INVALID_INPUT')
def price(s,k,t,d,f,v,typ):
    check(s,k,t,d,f,v,typ);z=1 if typ=='call' else -1
    a=s*math.exp(-f*t);b=k*math.exp(-d*t)
    if t*v==0:return max(z*(a-b),0)
    w=v*math.sqrt(t);d1=(math.log(s/k)+(d-f+.5*v*v)*t)/w;d2=d1-w
    return float(max(0,z*(a*ndtr(z*d1)-b*ndtr(z*d2))))
def greeks(s,k,t,d,f,v,typ):
    check(s,k,t,d,f,v,typ)
    if v*t==0:return dict.fromkeys(['delta','gamma','vega','theta_per_year','rho_domestic','rho_foreign'],None)
    z=1 if typ=='call' else -1;rt=math.sqrt(t);a=math.exp(-f*t);b=math.exp(-d*t);d1=(math.log(s/k)+(d-f+.5*v*v)*t)/(v*rt);d2=d1-v*rt;p=math.exp(-.5*d1*d1)/math.sqrt(2*math.pi)
    delta=z*a*ndtr(z*d1)
    return dict(delta=delta,gamma=a*p/(s*v*rt),vega=s*a*p*rt,theta_per_year=-s*a*p*v/(2*rt)+z*f*s*a*ndtr(z*d1)-z*d*k*b*ndtr(z*d2),rho_domestic=z*k*t*b*ndtr(z*d2),rho_foreign=-t*s*delta)
def solve_iv(s,k,t,d,f,p,typ):
    check(s,k,t,d,f,0,typ);z=1 if typ=='call' else -1
    lo=price(s,k,t,d,f,0,typ);hi=s*math.exp(-f*t) if z==1 else k*math.exp(-d*t)
    if not finite(p) or t<=0 or p<lo-1e-10 or p>=hi:raise ValueError('NO_IV')
    if abs(p-lo)<1e-10:return dict(vol=0.,residual=lo-p,iterations=0,status='DEGENERATE_INTRINSIC')
    fn=lambda v:price(s,k,t,d,f,v,typ)-p
    if fn(5)<0:raise ValueError('NO_IV')
    r,info=brentq(fn,1e-10,5,xtol=1e-12,maxiter=200,full_output=True)
    return dict(vol=r,residual=fn(r),iterations=info.iterations,status='SOLVED')
def forward(s,k,t,d,f,n):
    if not finite(s,k,t,d,f,n) or s<=0 or k<=0 or t<0:raise ValueError('INVALID_INPUT')
    F=s*math.exp((d-f)*t)
    return dict(forward=F,points=F-s,mtm=n*(s*math.exp(-f*t)-k*math.exp(-d*t)),settlement=n*(s-k))
def opt_args(x):return tuple(x[k] for k in ['spot','strike','years','domestic_rate','foreign_rate','volatility','option_type'])
def fw_args(x):return tuple(x[k] for k in ['spot','strike','years','domestic_rate','foreign_rate','notional_base'])
def swap_value(x,spots=S,ds=0,fs=0,basis=0):
    a,b=x['base_currency'],x['quote_currency'];t=x['years'];s=spots[a]/spots[b];shift=lambda c:ds if c=='INR' else fs
    if 'far_base' in x:
        pv1=x['far_base']*math.exp(-(rd(a,t)+shift(a))*t);pv2=x['far_quote']*math.exp(-(rd(b,t)+shift(b))*t)
        return dict(mtm=s*pv1+pv2,legs=[dict(time=t,base_cash=x['far_base'],quote_cash=x['far_quote'],base_pv=pv1,quote_pv=pv2)])
    times=np.arange(1,round(t*x['frequency'])+1)/x['frequency'];prev=0;legs=[]
    for u in times:
        accr=u-prev;r=(math.exp((rd(a,u)+shift(a))*u-(rd(a,prev)+shift(a))*prev)-1)/accr if x['base_floating'] else x['base_coupon']
        c1=x['base_notional']*(r*accr+(abs(u-t)<1e-10));c2=-x['quote_notional']*(x['quote_coupon']*accr+(abs(u-t)<1e-10))
        legs.append(dict(time=float(u),base_cash=c1,quote_cash=c2,base_pv=c1*math.exp(-(rd(a,u)+shift(a)+basis)*u),quote_pv=c2*math.exp(-(rd(b,u)+shift(b))*u)));prev=u
    return dict(mtm=sum(s*l['base_pv']+l['quote_pv'] for l in legs),legs=legs)
BOOK={n:read(n).to_dict('records') for n in ['fx_forward_contracts','fx_option_contracts','fx_swap_contracts','cross_currency_swap_contracts']}
SC=read('fx_stress_scenarios').set_index('scenario_id')
def stress(allshock,usd,ds,fs,vs,basis):
    if not finite(allshock,usd,ds,fs,vs,basis) or min(allshock,usd)<=-1:raise ValueError('INVALID_SHOCK')
    new={c:S[c]*(1+allshock)*(1+usd if c=='USD' else 1) for c in FOREIGN};new['INR']=1
    e=E.copy();e['pnl']=e.amount_foreign*(e.currency.map(new)-e.currency.map(S))
    trans=e[(e.classification=='transaction')&~e.derivative_flag];term=-float(trans.pnl.sum());mtm=0
    for x in trans.itertuples():
        t=x.years;s=S[x.currency];k=s*math.exp((rd('INR',t)-rd(x.currency,t))*t)
        mtm-=x.amount_foreign*(new[x.currency]*math.exp(-(rd(x.currency,t)+fs)*t)-k*math.exp(-(rd('INR',t)+ds)*t))
    standalone=0
    for x in BOOK['fx_forward_contracts']+BOOK['fx_option_contracts']:
        a,b=x['base_currency'],x['quote_currency'];p=dict(x);p.update(spot=new[a]/new[b],domestic_rate=x['domestic_rate']+(ds if b=='INR' else fs),foreign_rate=x['foreign_rate']+(ds if a=='INR' else fs))
        if 'option_type' in x:
            p['volatility']=max(.0001,x['volatility']+vs);old=price(*opt_args(x))*x['notional_base'];val=price(*opt_args(p))*x['notional_base']
        else:old=forward(*fw_args(x))['mtm'];val=forward(*fw_args(p))['mtm']
        standalone+=val*new[b]-old*S[b]
    for x in BOOK['fx_swap_contracts']+BOOK['cross_currency_swap_contracts']:
        standalone+=(swap_value(x,new,ds,fs,basis)['mtm']-swap_value(x)['mtm'])
    pnl=float(e.pnl.sum())
    return dict(portfolio_spot_pnl_inr=pnl,forward_hedge_mtm_inr=mtm,forward_hedge_terminal_pnl_inr=term,hedged_pnl_inr=pnl+term,standalone_derivative_pnl_inr=standalone,import_cost_change_inr=-float(e[e.exposure_type=='import'].pnl.sum()),export_revenue_change_inr=float(e[e.exposure_type=='export'].pnl.sum()),debt_cost_change_inr=-float(e[e.exposure_type=='foreign_loan'].pnl.sum()),currencies=[dict(currency=c,pnl=float(g.pnl.sum()),spot=new[c]) for c,g in e.groupby('currency')])
def scenario(sid):
    x=SC.loc[sid];return stress(*[x[k] for k in ['all_foreign_spot_shock','usd_incremental_shock','inr_rate_shift','foreign_rate_shift','vol_shift','basis_shift']])
def hedge(strategy,n,t,st,s=None,d=None,f=None,v=.1):
    s=S['USD'] if s is None else s;d=rd('INR',t) if d is None else d;f=rd('USD',t) if f is None else f
    check(s,st,t,d,f,v,'call');F=s*math.exp((d-f)*t);sgn=1 if n>=0 else -1;cost=0
    frac=1 if strategy in ['forward_full','money_market','fx_swap','ccs'] else .5 if strategy in ['forward_half','natural','rolling','diversified'] else 0
    hg=n*frac*(F-st) if strategy not in ['natural','diversified'] else -n*frac*(st-s)
    if strategy=='option':
        hg=abs(n)*max(sgn*(F-st),0);cost=abs(n)*price(s,F,t,d,f,v,'put' if n>0 else 'call')*math.exp(d*t)
    elif strategy=='collar':
        lo=.95*F;hi=1.05*F;hg=abs(n)*(max(lo-st,0)-max(st-hi,0))*sgn
        cost=abs(n)*(price(s,lo,t,d,f,v,'put')-price(s,hi,t,d,f,v,'call'))*sgn*math.exp(d*t)
    return dict(strategy=strategy,unhedged=n*st,hedge=hg,cost=cost,hedged=n*st+hg-cost,forward=F)
def risk(method,horizon,confidence,seed=502026):
    if horizon not in [1,5,10] or confidence not in [.95,.99]:raise ValueError('INVALID_RISK_INPUT')
    m=float(W@MEAN*horizon);sd=math.sqrt(W@COV@W*horizon);z=norm.ppf(confidence)
    if method=='parametric':return dict(var=-m+z*sd,es=-m+sd*norm.pdf(z)/(1-confidence),losses=[])
    if method=='historical':loss=-((LEVELS[horizon:]/LEVELS[:-horizon]-1)@W)
    elif method=='monte_carlo':loss=np.random.default_rng(seed).normal(-m,sd,100000)
    else:raise ValueError('INVALID_METHOD')
    q=float(np.quantile(loss,confidence));return dict(var=q,es=float(loss[loss>=q].mean()),losses=loss.tolist())
def forecast(pair,horizon):
    x=H[H.pair==pair].sort_values('date');a=x.close.to_numpy();dates=x.date.to_numpy();rows=[]
    for i in range(20,len(a)-horizon):
        if dates[i]<'2026-01-01':continue
        actual=a[i+horizon];rw=a[i];ma=a[i-19:i+1].mean();lr=np.diff(np.log(a[max(0,i-252):i+1]));mu=lr.mean();sig=lr.std(ddof=1);gbm=a[i]*math.exp(mu*horizon)
        for name,pred in [('Random walk',rw),('MA20',ma),('GBM median',gbm)]:
            lo=a[i]*math.exp(mu*horizon-1.96*sig*math.sqrt(horizon));hi=a[i]*math.exp(mu*horizon+1.96*sig*math.sqrt(horizon))
            rows.append(dict(model=name,origin=dates[i],target=dates[i+horizon],actual=float(actual),forecast=float(pred),direction=int(np.sign(pred-a[i])==np.sign(actual-a[i])),lo=lo if name=='GBM median' else None,hi=hi if name=='GBM median' else None))
    out=[]
    for name in ['Random walk','MA20','GBM median']:
        r=[z for z in rows if z['model']==name];err=np.array([z['forecast']-z['actual'] for z in r]);out.append(dict(model=name,mae=np.abs(err).mean(),rmse=np.sqrt(np.mean(err**2)),direction=np.mean([z['direction'] for z in r]),coverage=np.mean([z['lo']<=z['actual']<=z['hi'] for z in r]) if name=='GBM median' else None))
    return dict(metrics=out,rows=rows)
