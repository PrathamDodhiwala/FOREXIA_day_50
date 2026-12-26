# Data Science implementation handoff
## Data ingestion
Read CSV UTF-8 with pandas; parse ISO dates, preserve contract/exposure/test IDs strings, booleans for derivative_flag/base_floating, nullable warmup cells. Pair A/B = quote per base, use common currency_master.inr_per_unit. Join contract_id to expected price/greek files one-to-one, currency to currency_master, scenario_id to stress detail many-to-one, pair/date to vols one-to-one. Do not add standalone derivatives to currency exposure proxies without position mapping. Store inputs separately from expected outputs; recompute outputs, never use expected result as application value.
## Modules and interface
1. Market workspace: search pair, period, returns/vol chart, bid/ask and correlation, inversion/cross calculator with triangular residual. Show historical source label.
2. Parity and macro: editable rates, inflation, T, CPI baskets; calculators for PPP/CIP/UIP/Fisher/NEER/REER and forward points.
3. Pricing studio: forward/NDF MTM and settlement, GK call/put strike-term-vol heatmap, Greeks, IV solver diagnostic, quote currency and reporting conversion. Validate domains as in numerical_solver_contract.md.
4. Swap lab: near/far cashflow table and CCS two leg discounted schedules, projected floating resets, scenario basis and rate shocks; initial leg settled. Separate simplified pricing from collateralized valuation.
5. Forecast lab: split/tune chronology defined in methodology, random walk and MA reference, implement ARIMA/ETS/GARCH/GBM/ML; show comparable held-out metrics and interval coverage, no leakage. Distinguish level forecasts and volatility.
6. Treasury: filters currency, type, bucket and exposure classification; gross/net, conversion, maturity heatmap; hedge settlement curve comparing forward, option, collar, money-market and proxy strategies; show premium, residual, hedge variance reduction.
7. Risk stress: choose confidence/horizon/method, display VaR and ES sign, component VaR, covariance, currency P&L; editable scenario levels and rates, standalone book full repricing independent from spot exposure.
8. Accounting examples: journal entry debit/credit balanced, functional currency explanation and hedge designation disclaimer.
9. Validation center: read validation_cases, dispatch category to independently implemented calculator, canonical units, compare absolute tolerance, errors as expected; MC statistical tolerance or identical seed+stream; persist actuals and status only after execution.
## Suggested stack
FastAPI Pydantic models, NumPy/SciPy, Pandas, statsmodels/arch, scikit-learn, Plotly or Canvas. Endpoint JSON includes inputs, output, units, valuation date, model, source label, warnings and solver status. Cache data, not mutable results. Test reproducibility and invalid inputs; download CSV and research report. No order execution, no live claims. Keep UI distinct: deep ink/navy, muted gold and ice blue with compact research-workspace typography.
