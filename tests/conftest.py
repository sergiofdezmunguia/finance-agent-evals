from __future__ import annotations

import importlib.util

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


@pytest.fixture(scope="session")
def synthetic_v2_root(tmp_path_factory):
    root = tmp_path_factory.mktemp("synthetic-v2")
    synthetic.build(root, "v2")
    return root


# Personal OS es una dependencia local (no está en PyPI). Sin él (p. ej. en la CI pública) se
# saltan los tests que construyen la base o hablan con su servidor MCP; los correctores, la
# verdad y el arnés con el SDK simulado se prueban igual.
HAS_POS = importlib.util.find_spec("personal_os") is not None
POS_FIXTURES = {"synthetic_root", "synthetic_v2_root", "pos_env", "call", "call_v2"}


def pytest_collection_modifyitems(config, items):
    skip = pytest.mark.skip(reason="requiere Personal OS (dependencia local)")
    for item in items:
        needs = POS_FIXTURES & set(getattr(item, "fixturenames", ())) or item.get_closest_marker(
            "pos"
        )
        if needs:
            item.add_marker(pytest.mark.pos)
            if not HAS_POS:
                item.add_marker(skip)
