from __future__ import annotations

import pytest

from finance_agent import agent
from tests.fake_sdk import script

PLAN_OCT = {
    "answer": "En octubre de 2026 aportaste 200,00 € al plan (150 + 50).",
    "figures": [{"label": "plan octubre", "value_eur": 200.0,
                 "source": "investments_overview(months=7)",
                 "verified_with": "list_transactions(category=inversion)"}],
    "no_data": False,
}  # fmt: skip


@pytest.fixture
def options(tmp_path):
    return agent.build_options(root=tmp_path / "s")


def test_options_are_isolated_and_read_only(options):
    assert options.tools == []
    assert options.setting_sources == []
    assert options.strict_mcp_config is True
    for t in agent.FORBIDDEN_POS_TOOLS:
        assert f"mcp__pos__{t}" not in options.allowed_tools
        assert f"mcp__pos__{t}" in options.disallowed_tools
    pos = options.mcp_servers["pos"]
    assert pos["args"] == ["-m", "finance_agent.pos_server"]
    assert set(pos["env"]) >= {"POS_DATA_DIR", "POS_CONFIG_DIR"}
    assert "ANTHROPIC_API_KEY" not in pos["env"]
    assert options.output_format["type"] == "json_schema"


async def test_permission_callback_denies_unlisted(options):
    allow = await options.can_use_tool("mcp__pos__finance_summary", {}, None)
    deny = await options.can_use_tool("mcp__pos__categorize_transactions", {}, None)
    bash = await options.can_use_tool("Bash", {"command": "ls"}, None)
    assert allow.behavior == "allow"
    assert deny.behavior == "deny" and bash.behavior == "deny"


async def test_run_collects_trace_and_answer(options):
    fake = script(
        [("mcp__pos__investments_overview", {"months": 7}, {"contributions": [{"plan_cents": 20000}]}),
         ("mcp__fa__calc", {"expression": "150 + 50"}, "150 + 50 = 200"),
         ("StructuredOutput", PLAN_OCT, "ok")],
        PLAN_OCT,
    )  # fmt: skip
    rec = await agent.run("¿Cuánto aporté?", options, query_fn=fake)
    assert rec.answer.startswith("En octubre")
    assert [tc.short for tc in rec.tool_calls] == ["investments_overview", "calc"]
    assert '"plan_cents": 20000' in rec.tool_calls[0].result
    assert rec.num_turns == 4 and rec.cost_usd == pytest.approx(0.0123)
    assert rec.api_key_source == "none"
    assert fake.calls[0]["prompt"] == "¿Cuánto aporté?"


@pytest.mark.parametrize(
    "var", ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK"]
)
async def test_refuses_paid_credentials_in_env(options, monkeypatch, var):
    monkeypatch.setenv(var, "x")
    fake = script([], PLAN_OCT)
    with pytest.raises(agent.PaidAuthError):
        await agent.run("hola", options, query_fn=fake)
    assert fake.calls == []  # ni siquiera arranca el CLI


async def test_refuses_when_cli_reports_api_key(options):
    fake = script([], PLAN_OCT, api_key_source="ANTHROPIC_API_KEY")
    with pytest.raises(agent.PaidAuthError):
        await agent.run("hola", options, query_fn=fake)


async def test_allow_paid_is_explicit(options, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    fake = script([], PLAN_OCT, api_key_source="ANTHROPIC_API_KEY")
    rec = await agent.run("hola", options, query_fn=fake, allow_paid=True)
    assert rec.structured == PLAN_OCT


def test_system_prompt_mentions_method_and_notes():
    p = agent.system_prompt("2026-11-12")
    assert "2026-11-12" in p and "calc" in p and "verificacion" in p


def test_prompt_versions_keep_v1_reproducible():
    v1, v2 = agent.system_prompt(version="v1"), agent.system_prompt(version="v2")
    assert "toda suma o diferencia con la herramienta calc" in v1 and "5. Antes de" not in v1
    assert "5. Antes de entregar" in v2 and "céntimos" in v2
    assert agent.build_options(prompt="v1").system_prompt == v1
