"""Command line entry point.

    hydromcp                      run the MCP server over stdio (what MCP clients launch)
    hydromcp --http [--port N]    run over streamable HTTP on 127.0.0.1
    hydromcp init [FOLDER]        create a data folder with starter templates
    hydromcp paths                show which folders the server uses
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from hydromcp import __version__, config


def init_data_folder(folder: Path, with_examples: bool = False, force: bool = False) -> dict:
    """Copy starter templates (and optionally the bundled examples) into folder.
    Existing files are kept unless force is True."""
    folder = folder.expanduser().resolve()
    created, skipped = [], []
    sources = [config.templates_dir()]
    if with_examples:
        sources.append(config.examples_dir())
    for src_root in sources:
        for src in sorted(src_root.rglob("*")):
            if not src.is_file() or src.name.startswith(".") or "__pycache__" in src.parts:
                continue
            dest = folder / src.relative_to(src_root)
            if dest.exists() and not force:
                skipped.append(dest)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            created.append(dest)
    (folder / "output").mkdir(parents=True, exist_ok=True)
    return {"folder": folder, "created": created, "skipped": skipped}


def _client_snippet(folder: Path) -> str:
    env = "" if folder == config.default_data_dir() else (
        f',\n      "env": {{"HYDROMCP_DATA_DIR": "{folder}"}}')
    return ('{\n  "mcpServers": {\n    "hydromcp": {\n      "command": "uvx",\n'
            f'      "args": ["hydromcp"]{env}\n    }}\n  }}\n}}')


def _cmd_init(args) -> int:
    folder = Path(args.folder) if args.folder else config.default_data_dir()
    res = init_data_folder(folder, args.with_examples, args.force)
    f = res["folder"]
    print(f"Data folder: {f}")
    for p in res["created"]:
        print(f"  created  {p.relative_to(f)}")
    for p in res["skipped"]:
        print(f"  kept     {p.relative_to(f)} (already exists; use --force to overwrite)")
    print("\nNext steps:")
    print("  1. Fill in units/my_unit.yaml and catalysts/my_catalysts.yaml "
          "(see README.md in the folder).")
    if f != config.default_data_dir():
        print(f"  2. Point the server at this folder with HYDROMCP_DATA_DIR={f}")
    print("\nMCP client configuration:\n" + _client_snippet(f))
    return 0


def _cmd_paths(_args) -> int:
    print(f"data folder (yours):  {config.data_dir()}"
          f"{'' if config.data_dir().exists() else '  (not created yet; run hydromcp init)'}")
    print(f"bundled examples:     {config.examples_dir()} "
          f"({'loaded' if config.load_examples() else 'hidden: HYDROMCP_LOAD_EXAMPLES=false'})")
    print(f"sample dataset:       {config.sample_data_path()}")
    print(f"exports:              {config.data_dir() / 'output'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="hydromcp", description="Hydroprocessing MCP server for refinery hydrotreating and "
                                     "hydrocracking engineering.")
    parser.add_argument("--version", action="version", version=f"hydromcp {__version__}")
    parser.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="HTTP port (default 8000)")
    sub = parser.add_subparsers(dest="command")
    p_init = sub.add_parser("init", help="create a data folder with starter templates")
    p_init.add_argument("folder", nargs="?", help=f"default {config.default_data_dir()}")
    p_init.add_argument("--with-examples", action="store_true",
                        help="also copy the example catalysts, unit, proposals and sample data")
    p_init.add_argument("--force", action="store_true", help="overwrite existing files")
    sub.add_parser("paths", help="show the folders the server uses")
    args = parser.parse_args(argv)

    if args.command == "init":
        return _cmd_init(args)
    if args.command == "paths":
        return _cmd_paths(args)

    from hydromcp.server import mcp

    if args.http:
        mcp.run(transport="http", host=args.host, port=args.port)
    else:
        mcp.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
