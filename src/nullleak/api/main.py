"""FastAPI application for the local privacy proxy."""

from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from nullleak.api.schemas import ChatRequest, ChatResponse
from nullleak.privacy_engine.anonymizer import anonymize
from nullleak.privacy_engine.detector import get_detector
from nullleak.privacy_engine.restorer import restore
from nullleak.privacy_engine.session_store import SessionStore, session_store
from nullleak.providers.base import LLMProvider

logger = logging.getLogger(__name__)
app = FastAPI(title="NullLeak API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Content-Type"],
)


def _provider() -> LLMProvider:
    from nullleak.providers.gemini_provider import GeminiProvider
    return GeminiProvider()


def _detector() -> Any:
    return get_detector()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "provider": "Gemini", "model": "local ONNX"}


@app.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    started = time.perf_counter()
    try:
        entities = _detector().detect(payload.message)
        selected = set(payload.mask_categories) if payload.mask_categories is not None else None
        entities_to_mask = [
            entity for entity in entities
            if selected is None or str(entity["label"]).upper() in selected
        ]
        anonymized, mapping = anonymize(payload.message, entities_to_mask)
    except Exception as exc:
        # Fail closed: a detector/anonymizer failure must never send the original text to Gemini.
        logger.exception("Local privacy processing failed")
        raise HTTPException(status_code=503, detail="Local privacy processing failed; request was not sent.") from exc

    store: SessionStore = getattr(request.app.state, "session_store", session_store)
    session_id = store.create(mapping)
    try:
        provider: LLMProvider = getattr(request.app.state, "provider", None) or _provider()
        raw_response = await provider.generate(anonymized)
        restored = restore(raw_response, store.get(session_id))
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("LLM provider request failed")
        raise HTTPException(status_code=502, detail="LLM provider request failed.") from exc
    finally:
        store.delete(session_id)

    return ChatResponse(
        original_message=payload.message,
        anonymized_message=anonymized,
        detected_entities=entities,
        raw_llm_response=raw_response,
        final_response=restored,
        processing_time_ms=round((time.perf_counter() - started) * 1000, 2),
        placeholder_mapping=mapping,
    )
