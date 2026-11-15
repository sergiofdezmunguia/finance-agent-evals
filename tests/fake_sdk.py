"""Cliente simulado del Agent SDK: reproduce una conversación con mensajes reales del SDK sin
llamar al modelo (0 € y determinista)."""

from __future__ import annotations

import json
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)


def script(
    steps: list[tuple[str, dict[str, Any], Any]],
    structured: dict[str, Any] | None,
    *,
    api_key_source: str = "none",
    is_error: bool = False,
    api_error_status: int | None = None,
):
    """steps: (herramienta, entrada, resultado). Devuelve un `query_fn` compatible."""
    calls: list[dict[str, Any]] = []

    async def query_fn(*, prompt: str, options: Any):
        calls.append({"prompt": prompt, "options": options})
        yield SystemMessage("init", {"apiKeySource": api_key_source, "model": "fake-model"})
        for i, (name, args, result) in enumerate(steps):
            yield AssistantMessage([ToolUseBlock(f"tu_{i}", name, args)], "fake-model")
            text = result if isinstance(result, str) else json.dumps(result)
            yield UserMessage([ToolResultBlock(f"tu_{i}", [{"type": "text", "text": text}])])
        if structured:
            yield AssistantMessage([TextBlock(structured["answer"])], "fake-model")
        yield ResultMessage(
            subtype="success", duration_ms=10, duration_api_ms=8, is_error=is_error,
            num_turns=len(steps) + 1, session_id="s", total_cost_usd=0.0123,
            usage={"input_tokens": 100, "output_tokens": 50, "cache_read_input_tokens": 1000},
            result=structured["answer"] if structured else None,
            structured_output=structured, api_error_status=api_error_status,
            errors=["rate_limit"] if api_error_status else None,
        )  # fmt: skip

    query_fn.calls = calls  # type: ignore[attr-defined]
    return query_fn
