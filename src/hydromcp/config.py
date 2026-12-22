"""Runtime configuration, read from environment variables.

HYDROMCP_DATA_DIR       Your data folder: catalysts/, units/, proposals/, equations/, tagmaps/
                        (default: ~/.hydromcp). Create one with `hydromcp init`.
HYDROMCP_LOAD_EXAMPLES  "false" to hide the bundled example catalysts, unit and proposals
                        (default true). Your own files override examples with the same id.
HYDROMCP_OUTPUT_DIR     Where exports are written (default: <data dir>/output)
PI_WEB_API_URL          e.g. https://piserver/piwebapi
PI_WEB_API_USER / PI_WEB_API_PASSWORD   Basic auth credentials (optional)
PI_WEB_API_TOKEN        Bearer token (optional, alternative to basic auth)
PI_WEB_API_VERIFY_SSL   "false" to disable TLS verification (default true)
PI_DATA_SERVER          Default PI Data Archive name used to resolve bare tag names
HYDROMCP_SQL_<ALIAS>    SQLAlchemy URL for a named SQL connection, e.g. HYDROMCP_SQL_LIMS
"""

from __future__ import annotations

import os
from pathlib import Path

_PACKAGE = Path(__file__).resolve().parent


def examples_dir() -> Path:
    """Read-only example data shipped inside the package."""
    return _PACKAGE / "examples"


def templates_dir() -> Path:
    """Starter files copied by `hydromcp init`."""
    return _PACKAGE / "templates"


def sample_data_path() -> Path:
    return examples_dir() / "sample" / "synthetic_ulsd.csv"


def default_data_dir() -> Path:
    return Path.home() / ".hydromcp"


def data_dir() -> Path:
    """The user's data folder. Not created here; writers create subfolders as needed."""
    env = os.environ.get("HYDROMCP_DATA_DIR")
    return Path(env).expanduser().resolve() if env else default_data_dir()


def load_examples() -> bool:
    return os.environ.get("HYDROMCP_LOAD_EXAMPLES", "true").strip().lower() not in (
        "false", "0", "no", "off")


def output_dir() -> Path:
    env = os.environ.get("HYDROMCP_OUTPUT_DIR")
    path = Path(env).expanduser().resolve() if env else data_dir() / "output"
    path.mkdir(parents=True, exist_ok=True)
    return path


def sql_url(alias_or_url: str) -> str:
    """Resolve a named connection (HYDROMCP_SQL_<ALIAS>) or pass a URL through."""
    if "://" in alias_or_url:
        return alias_or_url
    key = f"HYDROMCP_SQL_{alias_or_url.upper()}"
    url = os.environ.get(key)
    if not url:
        raise ValueError(f"No SQL connection named '{alias_or_url}'. Set environment variable {key}.")
    return url


def pi_settings() -> dict:
    return {
        "base_url": os.environ.get("PI_WEB_API_URL", "").rstrip("/"),
        "user": os.environ.get("PI_WEB_API_USER"),
        "password": os.environ.get("PI_WEB_API_PASSWORD"),
        "token": os.environ.get("PI_WEB_API_TOKEN"),
        "verify": os.environ.get("PI_WEB_API_VERIFY_SSL", "true").lower() != "false",
        "data_server": os.environ.get("PI_DATA_SERVER"),
    }
