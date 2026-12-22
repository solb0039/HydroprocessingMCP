"""Keep server.json (MCP Registry listing) consistent with the package."""

import json
import re
from pathlib import Path

from hydromcp import __version__

ROOT = Path(__file__).resolve().parents[1]

SERVER = json.loads((ROOT / "server.json").read_text())


def test_versions_match_package():
    assert SERVER["version"] == __version__
    assert all(p["version"] == __version__ for p in SERVER["packages"])


def test_pypi_package_and_ownership_line():
    pkg = SERVER["packages"][0]
    assert pkg["registryType"] == "pypi" and pkg["identifier"] == "hydromcp"
    readme = (ROOT / "README.md").read_text()
    # the registry checks for "mcp-name: <name>" followed by whitespace, a tag or comment close
    assert re.search(rf"mcp-name: {re.escape(SERVER['name'])}(\s|-->|<)", readme)


def test_description_length():
    assert len(SERVER["description"]) <= 100
