"""API request and response schemas."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20_000)
    # None preserves the original behavior and masks every detected category.
    # An explicit empty list means the user switched every protection filter off.
    mask_categories: list[str] | None = None


class Entity(BaseModel):
    text: str
    label: str
    start: int
    end: int


class ChatResponse(BaseModel):
    original_message: str
    anonymized_message: str
    detected_entities: list[Entity]
    raw_llm_response: str
    final_response: str
    processing_time_ms: float
    # This map is returned only to the local dashboard; it is never included in
    # the prompt sent to Gemini.
    placeholder_mapping: dict[str, str]
