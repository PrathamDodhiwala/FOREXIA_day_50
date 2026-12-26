# Model assumptions
- Reporting INR; pair A/B denotes B per A. Positive foreign exposure is receipt/asset, negative obligation; derivative books long base unless stated.
- Valuation 2026-12-18, synthetic weekdays 2021-12-17 to valuation; 252 annualisation, contract exact year fractions, displayed maturities rounded ACT/365 days (not holiday adjusted).
- Continuous rate decimals, annual volatility decimals, positive spot/strike, negative rates permitted. Base INR curve is linearly interpolated SWAPEX zero rates (0.5–2Y contract maturities); TENOR curve included for provenance comparison, not silently merged.
- Foreign rate levels and CPI growth hypothetical, common latent INR levels; no actual market bid/ask or volume. Bid/ask constant ±2bp of mid.
- Market prices are model estimates, no transaction costs except terminal option premiums; no settlement holiday, basis calibration, collateral, default, taxes.
- Risk is exposure spot-conversion proxy, excluding standalone pricing book; stress derivatives reported separately. Signed linear FX derivative exposure rows proxy notionals, not full derivative valuations.
- FX swaps near settled, CCS initial principal settled, no curve refit or observed cross-currency basis. Fixed-floating future resets projected from flat foreign rate; no known fixing.
- Hedge comparisons are scenario illustrations; natural, rolling, diversification, FX-swap and CCS comparisons deliberately simplified. No forecast accuracy or accounting designation assumed.
