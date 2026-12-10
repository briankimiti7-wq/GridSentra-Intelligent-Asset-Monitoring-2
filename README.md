# GridSentra | Site Operations

A separate operations edition using Python, Streamlit, SQLAlchemy and SQLite by default. The earlier Visual Dashboard is preserved. The royal-blue and white interface uses a light-grey workspace, white cards and dark text throughout. The overview is an interactive component. See `THEME_UPDATE.md` for the colour update and upgrade instructions.

## Start on your Windows laptop

Extract the ZIP, run `SETUP_GRIDSENTRA.bat` once, then `START_GRIDSENTRA.bat`. Existing Python 3.15 is the Windows target. Open **http://localhost:8520**. There is no laptop sign-in and no database-server installation. Installation requires internet; installed application assets and the offline helper run locally. The setup script stops and displays any installation failure instead of silently continuing.

In VS Code open this folder and run `.venv\Scripts\python.exe launch.py` after setup. On Linux/macOS use `python -m venv .venv`, the environment's Python to install `requirements.txt`, then `python launch.py`. Keep the launcher terminal open. Port 8520 avoids the earlier edition's port 8517.

## Equipment picture, animations and services update

Overview now selects every equipment category and individual asset, with a matching representative image and readings. Click the image to open that asset. The new **Animations** tab explains all eight equipment categories in automatic loops. **Services** presents the five agreed GRIDSENTRA services and a downloadable enquiry draft. See `UPGRADE_NOTES.md` for upgrade steps and further professional recommendations.

## Site-workflow additions

All five requested operational additions are implemented: actual asset-document uploads and QR labels, reviewed clickable single-lines, approved point limits and calibration reminders, in-app deadline escalation, and scheduled SQLite snapshots with isolated restore verification. Services now has five distinct animated walkthroughs explaining the operator benefit. Read `SITE_UPGRADE.md` for feature locations, safe upgrade steps and the site inputs to provide.

## What works

- Organisation and substation selectors; scoped equipment/tag/alert search.
- Five live summary cards, priority queue, selected asset, recent thermal history and maintenance actions.
- KenGen, KETRACO and KPLC reference templates, five sites each. Each has four transformers and ten assets in each of seven other categories: 74 per substation, 370 per organisation, 1,110 in total. This is a configurable starting inventory, not a survey of installed equipment.
- Equipment selection, 20 directly measured transformer quantities in a compact grid, separately labelled calculated indicators and equipment states. Missing values remain missing.
- Interactive instrument signal-path drawing: DGA oil intake/return, moisture transmitter, fan tachometer, analogue temperature transmitter, bushing CT/IED path and cabinet environmental instruments.
- Editable asset passports, additional equipment from Settings and an exportable tag register.
- Persistent alerts: assignment, acknowledgement, inspection and guarded resolution. At least 60 seconds of fresh recovery samples, acknowledgement and inspection are required. Recurrence creates a new alert.
- Persistent work orders, findings, due dates and shift-handover CSV.
- Trend selection and CSV; equipment CSV, Excel and PDF exports.
- Silent looping 20-second GRIDSENTRA showcase and an offline prepared-answer helper.
- Independent collector/evaluator, input validation, duplicate suppression, quarantine, UTC acquisition timestamps, EAT trend display and configurable retention.
- Online SQLite backups and checksum/integrity-checked restore to a new folder.
- Authenticated site profile with admin, engineer, technician and viewer permissions; organisation scope checked before mutations. Local automatic access is restricted to loopback binding.
- PostgreSQL selected by configuration with separate databases for each organisation.

## Source modes

The default **demo** source supplies reproducible illustrative records with two critical alerts, five warnings, three data-quality issues and four open work orders per site at initialisation. Data-quality issues remain separate from condition. The three stale fixtures are TX4, IED5 and CT/VT10. Their readings do not silently become fresh.

An open fault can remain Critical even if its data becomes stale; the separate quality field explains whether its evidence is current. No data is never treated as proof of healthy equipment.

The **jsonl** source accepts normalised events from an external read-only gateway. It seeds reference equipment but no readings, alerts or work orders. It does not silently substitute demo data. A real SCADA driver, site tag mapping, engineering rules and equipment survey must be commissioned for the installation. See `DEPLOYMENT.md`.

The collector records independently of browser sessions. The laptop launcher owns its worker process; closing the launcher stops the laptop session. A site server should supervise `worker.py` as a separate service. A single OS file lock prevents two local collectors for the same storage folder. Use one collector host per organisation set; distributed worker coordination is outside this release.

## Files and backups

SQLite files are created in `data/`, one per organisation. Application state is not saved inside the source code. Back up before replacing an installed edition. The release ZIP contains no accounts, credentials, personal records, generated databases or test fixtures already stored on disk.

```text
python manage.py backup C:/GRIDSENTRA_Backups/gridsentra-2026-11-30.zip
python manage.py restore C:/GRIDSENTRA_Backups/gridsentra-2026-11-30.zip C:/GRIDSENTRA_Restored
```

Restore requires a new directory and never overwrites the running databases. Set `GRIDSENTRA_DATA_DIR` to the restored directory before restarting. For a globally consistent maintenance snapshot, stop the collector and UI first; online backups are consistent for each database individually. The all-organisation backup covers the organisation databases and uploaded asset files, not `.env`, user credentials or gateway inbox files. Scheduled per-organisation snapshots and isolated restore checks are also available in Settings. Protect and back those up separately.

## Verification and limits

Run `python -m pip install -r requirements-dev.txt`, then `python -m pytest -q`. Read `VALIDATION.md` for the actual checks and remaining platform/site commissioning work. This package is a runnable operations foundation; completing field commissioning requires the server, gateway and site engineering inputs.
