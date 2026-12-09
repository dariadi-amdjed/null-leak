"""Dark Streamlit dashboard for the local NullLeak privacy proxy."""

from __future__ import annotations

import html
import json
import logging
import os
import re
from pathlib import Path
from typing import Any

import pandas as pd
import requests
import streamlit as st

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nullleak.dashboard")
st.set_page_config(page_title="NullLeak · Privacy Gateway", page_icon="N", layout="wide")

ROOT = Path(__file__).resolve().parents[1]
GITHUB_URL = "https://github.com/your-org/null-leak"  # Replace with the repository URL.
API_URL = os.getenv("NULLLEAK_API_URL", "http://127.0.0.1:8000").rstrip("/")
NAME_LABELS = {"FIRSTNAME", "MIDDLENAME", "LASTNAME", "PREFIX"}
EMAIL_LABELS = {"EMAIL"}
PHONE_LABELS = {"PHONENUMBER", "PHONEIMEI"}
PLACEHOLDER_RE = re.compile(r"\[[A-Z0-9_]+_\d+\]")
EXAMPLES = {
    "Try: Email example": "Send the report to Ahmed at ahmed@mail.com before noon.",
    "Try: Phone number": "Please call Morgan at +1 415 555 0138 to confirm the appointment.",
    "Try: Multiple PII types": "Email Sara Khan at sara.khan@example.com or call her at +1 415 555 0138.",
}

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;650&family=JetBrains+Mono:wght@400;500&display=swap');
    :root {
      --bg:#0a0a0a;
      --surface:#141414;
      --surface-2:#1a1a1a;
      --border:rgba(255,255,255,0.10);
      --border-strong:rgba(255,255,255,0.18);
      --text-1:#f2f2f2;
      --text-2:#a1a1a1;
      --text-3:#6e6e6e;
      --success-dot:#3ddc84;
      --danger-dot:#ff5c5c;
    }
    html, body, [class*="css"], .stMarkdown, p, label, button, input, textarea {
      font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif !important;
      color:var(--text-2);
    }
    .stApp { background:var(--bg); color:var(--text-2); }
    [data-testid="stHeader"], [data-testid="stToolbar"] { background:transparent; }
    [data-testid="stSidebar"] { background:var(--surface); border-right:1px solid var(--border); }
    [data-testid="stSidebar"] > div:first-child { background:var(--surface); }
    [data-testid="stSidebar"] * { color:var(--text-2); }
    h1,h2,h3,h4 { color:var(--text-1) !important; font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif !important; }
    h1 { font-size:18px !important; font-weight:650 !important; letter-spacing:-0.01em !important; }
    h2,h3 { font-size:14px !important; font-weight:600 !important; letter-spacing:0 !important; }
    p, label, .stMarkdown { font-size:13px; line-height:1.6; color:var(--text-2); }
    .block-container { max-width:1560px; padding-top:0; padding-bottom:2.5rem; }
    .topbar { display:flex; align-items:center; justify-content:space-between; padding:20px 0; border-bottom:1px solid var(--border); margin-bottom:32px; gap:16px; }
    .product-name { color:var(--text-1); font-size:18px; line-height:1.3; font-weight:650; letter-spacing:-0.01em; font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif; }
    .status-pill { display:flex; align-items:center; gap:8px; color:var(--text-2); font-size:12px; font-family:'JetBrains Mono',ui-monospace,'SF Mono',monospace; white-space:nowrap; }
    .status-dot { width:6px; height:6px; border-radius:50%; display:inline-block; flex:0 0 6px; }
    .status-dot.online { background:var(--success-dot); }
    .status-dot.offline { background:var(--danger-dot); }
    .journey-label { font-size:10.5px; color:var(--text-3); text-transform:uppercase; letter-spacing:0.08em; font-weight:600; margin-bottom:8px; }
    .stage-card { height:100%; min-height:320px; background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:24px; box-sizing:border-box; }
    .stage-card.core { border-color:var(--border-strong); }
    .stage-kicker { color:var(--text-3); font-size:10.5px; font-weight:600; text-transform:uppercase; letter-spacing:.08em; margin-bottom:12px; }
    .stage-title { color:var(--text-1); font-size:14px; font-weight:600; margin:0 0 18px; font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif; }
    .stage-body { color:var(--text-2); font-size:13px; line-height:1.6; overflow-wrap:anywhere; white-space:pre-wrap; }
    .placeholder-pill, .entity-chip { display:inline-block; padding:2px 8px; margin:2px 4px 2px 0; border-radius:4px;
      color:var(--text-1); background:var(--surface-2); border:1px solid var(--border);
      font:11px 'JetBrains Mono',ui-monospace,'SF Mono',monospace; white-space:nowrap; }
    .example-preview { opacity:0.55; }
    .example-caption { margin-top:10px; color:var(--text-3); font-size:12px; line-height:1.6; }
    div[data-testid="stTextArea"] { margin-bottom:0 !important; }
    div[data-testid="stTextArea"] textarea { background:var(--bg) !important; color:var(--text-1) !important;
      border:1px solid var(--border) !important; border-radius:8px !important; font-size:13px !important; line-height:1.6 !important; padding:14px !important; }
    div[data-testid="stTextArea"] textarea:focus { border-color:var(--border-strong) !important; box-shadow:none !important; outline:none !important; }
    div[data-testid="stTextArea"] textarea::placeholder { color:var(--text-3) !important; }
    div.stButton > button { border-radius:8px; border:1px solid var(--border); padding:10px 16px; min-height:40px;
      color:var(--text-2); background:transparent; font-size:13px; font-weight:500; line-height:1.4; white-space:normal; }
    div.stButton > button:hover { border-color:var(--border-strong); color:var(--text-1); background:var(--surface-2); }
    div.stButton > button:focus { box-shadow:none !important; border-color:var(--border-strong) !important; }
    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"],
    button[kind="primary"] { background:#f2f2f2 !important; color:#0a0a0a !important; border:1px solid #f2f2f2 !important; font-weight:600 !important; opacity:1 !important; }
    div.stButton > button[kind="primary"] *,
    div.stButton > button[data-testid="stBaseButton-primary"] * { color:#0a0a0a !important; opacity:1 !important; }
    div.stButton > button[kind="primary"]:hover,
    div.stButton > button[data-testid="stBaseButton-primary"]:hover { background:#ffffff !important; border-color:#ffffff !important; color:#0a0a0a !important; }
    div.stButton > button[kind="primary"]:disabled { background:#d8d8d8 !important; color:#0a0a0a !important; opacity:0.65 !important; }
    div[data-testid="stAlert"] { background:var(--surface); border:1px solid var(--border-strong); color:var(--text-1); border-radius:8px; }
    [data-testid="stExpander"] { background:var(--surface); border:1px solid var(--border); border-radius:8px; }
    [data-testid="stDataFrame"] { border:1px solid var(--border); border-radius:8px; overflow:hidden; }
    .mapping-table-wrap { width:100%; overflow-x:auto; margin:12px 0 20px; }
    .mapping-table { width:100%; min-width:100%; border-collapse:collapse; table-layout:fixed; background:transparent; }
    .mapping-table th, .mapping-table td { text-align:left; padding:10px 12px; border-bottom:1px solid var(--border);
      color:var(--text-2); font-size:12px; vertical-align:top; overflow-wrap:anywhere; word-break:break-word; }
    .mapping-table th { color:var(--text-3); font-size:10.5px; font-weight:600; text-transform:uppercase; letter-spacing:0.06em; }
    .mapping-table td { font-family:'JetBrains Mono',ui-monospace,'SF Mono',monospace; }
    .mapping-table td:first-child { color:var(--text-1); width:38%; }
    .mapping-table td:last-child { width:62%; }
    .mapping-table tr:last-child td { border-bottom:0; }
    [data-testid="stRadio"] > div[role="radiogroup"] { gap:8px; flex-wrap:wrap; }
    [data-testid="stRadio"] label { border:1px solid var(--border); border-radius:8px; padding:6px 12px; background:transparent; color:var(--text-3) !important; margin:0 !important; }
    [data-testid="stRadio"] label:has(input:checked) { background:var(--surface-2); border-color:var(--border-strong); color:var(--text-1) !important; }
    [data-testid="stRadio"] label p { color:inherit !important; margin:0; font-size:12px; font-weight:500; }
    [data-testid="stRadio"] div[role="radio"] { display:none; }
    [data-testid="stRadio"] input[type="radio"] { display:none; }
    [data-testid="stCheckbox"] label { gap:10px; margin-bottom:8px !important; }
    [data-testid="stCheckbox"] label p { color:var(--text-2) !important; font-size:13px; }
    [data-testid="stCheckbox"] span[role="checkbox"] { border:1px solid var(--border-strong) !important; background:transparent !important; border-radius:4px !important; }
    [data-testid="stCheckbox"] span[role="checkbox"][aria-checked="true"] { background:var(--text-1) !important; border-color:var(--text-1) !important; }
    [data-testid="stCheckbox"] span[role="checkbox"][aria-checked="true"] svg { fill:var(--bg) !important; stroke:var(--bg) !important; }
    *:focus-visible { outline:1px solid var(--border-strong) !important; outline-offset:2px; }
    .footnote { color:var(--text-3); font-size:11px; line-height:1.6; padding-top:12px; overflow-wrap:anywhere; }
    .metrics-badge { display:inline-flex; flex-wrap:wrap; align-items:center; gap:6px 10px; padding:8px 12px; border:1px solid var(--border); border-radius:999px;
      background:transparent; color:var(--text-3); font:11px 'JetBrains Mono',ui-monospace,'SF Mono',monospace; margin:8px 0 16px; max-width:100%; }
    .metrics-badge span { white-space:nowrap; }
    .metrics-badge strong { color:var(--text-2); font-weight:500; }
    .char-caption { margin-top:8px !important; color:var(--text-3); font-size:12px; font-family:'JetBrains Mono',ui-monospace,'SF Mono',monospace; }
    .sample-label { margin-top:12px; margin-bottom:8px; color:var(--text-3); font-size:11px; text-transform:uppercase; letter-spacing:0.06em; font-weight:600; }
    [data-testid="column"] { overflow:visible !important; }
    [data-testid="stVerticalBlock"] { overflow:visible !important; }
    .status-meta { margin-top:10px; color:var(--text-2); font-size:13px; line-height:1.6; }
    .status-meta .mono { font-family:'JetBrains Mono',ui-monospace,'SF Mono',monospace; color:var(--text-3); }
    @media (max-width:1100px) {
      [data-testid="stAppViewContainer"] section.main div[data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; gap:24px !important; }
      [data-testid="stAppViewContainer"] section.main div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
        width:100% !important; min-width:100% !important; flex:1 1 100% !important;
      }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_metrics() -> dict[str, float]:
    """Read and cache the bundled model evaluation metrics."""
    metrics_path = ROOT / "model_onnx" / "test_metrics.json"
    with metrics_path.open(encoding="utf-8") as metrics_file:
        raw = json.load(metrics_file)
    return {
        "F1 Score": float(raw["test_f1"]),
        "Precision": float(raw["test_precision"]),
        "Recall": float(raw["test_recall"]),
    }


def set_example(value: str) -> None:
    """Set sample text before Streamlit reruns the script."""
    st.session_state["message_input"] = value


def render_anonymized(text: str, mapping: dict[str, str]) -> str:
    """Escape all content and render known placeholders as typed badges."""
    parts: list[str] = []
    cursor = 0
    for match in PLACEHOLDER_RE.finditer(text):
        parts.append(html.escape(text[cursor:match.start()]))
        placeholder = match.group(0)
        parts.append(f'<span class="placeholder-pill">{html.escape(placeholder)}</span>')
        cursor = match.end()
    parts.append(html.escape(text[cursor:]))
    return "".join(parts) if mapping else html.escape(text)


def render_card(step: str, title: str, body: str, *, core: bool = False) -> None:
    class_name = "stage-card core" if core else "stage-card"
    st.markdown(
        f'<div class="{class_name}"><div class="stage-kicker">{step}</div>'
        f'<div class="stage-title">{title}</div><div class="stage-body">{body}</div></div>',
        unsafe_allow_html=True,
    )


metrics = load_metrics()
health_ok = False
try:
    health_response = requests.get(f"{API_URL}/health", timeout=2)
    health_response.raise_for_status()
    health_ok = health_response.json().get("status") == "ok"
except (requests.RequestException, ValueError) as exc:
    logger.info("Health check failed: %s", type(exc).__name__)

with st.sidebar:
    st.markdown("### Protection filters")
    st.caption("Choose which detected categories are replaced before Gemini receives the prompt.")
    mask_names = st.checkbox("Mask names", value=True, key="mask_names")
    mask_emails = st.checkbox("Mask emails", value=True, key="mask_emails")
    mask_phones = st.checkbox("Mask phone numbers", value=True, key="mask_phones")
    st.markdown("### Model performance")
    st.markdown(
        f'<div class="metrics-badge"><span><strong>F1</strong> {metrics["F1 Score"]:.1%}</span>'
        f'<span>?</span><span><strong>Precision</strong> {metrics["Precision"]:.1%}</span>'
        f'<span>?</span><span><strong>Recall</strong> {metrics["Recall"]:.1%}</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="footnote">Pseudonymization, not encryption. Educational prototype - not for real sensitive data.</div>',
        unsafe_allow_html=True,
    )

status_state = "online" if health_ok else "offline"
status_label = "API Online" if health_ok else "API Offline"
st.markdown(
    '<div class="topbar"><div class="product-name">NullLeak</div>'
    f'<div class="status-pill"><span class="status-dot {status_state}"></span>{status_label}</div></div>',
    unsafe_allow_html=True,
)

left, middle, right = st.columns([1.1, 1.3, 1.0], gap="large")
with left:
    st.markdown('<div class="journey-label">01 — Raw input</div>', unsafe_allow_html=True)
    st.subheader("Compose your message")
    message = st.text_area(
        "Message", key="message_input", height=230, max_chars=20_000,
        placeholder="Send the report to Ahmed at ahmed@mail.com, his number is 0555123456",
        label_visibility="collapsed",
    )
    st.markdown(f'<div class="char-caption">{len(message):,} / 20,000 characters</div>', unsafe_allow_html=True)
    st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
    submitted = st.button("Analyze & Send Securely", type="primary", use_container_width=True)
    st.markdown('<div class="sample-label">Sample prompts</div>', unsafe_allow_html=True)
    for label, sample in EXAMPLES.items():
        st.button(label, key=f"sample_{label}", on_click=set_example, args=(sample,), use_container_width=True)

with middle:
    st.markdown('<div class="journey-label">02 — Local processing</div>', unsafe_allow_html=True)
    st.subheader("Sanitization Room")
    if "chat_result" in st.session_state:
        previous = st.session_state["chat_result"]
        mapping = previous["placeholder_mapping"]
        masked_content = render_anonymized(previous["anonymized_message"], mapping)
        render_card("ONLY MASKED TEXT GOES OUTBOUND", "Anonymized prompt", masked_content, core=True)
        st.markdown(
            f'<div style="margin-top:10px;color:var(--text-2);font-size:13px;">'
            f'<strong>Masked {len(mapping)} personal data points</strong> · '
            f'<span style="font-family:\'JetBrains Mono\',ui-monospace,monospace;color:var(--text-3);">{previous["processing_time_ms"]:,.0f} ms</span></div>',
            unsafe_allow_html=True,
        )
        if mapping:
            mapping_rows = "".join(
                f"<tr><td>{html.escape(str(placeholder))}</td><td>{html.escape(str(value))}</td></tr>"
                for placeholder, value in mapping.items()
            )
            st.markdown(
                '<table class="mapping-table"><thead><tr><th>Placeholder</th>'
                '<th>Original value — local only</th></tr></thead>'
                f"<tbody>{mapping_rows}</tbody></table>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown('<div class="footnote">No values were masked with the current filter selection.</div>', unsafe_allow_html=True)
        entities = previous["detected_entities"]
        if entities:
            chips = "".join(f'<span class="entity-chip">{html.escape(str(entity["label"]))}</span>' for entity in entities)
            st.markdown(f'<div class="status-meta"><strong>Detected spans</strong></div><div style="margin-top:8px">{chips}</div>', unsafe_allow_html=True)
            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            st.dataframe(
                pd.DataFrame(entities, columns=["text", "label", "start", "end"]),
                column_config={
                    "text": st.column_config.TextColumn("Detected value", width="large"),
                    "label": st.column_config.TextColumn("PII type", width="medium"),
                    "start": st.column_config.NumberColumn("Start", width="small", format="%d"),
                    "end": st.column_config.NumberColumn("End", width="small", format="%d"),
                },
                use_container_width=True,
                height=min(360, max(150, 42 * len(entities) + 42)),
                hide_index=True,
            )
    else:
        example = (
            '<div class="example-preview">'
            'Email <span class="placeholder-pill">[PERSON_1]</span> '
            '(<span class="placeholder-pill">[EMAIL_1]</span>) about the '
            '<span class="placeholder-pill">[PROJECT_NAME_1]</span> deadline.'
            '<div class="example-caption">Example — try a sample prompt or write your own</div>'
            '</div>'
        )
        render_card("LOCAL NER — REQUEST-SCOPED MAP", "Anonymized prompt", example, core=True)
        st.markdown('<div class="footnote">Detected spans and the local placeholder map will appear here after analysis.</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="journey-label">03 — Gemini response</div>', unsafe_allow_html=True)
    st.subheader("Restored response")
    response_view = st.radio(
        "Response view", ["Restored", "Raw with placeholders"], horizontal=True,
        label_visibility="collapsed", key="response_view",
    )
    if "chat_result" in st.session_state:
        result = st.session_state["chat_result"]
        show_raw = response_view == "Raw with placeholders"
        response_text = result["raw_llm_response"] if show_raw else result["final_response"]
        response_title = "As Gemini received it" if show_raw else "After full restoration"
        render_card("PROVIDER OUTPUT" if show_raw else "READY FOR YOU", response_title, html.escape(response_text))
        st.markdown(
            f'<div class="char-caption">End-to-end time: {result["processing_time_ms"]:,.0f} ms</div>',
            unsafe_allow_html=True,
        )
    else:
        render_card("PROVIDER OUTPUT", "Your response", '<span style="color:var(--text-3)">The response will appear here.</span>')

if submitted:
    if not message.strip():
        st.error("Enter a message first.")
    else:
        mask_categories: list[str] = []
        if mask_names:
            mask_categories.extend(sorted(NAME_LABELS))
        if mask_emails:
            mask_categories.extend(sorted(EMAIL_LABELS))
        if mask_phones:
            mask_categories.extend(sorted(PHONE_LABELS))
        try:
            # A stale Streamlit process may still serve old code on port 8501; stop it and restart if the UI looks unchanged.
            logger.info("Submitting POST /chat to %s", API_URL)
            with st.spinner("Detecting personal information and asking Gemini…"):
                response = requests.post(
                    f"{API_URL}/chat",
                    json={"message": message, "mask_categories": mask_categories},
                    timeout=120,
                )
            logger.info("POST /chat returned HTTP %s", response.status_code)
            response.raise_for_status()
            st.session_state["chat_result"] = response.json()
            st.rerun()
        except requests.RequestException as exc:
            logger.exception("POST /chat did not complete")
            st.error(f"Could not complete the API request ({type(exc).__name__}). Check that the API is running at {API_URL}.")
        except (KeyError, TypeError, ValueError) as exc:
            logger.exception("The API returned an unexpected response")
            st.error(f"The API response could not be displayed ({type(exc).__name__}).")

st.markdown(
    f'<div class="footnote">NullLeak uses pseudonymization, not encryption. Educational prototype — not for real sensitive data. '
    f'<a href="{html.escape(GITHUB_URL)}" target="_blank">GitHub project</a></div>',
    unsafe_allow_html=True,
)
