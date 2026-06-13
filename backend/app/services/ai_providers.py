from __future__ import annotations

import abc
import re

from app.core.config import settings


class AIProvider(abc.ABC):
    @abc.abstractmethod
    async def summarize(self, text: str, language_hint: str) -> str:
        raise NotImplementedError


class MockProvider(AIProvider):
    async def summarize(self, text: str, language_hint: str) -> str:
        sentences = re.split(r"(?<=[.!?؟])\s+", text.strip())
        selected = [sentence.strip() for sentence in sentences if len(sentence.strip()) > 24][:6]
        if not selected:
            selected = [text[:500]]
        return "\n".join(f"- {sentence}" for sentence in selected)


class OpenAIProvider(AIProvider):
    async def summarize(self, text: str, language_hint: str) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": _system_prompt(language_hint)},
                {"role": "user", "content": text[:16000]},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""


class ClaudeProvider(AIProvider):
    async def summarize(self, text: str, language_hint: str) -> str:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        response = await client.messages.create(
            model="claude-3-5-haiku-latest",
            max_tokens=1200,
            system=_system_prompt(language_hint),
            messages=[{"role": "user", "content": text[:16000]}],
        )
        return "\n".join(block.text for block in response.content if getattr(block, "type", "") == "text")


class GeminiProvider(AIProvider):
    async def summarize(self, text: str, language_hint: str) -> str:
        import google.generativeai as genai

        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = await model.generate_content_async(f"{_system_prompt(language_hint)}\n\n{text[:16000]}")
        return response.text or ""


def get_ai_provider(provider_name: str) -> AIProvider:
    provider = provider_name.lower().strip()
    if provider == "openai":
        return OpenAIProvider()
    if provider in {"claude", "anthropic"}:
        return ClaudeProvider()
    if provider == "gemini":
        return GeminiProvider()
    return MockProvider()


def _system_prompt(language_hint: str) -> str:
    language_instruction = "Use Arabic when the source is Arabic or mixed Arabic." if language_hint in {"arabic", "mixed"} else "Use clear student-friendly English."
    return (
        "You are ExamPilot AI, a study assistant. Create a concise exam-focused summary, "
        "prioritize concepts likely to be tested, define key terms, and keep explanations actionable. "
        f"{language_instruction}"
    )
