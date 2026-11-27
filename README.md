# ATRIA · Ukti-CDSS

Local practitioner-support prototype built from the revised project proposal. The previous project is preserved in `Old/`.

## Run

From this folder:

```powershell
python -m pip install fastapi uvicorn pydantic httpx
python app.py
```

Open http://127.0.0.1:8787. The application binds to localhost. Consultations are persisted in `atria.sqlite3`; browser-tab drafts use session storage. Use synthetic data only.

## AyurParam

The server reuses `Old/prototype/.cache/remote_config.json`. Environment variables `AYURPARAM_REMOTE_URL` and `AYURPARAM_API_KEY` override it. Credentials remain server-side. The existing GPU worker must be running; an offline worker does not prevent intake, safety checks, review or export. Requesting a summary sends the synthetic consultation to that worker.

## Workflow

Create or load a consultation, confirm entered facts, run independent safety checks, optionally request an AyurParam summary, and record a review. Saved facts can be edited with an audit snapshot. New summaries archive earlier reviews. JSON export includes the consultation and event history.

The evidence library currently reports an unavailable verified corpus. No treatment candidate or clinical clearance is claimed. Yukti checks are prototype workflow guards, pending clinical expert review. The application has no authentication and is not suitable for real patient data.

## Browser checks

Install Playwright and its Chromium browser in the development environment, then run with the server active:

```powershell
python tests/browser_smoke.py
python tests/search_recovery.py
python tests/review_navigation.py
```

These checks create labelled synthetic records. Screenshots are in `docs/qa/` and independent review captures in `qa/`. Tests do not establish clinical validity or comprehensive accessibility conformance.
