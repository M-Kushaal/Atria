# ATRIA · Ukti-CDSS

Local practitioner-support prototype built from the revised project proposal. The previous project is preserved in `Old/`.

## Run

From this folder:

```powershell
python -m pip install fastapi uvicorn pydantic httpx
python app.py
```

Open http://127.0.0.1:8787. The application binds to localhost. Consultations are persisted in `atria.sqlite3`; browser-tab drafts use session storage. Use synthetic data only.

On first use, create a doctor ID and a password of at least eight characters. This first account retains the existing synthetic records. Later visits require sign-in. Passwords use salted PBKDF2 hashes; sessions expire after eight hours. Keep this prototype on localhost. It is not approved for real patient data or public deployment.

## Practitioner workspace

- Speak consultation: guided questions capture patient notes, medicines, allergies and assessment into editable fields. The practitioner confirms the transcript and history. Browser speech recognition must be available and microphone permission granted; browsers may process audio through an online service. No audio recording is stored by this app. Typed entry remains available.
- Record age, height in cm, weight in kg and blood group. Use a consistent patient ID for follow-ups; aliases alone do not link patients.
- Document downloads a readable `.txt` consultation with measurements, notes, safety findings and the recorded decision.
- Daily activity shows actual consultation counts for the last 14 local calendar days and weight history for a selected patient ID, with a table of plotted values.
- Consultations appear newest first by their original creation time. Editing a record does not move it to the top. Relative date labels use local calendar days.
- Connections includes a pending live Excel workbook connection and an SMS placeholder. Neither sends data. The workbook link and access method are still required; SMS is explicitly deferred.

## AyurParam

The server reuses `Old/prototype/.cache/remote_config.json`. Environment variables `AYURPARAM_REMOTE_URL` and `AYURPARAM_API_KEY` override it. Credentials remain server-side. The existing GPU worker must be running; an offline worker does not prevent intake, safety checks, review or export. Requesting a summary sends the synthetic consultation to that worker.

## Workflow

Create or load a consultation, confirm entered facts, run independent safety checks, optionally request an AyurParam summary, and record a review. Saved facts can be edited with an audit snapshot. New summaries archive earlier reviews. JSON export includes the consultation and event history.

The classical library contains unverified draft passages. Reference suggestions require matching passages marked `verified` with a named reviewer, review date, provenance and rights metadata. With the current corpus, suggestions remain unavailable. When verified sources and the worker are connected, reference IDs in returned structured suggestions must match supplied records; suggestions remain unverified model output for practitioner review. No treatment candidate or clinical clearance is claimed. Yukti checks are prototype workflow guards, pending clinical expert review.

## Browser checks

Install Playwright and its Chromium browser in the development environment. Current isolated checks start their own server, use a temporary database and do not modify saved practitioner records:

```powershell
python tests/workspace_checks.py
python tests/workspace_browser.py
```

The browser check mocks the external speech recognition service to exercise transcript capture. It does not verify microphone accuracy, external speech availability, live AyurParam output, Excel synchronization or SMS delivery. Tests do not establish clinical validity or comprehensive accessibility conformance.

Older scripts such as `browser_smoke.py`, `search_recovery.py` and `review_navigation.py` predate the doctor sign-in flow.
