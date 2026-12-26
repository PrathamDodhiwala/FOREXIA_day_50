from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
import json,pandas as pd
p=Path(__file__).parent;m=json.loads((p/'metrics.json').read_text());risk=pd.read_csv(p/'expected_portfolio_risk.csv');st=pd.read_csv(p/'expected_stress_results.csv');sc=pd.read_csv(p/'fx_stress_scenarios.csv');worst=st.loc[st.portfolio_spot_pnl_inr.idxmin()];worstname=sc.set_index('scenario_id').loc[worst.scenario_id,'name']
hed=pd.read_csv(p/'expected_hedging_results.csv');hed=hed[hed.exposure_foreign>0];eff=1-hed.groupby('strategy').hedged_cashflow.var()/hed[hed.strategy=='unhedged'].unhedged_cashflow.var()
(p/'business_insights.md').write_text(f'''# Calculated research findings
- {m["history_rows"]:,} synthetic pair-day observations, {m["business_days"]} dates, 11 pairs, 9 currencies. USD/INR illustrative closing mid {m["usd_spot"]:.4f}.
- Gross signed-notional absolute INR exposure ₹{m["gross_inr"]:,.0f}; net ₹{m["net_inr"]:,.0f}. Netting hides gross contractual payment and receipt exposures.
- 1d 95% historical VaR ₹{m["historical_var95"]:,.2f}; ES ₹{m["historical_es95"]:,.2f}. Linear spot-exposure scope only, not total derivative fair-value portfolio risk.
- Worst spot-conversion scenario in this selected grid: {worstname}, P&L ₹{worst.portfolio_spot_pnl_inr:,.2f}. Combined adverse label produces portfolio gain ₹{m["adverse_pnl"]:,.2f} due to directional netting, not guaranteed resilience.
- Matched forward terminal scenario variance reduction {eff["forward_full"]:.2%} in idealized example; option {eff["option"]:.2%}, collar {eff["collar"]:.2%}. This is unweighted scenario dispersion, not real hedge performance. Premiums and basis/credit risks matter.
- {m["options"]} GK contracts; analytical pricing independently spot-checked via quadrature, with analytical delta compared to central differences. {m["tests"]} reference cases; application results pending.
''')
(p/'linkedin_draft.md').write_text(f'''A company can be profitable in its own currency and still face a cash-flow shock when exchange rates move. The real challenge is not simply forecasting currencies—it is understanding and managing exposure.

Day 50/60 — FOREXIA | Foreign Exchange Intelligence & Currency Risk Management

For this milestone in our Finance × Data Science project marathon, I developed the financial research and quantitative reference foundation for an institutional FX research workspace.

The finance work covers:
• 11 FX pairs and {m["history_rows"]:,} synthetic daily observations
• Interest rate parity, forward pricing, Garman–Kohlhagen currency options and FX swaps
• 144 corporate treasury exposures, currency hedging and cross-currency swaps
• VaR, Expected Shortfall and 16 hypothetical stress scenarios
• {m["tests"]:,} numerical reference tests for independent application validation

In the synthetic treasury book, gross notional-equivalent exposure totals ₹{m["gross_inr"]/100000:.2f} lakh, while net exposure is ₹{m["net_inr"]/100000:.2f} lakh—a reminder that netting can obscure gross obligations. The 1-day 95% historical VaR is ₹{m["historical_var95"]:,.0f}, with Expected Shortfall of ₹{m["historical_es95"]:,.0f}.

The Data Science collaboration turns these pricing conventions, cashflow models and validation contracts into an interactive quantitative research application. Forecasting models must earn their place against simple out-of-sample benchmarks.

All results are synthetic research, not live markets or investment returns. Application-side testing remains independent.

#60DaysOfProjects #Day50 #QuantitativeFinance #ForeignExchange #Treasury #RiskManagement #DataScience #FinancialEngineering #BuildInPublic
''')
d=Document(); sec=d.sections[0];sec.top_margin=sec.bottom_margin=Inches(1);sec.left_margin=sec.right_margin=Inches(1)
for stl in ['Normal','Title','Heading 1','Heading 2']:
 d.styles[stl].font.name='Times New Roman';d.styles[stl].font.size=Pt(11 if stl=='Normal' else 18 if stl=='Title' else 14);d.styles[stl].font.color.rgb=RGBColor.from_string('182A3B')
 d.styles[stl].paragraph_format.space_after=Pt(5)
d.add_heading('FOREXIA — Business requirements',1);d.add_paragraph('Day 50 of 60. Synthetic institutional FX research. Valuation: 18 December 2026.')
d.add_heading('Purpose and acceptance gate',1);d.add_paragraph('Deliver transparent pricing, risk, forecasting and corporate treasury analytics. Finance owns assumptions and references; Data Science independently owns application implementations and test execution. No actual market feed, accounting sign-off or order execution.')
d.add_heading('Reference scope',1);d.add_paragraph(f'{m["history_rows"]:,} price observations; {m["exposures"]} exposures; {m["options"]} options; {m["forwards"]} forwards; {m["swaps"]} FX swaps and {m["ccs"]} CCSs; {m["scenarios"]} scenarios; {m["tests"]:,} reference tests. Source references and definitions included in methodology.md and references.md.')
for line in (p/'technical_handoff.md').read_text().splitlines():
 if line.startswith('## '):d.add_heading(line[3:],1)
 elif line.startswith('# '):continue
 elif line.strip():d.add_paragraph(line)
d.add_heading('Acceptance tests and controls',1)
for t in ['Use common currency levels to reconcile triangular quotes and valid OHLC; rates are decimal continuous, prices quote per base.','Reproduce all deterministic test outputs within recorded tolerances; for valid IV verify residual and solver status. For simulation compare seeded reference or statistical acceptance; no fabricated PASS.','Use exact year fractions and mandatory explicit units; reject invalid input with actionable errors. Show synthetic labels on every output and export.','Compare identical held-out forecasting origins; prevent future predictors and future target leakage. Display pending state for unimplemented methods.','Reconcile currency exposure by type, currency and maturity; distinguish gross notional equivalent from current market value and derivative risk.','Display scenario results with sign, currency, baseline and model limitations; synthetic accounting examples must balance debits and credits.']:
 d.add_paragraph(t,style='List Bullet')
d.save(p/'business_requirements.docx')
