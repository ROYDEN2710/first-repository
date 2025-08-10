from __future__ import annotations

from typing import List, Dict, Optional

from tenacity import retry, stop_after_attempt, wait_exponential_jitter

try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore


ChatMessage = Dict[str, str]


class LLMBackend:
    def chat(self, model: str, messages: List[ChatMessage], temperature: float = 0.2) -> str:
        raise NotImplementedError


class DeterministicLLM(LLMBackend):
    """A minimal fallback that replies deterministically and never calls tools."""

    def chat(self, model: str, messages: List[ChatMessage], temperature: float = 0.2) -> str:  # noqa: ARG002
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        return (
            "Final Answer: Hello, I am JARVIS. I do not have external model access in this environment, "
            f"but I received your request: {last_user}"
        )


class OpenAICompatibleLLM(LLMBackend):
    def __init__(self, api_key: Optional[str], base_url: Optional[str] = None) -> None:
        if OpenAI is None:
            raise RuntimeError("openai package is not available")
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    @retry(wait=wait_exponential_jitter(initial=1, max=8), stop=stop_after_attempt(3))
    def chat(self, model: str, messages: List[ChatMessage], temperature: float = 0.2) -> str:
        completion = self.client.chat.completions.create(
            model=model,
            messages=messages,  # type: ignore[arg-type]
            temperature=temperature,
        )
        return completion.choices[0].message.content or ""


def make_llm(api_key: Optional[str], base_url: Optional[str]) -> LLMBackend:
    if api_key or base_url:
        try:
            return OpenAICompatibleLLM(api_key=api_key, base_url=base_url)
        except Exception:
            return DeterministicLLM()
    return DeterministicLLM()