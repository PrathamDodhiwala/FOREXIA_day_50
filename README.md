# DAY 50 — FOREXIA | Financial deliverables

[![Watch the demo](media/poster.jpg)](media/demo.mp4)

▶ **[Watch the demo video](media/demo.mp4)**

Read methodology.md, assumptions.md and technical_handoff.md first. The CSVs provide the full source/expected outputs; financial_model.xlsx is the 36-sheet financial research workbook. financial_validation.xlsx contains independent application test inputs and expected results (actuals pending). Use data_dictionary.xlsx for field inventory.
 
Reproduce the main finance engine in a clean folder with Python 3 and `pip install -r requirements.txt`; run `python reference.py` then `python build_tables.py` for supplementary diagnostic tables and workbook intermediates, and `python verify_reference.py`. The historical INR curves from Days 48–49 are included. Optional BRD/caption regeneration needs python-docx: `python build_docs.py`. The optional workbook renderer build_workbooks.mjs needs Node and the @oai/artifact-tool runtime; the finished XLSX files are already included and do not need that runtime to open.
 
The workbook provides live formulas in the representative quotation, parity, forward, GK, Greek conversion, exposure, hedge and reconciliation sheets; remaining tables and advanced numerical results are static Python reference snapshots, not a live dependency graph. Historical tabs display recent subsets; use the full CSVs. Editing assumptions does not refresh Python snapshots. Forecast reference results include random walk and moving average only; advanced forecasting engines require independent collaborator implementation.
 
All prices and business positions are synthetic and educational.
