from __future__ import annotations

import pytest

from finance_agent import sandbox, synthetic


@pytest.fixture(autouse=True)
def _no_real_data(monkeypatch, tmp_path):
    """Ningún test puede caer en los datos reales de Personal OS ni en una API de pago."""
    monkeypatch.setenv("POS_DATA_DIR", str(tmp_path / "unused-data"))
    monkeypatch.setenv("POS_CONFIG_DIR", str(tmp_path / "unused-config"))
    for key in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture(scope="session")
def synthetic_root(tmp_path_factory):
    root = tmp_path_factory.mktemp("synthetic")
    synthetic.build(root)
    return root


@pytest.fixture
def pos_env(synthetic_root, monkeypatch):
    env = sandbox.env_for(synthetic_root)
    for k in ("POS_DATA_DIR", "POS_CONFIG_DIR", "FINANCE_AGENT_SANDBOX_ROOT"):
        monkeypatch.setenv(k, env[k])
    return env
