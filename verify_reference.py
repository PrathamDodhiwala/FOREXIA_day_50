from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import norm
from scipy.integrate import quad
from scipy.optimize import brentq
p=Path(__file__).parent
def read(s):return pd.read_csv(p/(s+'.csv'))
def check(label, b):
 assert bool(b),label
 print('OK:',label)
for f in sorted(p.glob('*.csv')):
 d=pd.read_csv(f);assert len(d)>0 and d.columns.is_unique
print('Parsed',len(list(p.glob('*.csv'))),'CSVs')
h=read('historical_fx_rates');check('unique history keys',not h.duplicated(['pair','date']).any());check('OHLC and quote bounds',((h.low<=h[['open','close']].min(axis=1))&(h.high>=h[['open','close']].max(axis=1))&(h.bid<h.close)&(h.close<h.ask)).all())
for source,target in [('fx_forward_contracts','expected_forward_prices'),('fx_option_contracts','expected_option_prices'),('fx_option_contracts','expected_option_greeks')]:
 a,b=read(source),read(target);check('unique contract keys '+target,a.contract_id.is_unique and b.contract_id.is_unique and set(a.contract_id)==set(b.contract_id))
o=read('fx_option_contracts').merge(read('expected_option_prices'),on='contract_id')
def price(x,sigma):
 s,k,t,r,q=x.spot,x.strike,x.years,x.domestic_rate,x.foreign_rate
 d1=(np.log(s/k)+(r-q+sigma*sigma/2)*t)/(sigma*np.sqrt(t));d2=d1-sigma*np.sqrt(t)
 z=1 if x.option_type=='call' else -1
 return z*(s*np.exp(-q*t)*norm.cdf(z*d1)-k*np.exp(-r*t)*norm.cdf(z*d2))
errs=[]
for x in o.itertuples():
 z=1 if x.option_type=='call' else -1
 def integrand(w):return max(z*(x.spot*np.exp((x.domestic_rate-x.foreign_rate-x.volatility**2/2)*x.years+x.volatility*np.sqrt(x.years)*w)-x.strike),0)*norm.pdf(w)
 boundary=(np.log(x.strike/x.spot)-(x.domestic_rate-x.foreign_rate-x.volatility**2/2)*x.years)/(x.volatility*np.sqrt(x.years))
 val=quad(integrand,-12,12,points=[boundary] if -12<boundary<12 else None,epsabs=1e-9)[0]*np.exp(-x.domestic_rate*x.years)
 errs.append(abs(val-x.premium_per_base))
check('all option prices independent normal quadrature max abs error '+str(max(errs)),max(errs)<1e-7)
check('IV repricing',max(abs(price(x,x.implied_vol)-x.premium_per_base) for x in o.itertuples())<1e-7)
e=read('corporate_currency_exposures');p0=read('expected_currency_exposures');check('gross/net reconciliation',np.allclose([e.inr_equivalent.sum(),e.gross_inr.sum()],[p0.net_inr.sum(),p0.gross_inr.sum()]))
s=read('expected_stress_results').set_index('scenario_id');d=read('stress_currency_detail').groupby('scenario_id').pnl_inr.sum();check('scenario currency reconciliation',np.allclose(d,s.portfolio_spot_pnl_inr,atol=1e-6))
hed=read('expected_hedging_results');check('hedge cashflow reconciliation',np.allclose(hed.unhedged_cashflow+hed.hedge_cashflow-hed.cost_terminal_inr,hed.hedged_cashflow));check('matched forward locks cashflow',hed[hed.strategy=='forward_full'].groupby('exposure_foreign').hedged_cashflow.agg(lambda x:x.max()-x.min()).max()<1e-6)
v=read('validation_cases');check('unique and pending '+str(len(v))+' cases',v.test_id.is_unique and v.application_actual_result.isna().all() and v.application_pass_fail.eq('PENDING').all())
