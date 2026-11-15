from __future__ import annotations

from pathlib import Path

import pytest

from finance_agent import pos_server, sandbox


def test_rejects_missing_dirs():
    with pytest.raises(sandbox.UnsafeEnvironment, match="POS_DATA_DIR"):
        sandbox.check({"POS_CONFIG_DIR": str(sandbox.PROJECT_ROOT / "var" / "x")})


@pytest.mark.parametrize("real", sandbox.REAL_DIRS)
def test_rejects_real_personal_os_dirs(real):
    env = {"POS_DATA_DIR": str(real), "POS_CONFIG_DIR": str(sandbox.PROJECT_ROOT / "var" / "c")}
    with pytest.raises(sandbox.UnsafeEnvironment, match="datos reales"):
        sandbox.check(env)


def test_rejects_parent_of_real_dirs():
    env = {"POS_DATA_DIR": str(Path.home()), "POS_CONFIG_DIR": str(Path.home())}
    with pytest.raises(sandbox.UnsafeEnvironment):
        sandbox.check(env)


def test_rejects_dirs_outside_project():
    env = {"POS_DATA_DIR": "/tmp/otra", "POS_CONFIG_DIR": "/tmp/otra"}
    with pytest.raises(sandbox.UnsafeEnvironment, match="fuera del sandbox"):
        sandbox.check(env)


def test_rejects_secrets(tmp_path):
    env = sandbox.env_for(tmp_path)
    env["POS_SECRET_ENABLEBANKING"] = "x"
    with pytest.raises(sandbox.UnsafeEnvironment, match="secretos"):
        sandbox.check(env)


def test_env_for_strips_secrets(tmp_path, monkeypatch):
    monkeypatch.setenv("POS_SECRET_FOO", "x")
    env = sandbox.env_for(tmp_path)
    assert "POS_SECRET_FOO" not in env
    assert env["POS_DATA_DIR"] == str(tmp_path / "data")


def test_prepare_never_wipes_a_foreign_directory(tmp_path):
    (tmp_path / "algo-importante.txt").write_text("no borrar")
    with pytest.raises(sandbox.UnsafeEnvironment, match="no se borra"):
        sandbox.prepare(tmp_path, fresh=True)
    assert (tmp_path / "algo-importante.txt").exists()


def test_prepare_rebuilds_own_sandbox(tmp_path):
    root = tmp_path / "s"
    sandbox.prepare(root, fresh=True)
    (root / "data" / "viejo").write_text("x")
    sandbox.prepare(root, fresh=True)
    assert not (root / "data" / "viejo").exists()
    assert (root / "config" / "config.toml").exists()


def test_mcp_launcher_refuses_unsafe_env(monkeypatch):
    monkeypatch.delenv("POS_DATA_DIR")
    with pytest.raises(sandbox.UnsafeEnvironment):
        pos_server.build()
