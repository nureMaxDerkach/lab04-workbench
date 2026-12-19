"""Підмінні LLM-моделі для офлайн-тестів та демонстраційного режиму."""

from collections.abc import AsyncGenerator
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types


def _system_text(llm_request: LlmRequest) -> str:
    cfg = llm_request.config
    if not cfg or not cfg.system_instruction:
        return ""
    si = cfg.system_instruction
    if isinstance(si, str):
        return si
    parts = getattr(si, "parts", None) or []
    return "\n".join(getattr(p, "text", "") or "" for p in parts)


class ScriptedLlm(BaseLlm):
    """Повертає наперед задані JSON-відповіді за ключовим словом в інструкції агента."""

    script: dict[str, list[str]]
    cursors: dict[str, int] = {}

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        sys_text = _system_text(llm_request).lower()
        for key, responses in self.script.items():
            if key.lower() in sys_text:
                idx = self.cursors.get(key, 0)
                text = responses[min(idx, len(responses) - 1)]
                self.cursors[key] = idx + 1
                part = types.Part(text=text)
                yield LlmResponse(content=types.Content(role="model", parts=[part]))
                return
        raise AssertionError(f"ScriptedLlm: no matching key for instruction: {sys_text[:160]}")


class ToolCallingLlm(BaseLlm):
    """Спершу викликає інструменти зі списку calls, потім відповідає текстом answer."""

    calls: list[tuple[str, dict]] = []
    answer: str
    seen_tool_results: list[str] = []

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        last = (
            llm_request.contents[-1].parts[0]
            if llm_request.contents and llm_request.contents[-1].parts
            else None
        )
        if last is not None and last.function_response:
            self.seen_tool_results.append(str(last.function_response.response))

        if self.calls:
            name, args = self.calls.pop(0)
            part = types.Part(function_call=types.FunctionCall(name=name, args=args))
        else:
            part = types.Part(text=self.answer)
        yield LlmResponse(content=types.Content(role="model", parts=[part]))
