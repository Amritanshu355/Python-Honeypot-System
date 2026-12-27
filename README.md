# Watchpost · Python honeypot dashboard

[Explore the simulated dashboard](https://watchpost-355.vercel.app/) · [Automated tests](test_dashboard.py) · [CI workflow](.github/workflows/tests.yml)

![Watchpost event map and severity breakdown](preview.webp)

Watchpost visualizes SSH login events for a local teaching lab. The public demo fetches a rolling ten-minute synthetic feed from a Node function every five seconds and measures request latency. Click a location, filter by severity, pause updates or download the filtered event list as JSON. The marker locations are illustrative. No external IP lookup, SSH listener, live credentials or lab records are part of the public deployment.

## Local dashboard

Use Python 3.12 in a clean directory. On Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m unittest -v
.venv\Scripts\python generate_sample_data.py
.venv\Scripts\python app.py
```

On Linux or macOS use `python3 -m venv .venv` and replace the Python executable above with `.venv/bin/python`. The sample generator adds 200 fictional records per run. Skip it to start empty.

Visit http://127.0.0.1:5000/ to inspect the latest 200 SQLite records. Local mode replaces the synthetic map with event frequency and severity. The browser polls /api/events every five seconds. The detailed view at /overview includes search, historical reports and export tools. Some legacy views load third-party CSS and chart libraries.

## Lab boundaries

- Flask runs on loopback with debug disabled. Keep it local. There is no public dashboard authentication.
- The optional SSH component is disabled by default and belongs only in an isolated, authorized lab. Authentication and session channels are denied. A threshold of five attempts from one address within 60 seconds flags the fifth event.
- Passwords are discarded before logging and storage. The local database retains usernames and source addresses. The new dashboard feed omits usernames, passwords and session IDs.
- A fresh database at database/lab-v2.db and a separate lab host key avoid reusing old tracked data. Existing databases, reports, logs and keys are not migrated. Treat any previously published keys as compromised.
- Tests use temporary storage and cover defaults, authentication denial, redaction, event filtering, threshold boundaries, host validation and page rendering. CI targets Python 3.11 and 3.12.

## Model and live demo

Run `node preview.cjs` and open http://127.0.0.1:8080. Each synthetic window contains an independent pair of simulated counts for the current and previous five seconds. These are sample features, not a continuous per-address log. The map shows the most recent classification per location. Use Alerts to inspect elevated scores and Export for JSON or print to PDF.

Run `python train.py` with scikit-learn 1.8.0 and NumPy to regenerate demo/model.json. An Isolation Forest trained on 3,000 synthetic samples scores all 680 supported input pairs offline. The dashboard looks up each new pair and compares it with the training threshold. Model details shows validation metrics for 1,000 synthetic samples only. The local Flask dashboard uses the lab rules instead.

## Vercel deployment

Publish only the demo directory. The public simulation uses documentation addresses and computed severity levels. The map is derived from Natural Earth land geometry via world-atlas. See [license](demo/world-atlas-license.txt).
