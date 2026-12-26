# Reference verification
Reference calculations executed in Python. No application-side validation has been performed; all 1,225 application statuses are PENDING, actuals blank. Independent tests below are targeted reconciliation checks, not a claim that all 1,225 cases have been independently executed by another implementation.
 
## Executed checks
- Parsed 35 CSVs
- OK: unique history keys
- OK: OHLC and quote bounds
- OK: unique contract keys expected_forward_prices
- OK: unique contract keys expected_option_prices
- OK: unique contract keys expected_option_greeks
- OK: all option prices independent normal quadrature max abs error 4.4015990852130926e-10
- OK: IV repricing
- OK: gross/net reconciliation
- OK: scenario currency reconciliation
- OK: hedge cashflow reconciliation
- OK: matched forward locks cashflow
- OK: unique and pending 1225 cases
- All three spreadsheets opened; 36 model sheets, 1 validation sheet, 1 dictionary sheet. No cached Excel error cells detected. Representative workbook forward and GK formulas compared with Python reference; GK sample premium 4.32592764626.
- Reference analytical Greeks were spot-checked with finite differences, including advanced Greek examples. Independent normal quadrature checked all 264 vanilla premiums.
- Monte Carlo risk simulation (100,000 draws) and held-out random walk/MA20 forecast baselines executed. Advanced forecasting models remain pending; statistical tests must evaluate sampling uncertainty rather than treating a single simulation as exact truth.
- Full contract/source data, including daily history and forecast origins, are in CSV. Formula sheets have static Python snapshots alongside their live representative calculations; not every calculation recalculates from edited inputs.
- Source assumptions and limitations are in assumptions.md and methodology.md. No live FX or derivative quotes, investment performance, actual trading or IFRS compliance certification.
