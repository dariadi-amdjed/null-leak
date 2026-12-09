"""Gemini provider using Google's official Gen AI SDK."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from google import genai

from nullleak.providers.base import LLMProvider

# This makes Gemini simulate completing tasks in natural language for demo purposes only;
# it never actually sends emails, accesses accounts, or performs real actions outside this text conversation.
SYSTEM_INSTRUCTION = (
    "You are an internal AI assistant embedded in an organization's secure workflow tool "
    "(similar to what a hospital, bank, or enterprise back office would use). The user's message "
    "has already had personal information replaced with placeholders like [PERSON_1] or [EMAIL_1] "
    "by a privacy layer before reaching you — this is expected and not something to comment on or "
    "flag as missing information. "
    "Respond as a cooperative, competent assistant actually completing the requested task: if asked "
    "to draft a message, draft it in full using the placeholders naturally in place of real names/"
    "emails/phone numbers, as if they were real values. If asked to summarize, confirm, or take an "
    "action, respond as though you performed it within this tool's workflow, in natural confident "
    "language. Do not refuse on the grounds of being an AI without hands, do not lecture about your "
    "limitations, and do not ask the user to clarify what the placeholders mean. Keep responses "
    "concise and professional, in the tone of an efficient office assistant."
)


class GeminiProvider(LLMProvider):
    def __init__(self, model: str | None = None) -> None:
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "your_key_here":
            raise ValueError("GEMINI_API_KEY is missing; add it to your .env file.")
        self.client = genai.Client(api_key=api_key)
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")

    async def generate(self, prompt: str) -> str:
        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
            config={"system_instruction": SYSTEM_INSTRUCTION},
        )
        return response.text or ""
