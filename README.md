# NullLeak

NullLeak is an educational local proxy that pseudonymizes detected personal information before a message is sent to Google's Gemini API. A bundled ONNX token-classification model finds spans; the application replaces each span with a request-local marker, sends the edited message, and restores markers in Gemini's response.

```text
Browser / Streamlit
        |
        v
FastAPI -> local ONNX NER -> [EMAIL_1], [FIRSTNAME_1], ...
        |                                  |
        +---------- anonymized text ------> Gemini
                                           |
                        local map <--- response markers
                                           |
                                      restored reply
```

## Setup

Use Python 3.10 or newer. From this directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Put your Gemini API key in `.env` as `GEMINI_API_KEY=...`. The model files are loaded locally from `model_onnx/`; the model itself is not modified. To select another path, set `NULLLEAK_MODEL_DIR`.

Start the API in one terminal:

```powershell
$env:PYTHONPATH = "src"
uvicorn nullleak.api.main:app --reload
```

Start the dashboard in another activated terminal:

```powershell
$env:PYTHONPATH = "src"
streamlit run dashboard/app.py
```

The API exposes `POST /chat` and a small `GET /health` status route. The dashboard defaults to `http://127.0.0.1:8000`; set `NULLLEAK_API_URL` to change it. `POST /chat` accepts an optional `mask_categories` list (`FIRSTNAME`, `LASTNAME`, `MIDDLENAME`, `PREFIX`, `EMAIL`, `PHONENUMBER`, `PHONEIMEI`). Omitting it masks all detected categories; an empty list masks none. The response's `placeholder_mapping` is returned to the local dashboard for display and is never sent to Gemini.

Run the unit and API tests with `pytest`. The detector integration test runs the actual bundled model and requires its ONNX runtime dependencies; it is marked `integration`.

## Model metrics

The bundled `test_metrics.json` reports precision **0.8609**, recall **0.9014**, and F1 **0.8806** (test loss 0.1004). These are measured test-set results, not a guarantee that every personal detail will be found in a live message.

## Limits and privacy notes

- This is pseudonymization, not encryption. Placeholders and the local mapping do not provide cryptographic protection.
- The NER model can miss personal information or mark spans incorrectly. The API fails closed when detection or anonymization raises an error, but a successful run does not prove that all PII was caught.
- Context can still reveal identity after names and contact details are replaced.
- The original message and model output are returned to the dashboard/API caller. Do not expose this prototype to untrusted networks or enter real sensitive information.
- The mapping is kept in process memory only for the duration of a request and deleted afterward. A production multi-worker setup needs a shared store such as Redis with a short TTL and appropriate access controls.
- Google Gemini receives the anonymized message, so review the provider's current terms and data settings before using any real information.
- Gemini responses in this demo are text-only simulations of completing requested tasks; NullLeak does not send real emails, access external accounts, or perform actions outside this conversation.
