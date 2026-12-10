# GridSentra 2.0 development preview

Electrical Asset Performance Management (APM) and Condition Monitoring Platform.

This is an incremental source upgrade, not a complete implementation of the approved specification or a production release. Original archive unchanged. Existing verification files describe the previous release only, not this build.

## Start
Use SETUP_GRIDSENTRA.bat and START_GRIDSENTRA.bat. Existing dependency pins and Python 3.15 target were inherited and are not verified. New dependencies: python-docx, scikit-learn, statsmodels. For existing installations, back up the database and files first, stop the old collector, and point GRIDSENTRA_DATA_DIR to a COPY of the existing data directory. Existing TECM_ environment variables are accepted as compatibility aliases. No SQLite-to-PostgreSQL conversion is performed. Site mode requires the existing JSONL gateway and per-organisation PostgreSQL databases provisioned by an administrator. Superadmin is a new role in the existing users JSON file; use manage.py password-hash. Laptop mode is local only. Dynamic organisation registration uses a local JSON registry; concurrent administration and backup/restore of that registry are not validated. Demo templates remain automatically seeded for the three original organisations.

## Implemented
- Source/file branding, new SVG logo, nine grouped navigation workspaces, original theme retained in source.
- Organisation and site registration (code/name); separate database per organisation. Ten additional registerable categories, each with a starter measurement and placeholder image. Original demo inventory unchanged.
- Health screening using approved per-point limits, coverage gate, critical override; equal point weights, not the approved comprehensive category-specific weighted model.
- DGA gas sums, ratios and Duval coordinates (no fault-zone classification), thermal ageing screening (110 C reference, not a complete loading model).
- Moving average, linear regression, exponential smoothing, ARIMA, Isolation Forest, synthetic demo series and actual regularly spaced measurement analysis; holdout MAE. No XGBoost or survival/RUL training pipeline.
- Configurable generation-to-feeder chain within a selected site; mapped buttons open equipment pages. Original editable SLD retained. Not a multi-site connected digital twin or new electrical-symbol editor.
- Alert-derived draft suggestions and engineer approval to create work orders. Existing work order and calibration tools retained. No full CMMS inventory, scheduling, cost or reliability workflow.
- Word condition report added alongside original PDF, Excel and CSV. No scheduled report generation or full report catalogue.
- External OpenAI API assistant with explicit consent, scoped summary and offline helper retained. Set GRIDSENTRA_AI_API_KEY and GRIDSENTRA_AI_MODEL. API not exercised; never send operational data without organisational approval.

## Validation
Python 3.13 Linux: compileall passed; five new focused tests passed. Initial broader run reached 39 test outcomes (29 pass, 10 fail on new category image assumptions); subsequent rerun timed out after 18 passing progress markers, so no final regression result. Existing presentation test now explicitly targets the eight original animation categories; new categories have placeholders and no dedicated animations. Full test collection blocked by missing Streamlit. Browser, Windows, PostgreSQL, API and industrial field tests not performed. Embedded legacy video and screenshots may still show old branding. No safety or standards certification. Do not deploy in operational environments before independent engineering and security validation.
