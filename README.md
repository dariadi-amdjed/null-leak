# NullLeak

NullLeak is an educational local proxy that pseudonymizes detected personal information before a message is sent to Google's Gemini API. A bundled ONNX token-classification model finds spans; the application replaces each span with a request-local marker, sends the edited message, and restores markers in Gemini's response.

![NullLeak dashboard](docs/architecture.png)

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

![NullLeak dashboard](docs/dashboard.png)


## How it works

1. The user sends a message through the Streamlit dashboard or directly to the API.
2. A locally running ONNX NER model (no network call) scans the message and detects personal information spans — names, emails, phone numbers, and more.
3. Each detected span is replaced with a request-scoped placeholder (e.g. `[FIRSTNAME_1]`, `[EMAIL_1]`). The mapping between placeholders and real values is kept only in memory, for the duration of that one request.
4. Only the anonymized text is sent to Gemini.
5. Gemini's reply (which may echo the placeholders back) is restored locally: every placeholder the model still knows about is swapped back to its original value before the response reaches the user.
6. If detection or anonymization fails at any point, the request is aborted — the original, unmasked message is never sent to Gemini.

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

## The model

The bundled NER model is a fine-tuned `distilbert-base-uncased`, trained from scratch for this project:

- **Dataset**: [`ai4privacy/pii-masking-200k`](https://huggingface.co/datasets/ai4privacy/pii-masking-200k) — English subset, 20,000 sampled examples
- **Task**: token classification (BIO tagging) across **56 distinct PII entity types**
- **Training**: 3 epochs, fine-tuned in Google Colab with the Hugging Face `Trainer` API
- **Export**: converted from PyTorch to ONNX (opset 18) for fast, dependency-light local inference via `optimum.onnxruntime`

The bundled `test_metrics.json` reports, on a held-out test split the model never saw during training:

| Metric | Score |
|---|---|
| F1 Score | 88.1% |
| Precision | 86.1% |
| Recall | 90.1% |

These are measured test-set results, not a guarantee that every personal detail will be found in a live message.

## Project structure

```
model_onnx/              # the trained, exported NER model (tracked via Git LFS)
src/nullleak/
  privacy_engine/         # detector.py, anonymizer.py, restorer.py, session_store.py
  providers/              # base.py (swappable LLM interface), gemini_provider.py
  api/                    # main.py (FastAPI /chat and /health), schemas.py
dashboard/
  app.py                  # Streamlit dashboard — full pipeline visibility for demos
tests/                    # pytest suite covering detection, anonymization, restoration,
                           # session isolation, and the API
```

## Limits and privacy notes

- This is pseudonymization, not encryption. Placeholders and the local mapping do not provide cryptographic protection.
- The NER model can miss personal information or mark spans incorrectly. The API fails closed when detection or anonymization raises an error, but a successful run does not prove that all PII was caught.
- Context can still reveal identity after names and contact details are replaced.
- The original message and model output are returned to the dashboard/API caller. Do not expose this prototype to untrusted networks or enter real sensitive information.
- The mapping is kept in process memory only for the duration of a request and deleted afterward. A production multi-worker setup needs a shared store such as Redis with a short TTL and appropriate access controls.
- Google Gemini receives the anonymized message, so review the provider's current terms and data settings before using any real information.
- Gemini responses in this demo are text-only simulations of completing requested tasks; NullLeak does not send real emails, access external accounts, or perform actions outside this conversation.
- This is an educational prototype, not production-ready for real medical, financial, or legal data.