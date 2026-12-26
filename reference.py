"""FOREXIA deterministic reference builder. Python 3, numpy pandas scipy."""
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
from math import exp,log,sqrt
import json
P=Path(__file__).resolve().parent
rng=np.random.default_rng(502026)
dates=pd.bdate_range('2021-12-17','2026-12-18'); asof=dates[-1]
cc=['INR','USD','EUR','GBP','JPY','CHF','AUD','CAD','SGD']
pairs=[(x,'INR') for x in cc[1:]]+[('EUR','USD'),('GBP','USD'),('USD','JPY')]
base=np.array([1,75,85,100,.66,81,54,59,55])
vol=np.array([0,.075,.10,.105,.11,.095,.12,.10,.075])
rates0=np.array([.06,.042,.027,.039,.008,.012,.037,.032,.028])
infl=np.array([.045,.025,.022,.027,.015,.012,.025,.024,.021])
curve=pd.read_csv(P/'source_swapex_curve.csv'); tenor=pd.read_csv(P/'source_tenor_curve.csv')
def rd(c,t): return float(np.interp(t,curve.years,curve.continuous_zero_rate)) if c=='INR' else rates0[cc.index(c)]
def save(name,rows):
 d=rows.copy() if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)
 if 'years' in d and 'contract_id' in d: d['valuation_date']=str(asof.date());d['maturity_date']=[str((asof+pd.Timedelta(days=round(365*t))).date()) for t in d.years]
 d.to_csv(P/(name+'.csv'),index=False,float_format='%.12g'); return d
def gk(s,k,t,d,f,v,typ):
 if min(s,k)<=0 or t<0 or v<0: raise ValueError('INVALID_INPUT')
 z=1 if typ=='call' else -1
 if t==0 or v==0:return max(z*(s*exp(-f*t)-k*exp(-d*t)),0)
 a=(log(s/k)+(d-f+v*v/2)*t)/(v*sqrt(t)); b=a-v*sqrt(t)
 return z*(s*exp(-f*t)*norm.cdf(z*a)-k*exp(-d*t)*norm.cdf(z*b))
def greeks(s,k,t,d,f,v,typ):
 z=1 if typ=='call' else -1;a=(log(s/k)+(d-f+v*v/2)*t)/(v*sqrt(t));b=a-v*sqrt(t)
 delta=z*exp(-f*t)*norm.cdf(z*a); gamma=exp(-f*t)*norm.pdf(a)/(s*v*sqrt(t)); vega=s*exp(-f*t)*norm.pdf(a)*sqrt(t)
 theta=-s*exp(-f*t)*norm.pdf(a)*v/(2*sqrt(t))+z*f*s*exp(-f*t)*norm.cdf(z*a)-z*d*k*exp(-d*t)*norm.cdf(z*b)
 return dict(delta=delta,gamma=gamma,vega=vega,theta_per_year=theta,rho_domestic=z*k*t*exp(-d*t)*norm.cdf(z*b),rho_foreign=-t*s*delta)
def iv(s,k,t,d,f,p,typ):
 z=1 if typ=='call' else -1;lo=max(z*(s*exp(-f*t)-k*exp(-d*t)),0);hi=s*exp(-f*t) if z==1 else k*exp(-d*t)
 if t<=0 or p<lo-1e-10 or p>=hi: raise ValueError('NO_IV')
 if abs(p-lo)<1e-10:return 0.
 return brentq(lambda v:gk(s,k,t,d,f,v,typ)-p,1e-10,5,xtol=1e-13)
# Common latent INR currency values; correlated innovations with USD-common factor.
n=len(dates); z=rng.normal(size=(n,9)); common=rng.normal(size=(n,1)); ret=(.015/252+vol*(.45*common+sqrt(1-.45**2)*z)/sqrt(252));ret[:,0]=0;ret[0]=0
levels=base*np.exp(np.cumsum(ret,axis=0));levels[:,0]=1
# shared intraday snapshots, pair highs/lows over same simulated observations
intr=levels[:,None,:]*np.exp(rng.normal(size=(n,8,9))*vol/np.sqrt(252)*.2);intr[:,:,0]=1
opens=np.vstack([levels[0],levels[:-1]]); snapshots=np.concatenate([opens[:,None,:],intr,levels[:,None,:]],axis=1)
ratehist=rates0+ .003*np.sin(np.arange(n)[:,None]/150+np.arange(9));ratehist[-1]=[rd(c,1) for c in cc]
master=save('currency_master',[dict(currency=c,reporting_currency='INR',inr_per_unit=levels[-1,i],rate_1y=ratehist[-1,i],annual_inflation_assumption=infl[i],source='synthetic') for i,c in enumerate(cc)])
hist=[]; vols=[]
for a,b in pairs:
 i,j=cc.index(a),cc.index(b); x=levels[:,i]/levels[:,j]; snap=snapshots[:,:,i]/snapshots[:,:,j]; lr=pd.Series(np.log(x)).diff(); rv=lr.rolling(21).std()*sqrt(252); ew=lr.ewm(alpha=.06,adjust=False).std(bias=False)*sqrt(252)
 frame=pd.DataFrame(dict(date=dates.strftime('%Y-%m-%d'),pair=a+'/'+b,base_currency=a,quote_currency=b,open=snap[:,0],high=snap.max(axis=1),low=snap.min(axis=1),close=x,bid=x*(1-.0002),ask=x*(1+.0002),simple_return=pd.Series(x).pct_change(),log_return=lr,rate_differential=ratehist[:,j]-ratehist[:,i],realised_vol_21d=rv,source='synthetic'))
 hist.append(frame); vols.append(frame[['date','pair','realised_vol_21d']].assign(ewma_vol=ew))
h=save('historical_fx_rates',pd.concat(hist,ignore_index=True));vv=save('fx_volatility_data',pd.concat(vols,ignore_index=True))
save('currency_interest_rates',[dict(date=str(dt.date()),currency=c,tenor_years=1,continuous_rate=ratehist[k,i],source='synthetic' if k!=n-1 or c!='INR' else 'SWAPEX 1Y') for k,dt in enumerate(dates) for i,c in enumerate(cc)])
save('macroeconomic_indicators',[dict(date=str(dt.date()),currency=c,annual_inflation=infl[i],cpi_index=100*exp(infl[i]*(dt-dates[0]).days/365),source='synthetic constant inflation') for dt in dates[::21] for i,c in enumerate(cc)])
S=dict(zip(cc,levels[-1])); tests=[]
def test(category,inputs,formula,result,tol=1e-8,error=''):
 tests.append(dict(test_id=f'FX-{len(tests)+1:04}',category=category,input_values=json.dumps(inputs),financial_formula=formula,expected_result=result,absolute_tolerance=tol,expected_error_condition=error,application_actual_result='',application_pass_fail='PENDING'))
cross=[]; parity=[]; fw=[]; fp=[]; opt=[]; op=[]; gr=[]; swaps=[]; ccs=[]; sp=[]; hedge=[]; exposures=[]
for a,b in pairs:
 s=S[a]/S[b]; cross.append(dict(pair=a+'/'+b,base_inr=S[a],quote_inr=S[b],cross_rate=s,inverse=1/s))
 test('cross',dict(a=S[a],b=S[b]),'a/b',s);test('inverse',dict(s=s),'1/s',1/s)
 for t in [.25,.5,1,2]:
  d,f=rd(b,t),rd(a,t);F=s*exp((d-f)*t); D=exp(-d*t); Q=exp(-f*t)
  parity.append(dict(pair=a+'/'+b,years=t,spot=s,domestic_rate=d,foreign_rate=f,forward=F,domestic_df=D,foreign_df=Q,forward_points=F-s,uip_expected_spot=F,relative_ppp=s*exp((infl[cc.index(b)]-infl[cc.index(a)])*t),fisher_real_domestic=(exp(d-infl[cc.index(b)])-1)))
  test('CIP',dict(s=s,d=d,f=f,t=t),'S*exp((d-f)*T)',F)
  N=100000;K=F*.99; idx=f'F{len(fw)+1:03}'; fw.append(dict(contract_id=idx,pair=a+'/'+b,base_currency=a,quote_currency=b,valuation_date=str(asof.date()),years=t,notional_base=N,strike=K,spot=s,domestic_rate=d,foreign_rate=f,settlement='NDF_quote' if len(fw)%4==0 else 'deliverable',position='long_base'))
  val=N*(s*Q-K*D);fp.append(dict(contract_id=idx,forward=F,forward_points=F-s,mtm_quote=val,settlement_at_spot_quote=N*(s-K),mtm_inr=val*S[b]));test('forward MTM',fw[-1],'N*(S*Df-K*Dd)',val,1e-5)
  for m in [.95,1,1.05]:
   k=F*m;v=float(vv[vv.pair==a+'/'+b].ewma_vol.iloc[-1]);c=gk(s,k,t,d,f,v,'call');p=gk(s,k,t,d,f,v,'put')
   test('option parity',dict(s=s,k=k,t=t,d=d,f=f,c=c,p=p),'C-P=S*Df-K*Dd',s*Q-k*D,1e-8)
   for typ in ['call','put']:
    oid=f'O{len(opt)+1:04}'; price=gk(s,k,t,d,f,v,typ); ivv=iv(s,k,t,d,f,price,typ)
    obj=dict(contract_id=oid,pair=a+'/'+b,base_currency=a,quote_currency=b,valuation_date=str(asof.date()),years=t,spot=s,strike=k,domestic_rate=d,foreign_rate=f,volatility=v,option_type=typ,notional_base=N,premium_currency=b);opt.append(obj);op.append(dict(contract_id=oid,premium_per_base=price,premium_quote=N*price,premium_inr=N*price*S[b],implied_vol=ivv));g=greeks(s,k,t,d,f,v,typ);gr.append(dict(contract_id=oid,**g))
    test('GK price',obj,'GK discounted European payoff',price,1e-8);test('IV',dict(**obj,premium=price),'Brent GK inverse',ivv,1e-7)
    if m==1:test('delta',obj,'signed discounted N(d1)',g['delta'],1e-7)
    assert abs(c-p-(s*Q-k*D))<1e-9
    eps=s*1e-4; fd=(gk(s+eps,k,t,d,f,v,typ)-gk(s-eps,k,t,d,f,v,typ))/(2*eps);assert abs(fd-g['delta'])<1e-5
# FX swaps: near settled today, far receivable base, pay quote; CCS receive base.
def ccvalue(a,b,s,N,M,t,cf,cd,sd=0,sf=0,basis=0,floating=False):
 times=np.arange(.5,t+.01,.5); prev=0;v1=0;v2=0
 for u in times:
  df=exp(-(rd(a,u)+sf+basis)*u);dd=exp(-(rd(b,u)+sd)*u)
  rate=2*(exp((rd(a,u)+sf)*u-(rd(a,prev)+sf)*prev)-1) if floating else cf
  v1+=N*(rate/2+(1 if u==t else 0))*df;v2+=M*(cd/2+(1 if u==t else 0))*dd;prev=u
 return s*v1-v2
for a in cc[1:]:
 s=S[a]; b='INR'; N=1e5
 for t in [.5,1,2]:
  d,f=rd(b,t),rd(a,t); F=s*exp((d-f)*t);k=F*1.002
  sid=f'S{len(swaps)+1:03}';swaps.append(dict(contract_id=sid,base_currency=a,quote_currency=b,years=t,near_base=-N,near_quote=N*s,far_base=N,far_quote=-N*k,near_status='settled_today'))
  v=N*(s*exp(-f*t)-k*exp(-d*t));sp.append(dict(contract_id=sid,type='FX_swap',mtm_quote=v));test('FX swap',swaps[-1],'PV far leg, near settled',v,1e-5)
  for floating in [False,True]:
   cid=f'X{len(ccs)+1:03}'; cf=f+.001;cd=d+.001; M=N*s
   ccs.append(dict(contract_id=cid,base_currency=a,quote_currency=b,years=t,base_notional=N,quote_notional=M,base_coupon=cf,quote_coupon=cd,base_floating=floating,frequency=2,initial_base=-N,initial_quote=M,initial_status='settled_today',basis=0))
   val=ccvalue(a,b,s,N,M,t,cf,cd,floating=floating);sp.append(dict(contract_id=cid,type='CCS',mtm_quote=val));test('CCS',ccs[-1],'spot*PV base leg - PV quote leg',val,1e-5)
types=['receivable','payable','foreign_loan','import','export','subsidiary_cashflow','investment','FX_derivative']
for i in range(144):
 a=cc[1+i%8]; typ=types[(i//8)%8]; sign=-1 if typ in ['payable','foreign_loan','import'] else 1
 if typ=='FX_derivative':sign=(-1)**(i//8)
 amount=sign*float(rng.integers(50,250))*1000/S[a]; t=[.25,.5,1,2][(i//8)%4]; typ2='translation' if typ=='investment' else 'economic_proxy' if typ=='subsidiary_cashflow' else 'transaction'
 exposures.append(dict(exposure_id=f'E{i+1:03}',currency=a,exposure_type=typ,classification=typ2,years=t,amount_foreign=amount,spot_inr=S[a],valuation_date=str(asof.date()),derivative_flag=typ=='FX_derivative',source='synthetic' ))
e=pd.DataFrame(exposures);e['inr_equivalent']=e.amount_foreign*e.spot_inr;e['gross_inr']=abs(e.inr_equivalent)
# FX derivative entries are signed linear forward notionals; value at base initially zero, spot delta proxy for risk.
e['current_value_inr']=np.where(e.derivative_flag,0,e.inr_equivalent)
for a in cc[1:]:
 rows=e[e.currency==a];test('net exposure',dict(currency=a,amounts=rows.amount_foreign.tolist(),spot=S[a]),'sum(amounts)*spot',rows.inr_equivalent.sum(),1e-5)
agg=e.groupby('currency',as_index=False).agg(net_inr=('inr_equivalent','sum'),gross_inr=('gross_inr','sum'),net_foreign=('amount_foreign','sum'),current_value_inr=('current_value_inr','sum'))
agg['gross_weight']=agg.gross_inr/agg.gross_inr.sum()
# same receivable/payable trade hedge example, terminal INR cashflows
strategies=['unhedged','forward_full','forward_half','option','money_market','collar','fx_swap','ccs','natural','rolling','diversified']
for sign in [1,-1]:
 s=S['USD'];t=.5;N=100000*sign;d,f=rd('INR',t),rd('USD',t);F=s*exp((d-f)*t);v=.10
 for shock in [-.15,-.05,0,.05,.15]:
  st=s*(1+shock); put=gk(s,F,t,d,f,v,'put');call=gk(s,F,t,d,f,v,'call'); prem=abs(N)*(put if sign>0 else call)*exp(d*t)
  optpay=abs(N)*max(sign*(F-st),0);low=.95*F;high=1.05*F
  collarpay=abs(N)*(max(low-st,0)-max(st-high,0))*sign
  collarcost=abs(N)*(gk(s,low,t,d,f,v,'put')-gk(s,high,t,d,f,v,'call'))*sign*exp(d*t)
  for strategy in strategies:
   fraction=1 if strategy in ['forward_full','money_market','fx_swap','ccs'] else .5 if strategy in ['forward_half','natural','rolling','diversified'] else 0
   hg=N*fraction*(F-st) if strategy not in ['natural','diversified'] else -N*fraction*(st-s)
   cost=0
   if strategy=='option':hg=optpay;cost=prem
   if strategy=='collar':hg=collarpay;cost=collarcost
   hedge.append(dict(strategy=strategy,exposure_foreign=N,years=t,terminal_spot=st,forward=F,unhedged_cashflow=N*st,hedge_cashflow=hg,cost_terminal_inr=cost,hedged_cashflow=N*st+hg-cost,residual_notional=N*(1-fraction),comparison_note='rolling static proxy; FX swap/CCS terminal principal only; natural/diversification offset proxy' if strategy in ['rolling','fx_swap','ccs','natural','diversified'] else 'term matched'))
   if strategy in ['forward_full','option','collar']:test('hedging cashflow',hedge[-1],'unhedged + hedge - cost',N*st+hg-cost,1e-5)
# risk: fixed signed INR exposure times aligned log-derived simple currency returns
weights=agg.set_index('currency').reindex(cc[1:]).net_inr.to_numpy(); R=levels[1:,1:]/levels[:-1,1:]-1; cov=np.cov(R,rowvar=False);risk=[]; sim=rng.multivariate_normal(R.mean(0),cov,100000)
for horizon in [1,5,10]:
 rr=levels[horizon:,1:]/levels[:-horizon,1:]-1
 for conf in [.95,.99]:
  loss=-(rr@weights); q=np.quantile(loss,conf); es=loss[loss>=q].mean();sd=sqrt(weights@cov@weights*horizon);mean=weights@R.mean(0)*horizon;z=norm.ppf(conf);mc=-(sim@weights)*sqrt(horizon)-mean+(weights@R.mean(0))*sqrt(horizon);mq=np.quantile(mc,conf)
  for method,var,ex in [('historical',q,es),('parametric',-mean+z*sd,-mean+sd*norm.pdf(z)/(1-conf)),('monte_carlo',mq,mc[mc>=mq].mean())]:
   risk.append(dict(method=method,horizon_days=horizon,confidence=conf,var_inr=var,es_inr=ex,portfolio_scope='linear signed currency exposure',sim_paths=100000 if method=='monte_carlo' else 0));assert ex>=var
   test('risk',dict(method=method,horizon=horizon,confidence=conf,seed=502026),'loss quantile / normal approximation / seeded MC',var,1e-4);test('expected shortfall',dict(method=method,horizon=horizon,confidence=conf),'mean tail loss / normal ES',ex,1e-4)
riskcon=pd.DataFrame(dict(currency=cc[1:],net_inr=weights,component_var_95=-weights*R.mean(0)+norm.ppf(.95)*weights*(cov@weights)/sqrt(weights@cov@weights)))
save('currency_risk_contributions',riskcon);save('currency_correlation',pd.DataFrame(np.corrcoef(R,rowvar=False),index=cc[1:],columns=cc[1:]).reset_index(names='currency'))
# scenarios common currency levels, all P&L in INR; spot exposure plus standalone derivative repricing separate
sc=[]; stress=[]; detail=[]
scdefs=[('base',0,0,0,0,0),('INR appreciation',-.1,0,0,0,0),('INR depreciation',.1,0,0,0,0),('USD up',0,.1,0,0,0),('USD down',0,-.1,0,0,0),('INR rate up',0,0,.01,0,0),('foreign rates up',0,0,0,.01,0),('inflation proxy',.04,0,.005,0,0),('vol spike',0,0,0,0,.05),('EM currency stress',.15,0,.01,0,.04),('correlation breakdown proxy',-.04,.12,0,0,.06),('basis widening',0,0,0,0,0),('liquidity shock',.06,.04,.01,.005,.03),('combined adverse',.15,.08,.015,.01,.05),('combined relief',-.08,-.04,-.005,-.005,-.02),('INR rate down',0,0,-.01,0,0)]
for j,(name,allshock,usd,ds,fs,vs) in enumerate(scdefs):
 sid=f'R{j:02}';bs=.005 if name=='basis widening' else 0;sc.append(dict(scenario_id=sid,name=name,all_foreign_spot_shock=allshock,usd_incremental_shock=usd,inr_rate_shift=ds,foreign_rate_shift=fs,vol_shift=vs,basis_shift=bs,source='hypothetical'))
 new={c:S[c]*(1+allshock)*(1+usd if c=='USD' else 1) for c in cc[1:]};new['INR']=1
 ex=e.copy();ex['pnl']=ex.amount_foreign*(ex.currency.map(new)-ex.spot_inr)
 # transaction linear positions full forward hedging at inception, scenario PV delta using original strike and shifted rates
 hpn=0; terminal_hedge_pnl=0
 for row in e.itertuples():
  if row.classification=='transaction' and not row.derivative_flag:
   t=row.years;s=row.spot_inr;terminal_hedge_pnl-=row.amount_foreign*(new[row.currency]-s);k=s*exp((rd('INR',t)-rd(row.currency,t))*t);hpn+=-row.amount_foreign*(new[row.currency]*exp(-(rd(row.currency,t)+fs)*t)-k*exp(-(rd('INR',t)+ds)*t))
 # derivatives standalone repricing; exposure portfolio's linear derivative proxies are not combined
 dp=0
 for row,old in zip(fw,fp):
  a,b=row['base_currency'],row['quote_currency'];t=row['years'];s=new[a]/new[b];d=row['domestic_rate']+(ds if b=='INR' else fs);f=row['foreign_rate']+(ds if a=='INR' else fs);pv=row['notional_base']*(s*exp(-f*t)-row['strike']*exp(-d*t));dp+=pv*new[b]-old['mtm_inr']
 for row,old in zip(opt,op):
  a,b=row['base_currency'],row['quote_currency'];t=row['years'];pnew=gk(new[a]/new[b],row['strike'],t,row['domestic_rate']+(ds if b=='INR' else fs),row['foreign_rate']+(ds if a=='INR' else fs),max(.0001,row['volatility']+vs),row['option_type']);dp+=pnew*row['notional_base']*new[b]-old['premium_inr']
 for row in swaps:
  a=row['base_currency'];t=row['years'];N=row['far_base'];K=-row['far_quote']/N
  dp+=N*(new[a]*exp(-(rd(a,t)+fs)*t)-K*exp(-(rd('INR',t)+ds)*t))-N*(S[a]*exp(-rd(a,t)*t)-K*exp(-rd('INR',t)*t))
 for row in ccs:
  a=row['base_currency'];t=row['years'];args=(a,'INR',new[a],row['base_notional'],row['quote_notional'],t,row['base_coupon'],row['quote_coupon']);dp+=ccvalue(*args,ds,fs,bs,row['base_floating'])-ccvalue(a,'INR',S[a],*args[3:],floating=row['base_floating'])
 for a,group in ex.groupby('currency'):detail.append(dict(scenario_id=sid,currency=a,pnl_inr=group.pnl.sum(),shocked_spot=new[a]))
 pnl=ex.pnl.sum(); imp=-ex.loc[ex.exposure_type=='import','pnl'].sum();expn=ex.loc[ex.exposure_type=='export','pnl'].sum();debt=-ex.loc[ex.exposure_type=='foreign_loan','pnl'].sum()
 stress.append(dict(scenario_id=sid,portfolio_spot_pnl_inr=pnl,forward_hedge_mtm_inr=hpn,forward_hedge_terminal_pnl_inr=terminal_hedge_pnl,hedged_pnl_inr=pnl+terminal_hedge_pnl,standalone_derivative_pnl_inr=dp,import_cost_change_inr=imp,export_revenue_change_inr=expn,debt_cost_change_inr=debt));test('stress aggregation',dict(scenario_id=sid),'sum(currency P&L)',pnl,1e-5)
# Additional independent numerical sensitivities and errors.
for row,gg in zip(opt[::11],gr[::11]):
 s,k,t,d,f,v=[row[x] for x in ['spot','strike','years','domestic_rate','foreign_rate','volatility']]; typ=row['option_type'];p0=gk(s,k,t,d,f,v,typ);hsp=s*1e-4;hb=1e-5
 fd={'gamma':(gk(s+hsp,k,t,d,f,v,typ)-2*p0+gk(s-hsp,k,t,d,f,v,typ))/hsp**2,
 'vega':(gk(s,k,t,d,f,v+hb,typ)-gk(s,k,t,d,f,v-hb,typ))/(2*hb),
 'theta_per_year':(gk(s,k,t-hb,d,f,v,typ)-gk(s,k,t+hb,d,f,v,typ))/(2*hb),
 'rho_domestic':(gk(s,k,t,d+hb,f,v,typ)-gk(s,k,t,d-hb,f,v,typ))/(2*hb),
 'rho_foreign':(gk(s,k,t,d,f+hb,v,typ)-gk(s,k,t,d,f-hb,v,typ))/(2*hb)}
 for key,value in fd.items():
  assert abs(gg[key]-value)<max(2e-5,abs(value)*1e-5),(key,gg[key],value)
  test(key,row,'analytic Greek; cross-check central finite difference',gg[key],max(1e-6,abs(value)*1e-5))
for row in fw:
 test('forward settlement',row,'N*(S-K)',row['notional_base']*(row['spot']-row['strike']),1e-5)
for premium in [-1,101]:
 try:iv(100,100,1,.02,.01,premium,'call');raise AssertionError()
 except ValueError:test('invalid IV',dict(s=100,k=100,t=1,d=.02,f=.01,premium=premium,typ='call'),'reject premium outside bounds','',0,'NO_IV')
test('gross exposure',dict(amounts=e.inr_equivalent.tolist()),'sum(abs(signed INR))',e.gross_inr.sum(),1e-5)
test('net exposure',dict(amounts=e.inr_equivalent.tolist()),'sum(signed INR)',e.inr_equivalent.sum(),1e-5)
for row in swaps:
 test('near swap conversion',row,'near_base*S + near_quote',0,1e-5)
# boundaries, rejection and triangular consistency
for a,b,c in [('EUR','USD','INR'),('GBP','USD','INR'),('USD','JPY','INR')]:
 test('triangle',dict(ab=S[a]/S[b],bc=S[b]/S[c],ac=S[a]/S[c]),'ab*bc-ac',0)
for t,v in [(0,.1),(1,0),(0,0)]:
 for typ in ['call','put']:test('option limits',dict(s=100,k=105,t=t,d=.06,f=.03,v=v,typ=typ),'discounted intrinsic',gk(100,105,t,.06,.03,v,typ))
for s,k,t,v in [(0,100,1,.1),(100,0,1,.1),(100,100,-1,.1),(100,100,1,-.1)]:
 try:gk(s,k,t,.06,.03,v,'call');raise AssertionError()
 except ValueError:test('invalid input',dict(s=s,k=k,t=t,v=v),'reject','',0,'INVALID_INPUT')
for name,rows in [('expected_cross_rates',cross),('expected_parity_results',parity),('fx_forward_contracts',fw),('expected_forward_prices',fp),('fx_option_contracts',opt),('expected_option_prices',op),('expected_option_greeks',gr),('fx_swap_contracts',swaps),('cross_currency_swap_contracts',ccs),('expected_swap_prices',sp),('corporate_currency_exposures',e),('currency_portfolio',agg),('expected_currency_exposures',agg),('hedging_strategies',[dict(strategy=x,scope='illustrative settlement comparison; see methodology') for x in strategies]),('expected_hedging_results',hedge),('expected_portfolio_risk',risk),('fx_stress_scenarios',sc),('expected_stress_results',stress),('stress_currency_detail',detail),('validation_cases',tests)]:save(name,rows)
# Forecast evaluation: held-out 2026, lagged expanding info; no future data.
forecast=[]
for a,b in pairs:
 x=levels[:,cc.index(a)]/levels[:,cc.index(b)]
 for horizon in [1,5,20]:
  for o in range(20,n-horizon):
   if dates[o]<pd.Timestamp('2026-01-01'):continue
   actual=x[o+horizon]; rw=x[o]; ma=x[o-19:o+1].mean()
   for method,pred in [('random_walk',rw),('MA20',ma)]:
    forecast.append(dict(pair=a+'/'+b,origin=str(dates[o].date()),target_date=str(dates[o+horizon].date()),horizon_days=horizon,model=method,origin_spot=x[o],forecast=pred,actual=actual,squared_error=(pred-actual)**2,absolute_error=abs(pred-actual),direction_correct=int(np.sign(pred-x[o])==np.sign(actual-x[o]))))
fdf=save('forecast_baseline_predictions',forecast)
fsum=fdf.groupby(['pair','horizon_days','model'],as_index=False).agg(mae=('absolute_error','mean'),mse=('squared_error','mean'),directional_accuracy=('direction_correct','mean'),n=('actual','count'));fsum['rmse']=np.sqrt(fsum.pop('mse'));save('forecast_baseline_metrics',fsum)
# INR appreciation index (geometric weighted foreign units per INR) and real equivalent.
neer=100*np.exp(-np.log(levels[:,1:]/levels[0,1:]).mean(axis=1)); yrs=(dates-dates[0]).days/365
save('effective_exchange_rates',pd.DataFrame(dict(date=dates.strftime('%Y-%m-%d'),neer=neer,reer=neer*np.exp((infl[0]-infl[1:].mean())*yrs),source='equal weights synthetic CPI; not BIS series')))
save('exposure_maturity_profile',e.groupby(['currency','years','classification'],as_index=False).agg(net_inr=('inr_equivalent','sum'),gross_inr=('gross_inr','sum')))
# independently recompute GK with numerical risk-neutral integration and DF parity
from scipy.integrate import quad
for row,price in zip(opt[::29],op[::29]):
 s,k,t,d,f,v=[row[x] for x in ['spot','strike','years','domestic_rate','foreign_rate','volatility']]; sign=1 if row['option_type']=='call' else -1
 threshold=(log(k/s)-(d-f-v*v/2)*t)/(v*sqrt(t));lo,hi=(max(-12,threshold),12) if sign==1 else (-12,min(12,threshold))
 integ=exp(-d*t)*quad(lambda z:max(sign*(s*exp((d-f-v*v/2)*t+v*sqrt(t)*z)-k),0)*norm.pdf(z),lo,hi,epsabs=1e-10)[0]
 assert abs(integ-price['premium_per_base'])<1e-7
assert len(tests)>=350 and len(e)==144 and len(h)==n*11
assert (h.high>=h[['open','close']].max(axis=1)).all() and (h.low<=h[['open','close']].min(axis=1)).all()
assert abs(riskcon.component_var_95.sum()-risk[1]['var_inr'])<1e-6
# full path triangular identities from stored rates
hh=h.pivot(index='date',columns='pair',values='close')
assert np.max(np.abs(hh['EUR/USD']*hh['USD/INR']-hh['EUR/INR']))<1e-10
assert np.max(np.abs(hh['USD/JPY']*hh['JPY/INR']-hh['USD/INR']))<1e-10
assert abs(stress[0]['portfolio_spot_pnl_inr'])<1e-8 and abs(stress[0]['standalone_derivative_pnl_inr'])<1e-6
metrics=dict(history_rows=len(h),business_days=n,exposures=len(e),options=len(opt),forwards=len(fw),swaps=len(swaps),ccs=len(ccs),tests=len(tests),scenarios=len(sc),gross_inr=float(e.gross_inr.sum()),net_inr=float(e.inr_equivalent.sum()),historical_var95=risk[0]['var_inr'],historical_es95=risk[0]['es_inr'],adverse_pnl=stress[13]['portfolio_spot_pnl_inr'],adverse_hedged=stress[13]['hedged_pnl_inr'],usd_spot=S['USD'])
(P/'metrics.json').write_text(json.dumps(metrics,indent=2));print(metrics)
