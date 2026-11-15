"""Aislamiento: Personal OS SIEMPRE contra la base sintética de este proyecto.

Personal OS lee `POS_DATA_DIR` / `POS_CONFIG_DIR`; si faltan, usa los datos reales del usuario
(`~/.local/share/personal-os`, `~/.config/personal-os`). Este módulo construye un entorno que
apunta a `var/` del proyecto y se niega a seguir si algo apunta fuera.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = PROJECT_ROOT / "var" / "synthetic"
REAL_DIRS = (
    Path.home() / ".local" / "share" / "personal-os",
    Path.home() / ".config" / "personal-os",
)
MARKER = ".finance-agent-sandbox"
CONFIG = """# Configuración de la base SINTÉTICA de finance-agent (datos inventados).
timezone = "Europe/Madrid"
"""


class UnsafeEnvironment(RuntimeError):
    """El entorno podría tocar datos reales de Personal OS."""


def _inside(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def check(env: dict[str, str] | os._Environ[str]) -> None:
    """Falla si POS_DATA_DIR/POS_CONFIG_DIR faltan, apuntan a los datos reales o salen de
    `var/` del proyecto (o del directorio temporal de los tests)."""
    allowed = [
        PROJECT_ROOT / "var",
        Path(env.get("FINANCE_AGENT_SANDBOX_ROOT", PROJECT_ROOT / "var")),
    ]
    for key in ("POS_DATA_DIR", "POS_CONFIG_DIR"):
        value = env.get(key)
        if not value:
            raise UnsafeEnvironment(f"Falta {key}: Personal OS usaría los datos reales")
        path = Path(value)
        if any(_inside(path, real) or _inside(real, path) for real in REAL_DIRS):
            raise UnsafeEnvironment(f"{key} apunta a datos reales de Personal OS: {path}")
        if not any(_inside(path, a) for a in allowed):
            raise UnsafeEnvironment(f"{key} fuera del sandbox del proyecto: {path}")
    if any(k.startswith("POS_SECRET_") for k in env):
        raise UnsafeEnvironment("Hay secretos POS_SECRET_* en el entorno")


def env_for(root: Path = DEFAULT_ROOT) -> dict[str, str]:
    """Entorno del proceso actual, sin secretos de Personal OS y apuntando a `root`."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("POS_SECRET_")}
    env["POS_DATA_DIR"] = str(root / "data")
    env["POS_CONFIG_DIR"] = str(root / "config")
    if not _inside(root, PROJECT_ROOT / "var"):
        env["FINANCE_AGENT_SANDBOX_ROOT"] = str(root)  # p. ej. tmp_path de pytest
    check(env)
    return env


def prepare(root: Path = DEFAULT_ROOT, *, fresh: bool = False) -> dict[str, str]:
    """Crea los directorios y la config sintética. `fresh` borra la base anterior (solo
    dentro del sandbox: `env_for` ya lo ha comprobado)."""
    env = env_for(root)
    marker = root / MARKER
    if fresh and root.exists():
        if any(root.iterdir()) and not marker.exists():
            raise UnsafeEnvironment(
                f"{root} no está vacío y no es un sandbox de finance-agent: no se borra"
            )
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    marker.write_text("Base sintética de finance-agent (datos inventados).\n", encoding="utf-8")
    Path(env["POS_DATA_DIR"]).mkdir(parents=True, exist_ok=True)
    cfg = Path(env["POS_CONFIG_DIR"])
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "config.toml").write_text(CONFIG, encoding="utf-8")
    return env
