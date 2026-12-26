from engine import *
def execute(cat,x):
    if cat=='cross':return x['a']/x['b']
    if cat=='inverse':return 1/x['s']
    if cat=='CIP':return x['s']*math.exp((x['d']-x['f'])*x['t'])
    if cat=='forward MTM':return forward(*fw_args(x))['mtm']
    if cat=='forward settlement':return forward(*fw_args(x))['settlement']
    if cat=='GK price':return price(*opt_args(x))
    if cat=='IV':
        s,k,t,d,f,v,typ=opt_args(x);return solve_iv(s,k,t,d,f,x['premium'],typ)['vol']
    if cat=='option parity':return x['c']-x['p']
    if cat in ('delta','gamma','vega','theta_per_year','rho_domestic','rho_foreign'):return greeks(*opt_args(x))[cat]
    if cat in ('FX swap','CCS'):return swap_value(x)['mtm']
    if cat=='net exposure':return sum(x['amounts'])*x.get('spot',1)
    if cat=='gross exposure':return sum(abs(a) for a in x['amounts'])
    if cat=='hedging cashflow':return hedge(x['strategy'],x['exposure_foreign'],x['years'],x['terminal_spot'])['hedged']
    if cat in ('risk','expected shortfall'):return risk(x['method'],x['horizon'],x['confidence'])['var' if cat=='risk' else 'es']
    if cat=='stress aggregation':return scenario(x['scenario_id'])['portfolio_spot_pnl_inr']
    if cat=='near swap conversion':return x['near_base']*S[x['base_currency']]/S[x['quote_currency']]+x['near_quote']
    if cat=='triangle':return x['ab']*x['bc']-x['ac']
    if cat=='option limits':return price(x['s'],x['k'],x['t'],x['d'],x['f'],x['v'],x['typ'])
    if cat=='invalid input':return price(x['s'],x['k'],x['t'],.06,.03,x['v'],'call')
    if cat=='invalid IV':return solve_iv(x['s'],x['k'],x['t'],x['d'],x['f'],x['premium'],x['typ'])['vol']
    raise ValueError('UNIMPLEMENTED_CATEGORY')
def run():
    rows=[]
    for r in read('validation_cases').to_dict('records'):
        x=json.loads(r['input_values']);cat=r['category'];expected=r['expected_result'];tol=r['absolute_tolerance'];actual=None;status='FAIL';method='absolute tolerance'
        try:
            actual=execute(cat,x)
            if cat in ('risk','expected shortfall') and x['method']=='monte_carlo':
                # Independent normal stream: compare with theoretical sampling tolerance, not exact draw.
                sd=math.sqrt(W@COV@W*x['horizon']);z=norm.ppf(x['confidence']);n=100000
                se=sd*math.sqrt(x['confidence']*(1-x['confidence'])/n)/norm.pdf(z) if cat=='risk' else sd/math.sqrt(n*(1-x['confidence']))
                tol=5*se;method='independent MC, conservative 5-SE tolerance'
            if pd.isna(r['expected_error_condition']) and abs(float(actual)-float(expected))<=tol:status='PASS'
        except Exception as e:
            actual=str(e);status='PASS' if actual==r['expected_error_condition'] else 'FAIL'
        rows.append(dict(test_id=r['test_id'],category=cat,expected=expected,actual=actual,tolerance=tol,method=method,status=status))
    return pd.DataFrame(rows)
if __name__=='__main__':
    v=run();v.to_csv('validation_results.csv',index=False);print(v.status.value_counts());print(v[v.status=='FAIL'].to_string(index=False))
