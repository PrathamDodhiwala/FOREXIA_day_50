import pandas as pd,numpy as np,json
from pathlib import Path
p=Path(__file__).parent
def read(n):return pd.read_csv(p/(n+'.csv'))
def data(n,subset=None):
 d=read(n);return d if subset is None else d.tail(subset)
def rows(d):return [d.columns.tolist()]+d.astype(object).where(pd.notnull(d),None).values.tolist()
def table(headers,*r):return [list(headers),*[list(x) for x in r]]
m=json.loads((p/'metrics.json').read_text())
a=read('expected_parity_results');f=read('fx_forward_contracts').merge(read('expected_forward_prices'),on='contract_id');o=read('fx_option_contracts').merge(read('expected_option_prices'),on='contract_id');g=read('expected_option_greeks');s=read('expected_swap_prices');e=read('corporate_currency_exposures');h=read('expected_hedging_results');r=read('expected_portfolio_risk');st=read('expected_stress_results');c=read('currency_master');hist=read('historical_fx_rates');cv=read('fx_volatility_data');v=read('validation_cases')
# Derived diagnostics
hist['drawdown']=hist.groupby('pair').close.transform(lambda x:x/x.cummax()-1)
hist['fx_adjusted_local_return_example']=(1+.0002)*(1+hist.simple_return)-1
hist[['date','pair','drawdown','fx_adjusted_local_return_example']].to_csv(p/'fx_drawdown_returns.csv',index=False)
hg=h.copy();hg['pnl_vs_initial_spot']=hg.hedged_cashflow-hg.exposure_foreign*m['usd_spot']
he=hg.groupby(['exposure_foreign','strategy'],as_index=False).agg(cashflow_variance=('hedged_cashflow','var'),mean_cost_inr=('cost_terminal_inr','mean'))
he['unhedged_variance']=he.exposure_foreign.map(he[he.strategy=='unhedged'].set_index('exposure_foreign').cashflow_variance);he['scenario_variance_reduction']=1-he.cashflow_variance/he.unhedged_variance;he.to_csv(p/'hedge_effectiveness.csv',index=False)
gk=o.iloc[0]; fw=f.iloc[0]
model={
'Executive Summary':table(['metric','value','unit'],('Synthetic price rows',m['history_rows'],'observations'),('Gross equivalent',m['gross_inr'],'INR'),('Net equivalent',m['net_inr'],'INR'),('1-day 95% historical VaR',m['historical_var95'],'INR'),('1-day 95% historical ES',m['historical_es95'],'INR'),('Option contracts',m['options'],'contracts'),('Reference cases',m['tests'],'pending app')),
'Financial Assumptions':table(['parameter','value','unit/source'],('Valuation date','2026-12-18','synthetic'),('Reporting','INR','currency'),('Seed',502026,'NumPy'),('Trading days',252,'annual'),('Pricing time','contract T','years'),('INR curve','SWAPEX','source_swapex_curve.csv'),('Full history','historical_fx_rates.csv','workbook shows last 60 days/pair'),('Source','synthetic','no market data')),
'Currency Master':rows(c),
'Historical Exchange Rates':rows(hist.groupby('pair').tail(60).drop(columns=['drawdown','fx_adjusted_local_return_example'])),
'Cross Exchange Rates':rows(data('expected_cross_rates')),
'Currency Returns':rows(hist.groupby('pair').tail(60)[['date','pair','close','simple_return','log_return','drawdown','fx_adjusted_local_return_example']]),
'FX Volatility':rows(cv.groupby('pair').tail(60)),
'Interest Rate Differentials':rows(a[['pair','years','domestic_rate','foreign_rate']].assign(differential=a.domestic_rate-a.foreign_rate)),
'Purchasing Power Parity':table(['spot','domestic inflation','foreign inflation','years','relative PPP','basket domestic','basket foreign','absolute PPP'],(84,.045,.025,1,None,840,10,None)),
'Covered Interest Rate Parity':rows(a[['pair','years','spot','domestic_rate','foreign_rate','domestic_df','foreign_df','forward']]),
'Uncovered Interest Rate Parity':rows(a[['pair','years','spot','domestic_rate','foreign_rate','uip_expected_spot']]),
'International Fisher Effect':table(['nominal cont rate','inflation cont rate','real effective rate','foreign nominal','foreign inflation','foreign real'],(.06,.04,None,.04,.02,None)),
'FX Forward Pricing':rows(f[['contract_id','spot','years','domestic_rate','foreign_rate','forward','forward_points']]),
'Forward Contract Valuation':rows(f[['contract_id','spot','strike','years','domestic_rate','foreign_rate','notional_base','mtm_quote']]),
'Non-Deliverable Forwards':rows(f[f.settlement=='NDF_quote'][['contract_id','notional_base','strike','spot','settlement_at_spot_quote']]),
'Garman-Kohlhagen Model':table(['contract ID','spot','strike','years','rd','rf','vol','type','d1','d2','premium','reference'],(gk.contract_id,gk.spot,gk.strike,gk.years,gk.domestic_rate,gk.foreign_rate,gk.volatility,gk.option_type,None,None,None,gk.premium_per_base)),
'Currency Option Greeks':rows(o[['contract_id','spot','strike','years','domestic_rate','foreign_rate','volatility','option_type']].merge(g,on='contract_id')),
'Implied Volatility':rows(o[['contract_id','spot','strike','years','domestic_rate','foreign_rate','option_type','premium_per_base','implied_vol']]),
'FX Swap Valuation':rows(data('fx_swap_contracts').merge(s,on='contract_id')),
'Cross-Currency Swap Valuation':rows(data('cross_currency_swap_contracts').merge(s,on='contract_id')),
'Corporate Currency Exposure':rows(e),
'Transaction Exposure':rows(e[e.classification=='transaction']),
'Translation Exposure':rows(e[e.classification=='translation']),
'Currency Cashflow Analysis':rows(data('exposure_maturity_profile')),
'Forward Hedging':rows(h[h.strategy.isin(['forward_full','forward_half','unhedged'])]),
'Option Hedging':rows(h[h.strategy=='option']),
'Money Market Hedging':rows(h[h.strategy=='money_market']),
'Currency Collar Strategies':rows(h[h.strategy=='collar']),
'Hedging Effectiveness':rows(he),
'Currency Correlation':rows(data('currency_correlation')),
'Portfolio VaR':rows(r),
'Expected Shortfall':rows(r[['method','horizon_days','confidence','var_inr','es_inr']]),
'Monte Carlo Simulation':rows(r[r.method=='monte_carlo']),
'Macroeconomic Stress Testing':rows(data('fx_stress_scenarios').merge(st,on='scenario_id')),
'International Accounting':table(['journal','account','debit INR','credit INR'],('recognition','Accounts receivable',84000,0),('recognition','Revenue',0,84000),('closing','Accounts receivable',2000,0),('closing','FX gain',0,2000),('settlement','Cash',85000,0),('settlement','FX loss',1000,0),('settlement','Accounts receivable',0,86000),('illustrative qualified hedge','Derivative asset',5500,0),('illustrative qualified hedge','OCI',0,5000),('illustrative qualified hedge','P&L',0,500)),
'Validation and Reconciliation':table(['check','expected','actual reference','application status'],('Case count',m['tests'],m['tests'],'PENDING'),('Accounting balanced',0,None,'PENDING'),('CIP residual',0,None,'PENDING'),('Base stress P&L',0,st.iloc[0].portfolio_spot_pnl_inr,'PENDING')),
}
# Excel max name 31 chars; all requested labels fit except none
assert len(model)==36
dictionary=[]
for file in sorted(p.glob('*.csv')):
 d=pd.read_csv(file)
 for col in d:
  unit='text / identifier'
  if pd.api.types.is_numeric_dtype(d[col]):unit='numeric'
  if 'inr' in col:unit='INR (spot: INR per currency unit; weights: fraction)'
  if 'rate' in col or 'vol' in col or 'return' in col or 'confidence' in col or 'weight' in col:unit='decimal unless spot/exchange rate (quote/base)'
  if 'years' in col:unit='years'
  if 'date' in col:unit='ISO YYYY-MM-DD'
  if col=='premium_per_base' or col in ['spot','strike','forward','bid','ask','close','open','high','low','cross_rate','forward_points']:unit='quote currency per base unit'
  dictionary.append([file.name,col,str(d[col].dtype),unit,int(d[col].isna().sum()),len(d),str(d[col].dropna().iloc[0])[:150] if d[col].notna().any() else ''])
D={'Data Dictionary':[['file','field','pandas type','unit / convention','blank count','row count','example']]+dictionary}
out=p/'workbook_tables';out.mkdir(exist_ok=True)
for name,obj in [('model',model),('dictionary',D),('validation',{'Reference Cases':rows(v)})]:
 (out/f'{name}.json').write_text(json.dumps(obj,allow_nan=False,default=lambda x:x.item()))
print('tables',len(model),len(dictionary))
