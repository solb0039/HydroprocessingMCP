"""File-backed library of catalysts, process units and proposals (YAML or JSON).

Two folders are read, in order, with later entries overriding earlier ones by id:

  1. the bundled examples (hydromcp/examples), unless HYDROMCP_LOAD_EXAMPLES=false
  2. your data folder (HYDROMCP_DATA_DIR, default ~/.hydromcp)

  catalysts/*.yaml   -> {catalysts: [Catalyst, ...]}
  units/*.yaml       -> {unit: ProcessUnit}  (or a bare ProcessUnit mapping)
  proposals/*.yaml   -> {proposal: Proposal}

Anything saved through the tools is written to your data folder, never to the examples.
Files that are empty or fully commented out (such as fresh templates) are skipped.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from hydromcp import config
from hydromcp.core.schemas import Catalyst, ProcessUnit, Proposal


def _read(path: Path):
    text = path.read_text()
    return json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)


def _files(folder: Path):
    if not folder.is_dir():
        return []
    return sorted([*folder.glob("*.yaml"), *folder.glob("*.yml"), *folder.glob("*.json")])


class Library:
    def __init__(self, root: Path | None = None, include_examples: bool | None = None) -> None:
        self.root = root
        self.include_examples = config.load_examples() if include_examples is None else include_examples
        self._catalysts: dict[str, Catalyst] = {}
        self._units: dict[str, ProcessUnit] = {}
        self._proposals: dict[str, Proposal] = {}
        self.sources: dict[str, str] = {}  # "catalyst:<id>" etc. -> "example" | "user"
        self.errors: list[str] = []
        self.reload()

    @property
    def base(self) -> Path:
        """Your data folder: read last and where every save goes."""
        return self.root or config.data_dir()

    def folders(self) -> list[tuple[str, Path]]:
        out = [("example", config.examples_dir())] if self.include_examples else []
        return out + [("user", self.base)]

    # -- loading -----------------------------------------------------------
    def reload(self) -> None:
        self._catalysts.clear()
        self._units.clear()
        self._proposals.clear()
        self.sources.clear()
        self.errors = []
        for origin, root in self.folders():
            self._load_folder(origin, root)

    def _load_folder(self, origin: str, root: Path) -> None:
        def entries(sub):
            for path in _files(root / sub):
                try:
                    doc = _read(path)
                except Exception as exc:
                    self.errors.append(f"{origin}:{path.name}: {exc}")
                    continue
                if doc:
                    yield path, doc

        for path, doc in entries("catalysts"):
            for item in doc.get("catalysts") or []:
                try:
                    cat = Catalyst.model_validate(item)
                except Exception as exc:
                    self.errors.append(f"{origin}:{path.name}: {exc}")
                    continue
                self._catalysts[cat.id] = cat
                self.sources[f"catalyst:{cat.id}"] = origin
        for path, doc in entries("units"):
            try:
                unit = ProcessUnit.model_validate(doc.get("unit", doc))
            except Exception as exc:
                self.errors.append(f"{origin}:{path.name}: {exc}")
                continue
            self._units[unit.id] = unit
            self.sources[f"unit:{unit.id}"] = origin
        for path, doc in entries("proposals"):
            try:
                prop = Proposal.model_validate(doc.get("proposal", doc))
            except Exception as exc:
                self.errors.append(f"{origin}:{path.name}: {exc}")
                continue
            self._proposals[prop.id] = prop
            self.sources[f"proposal:{prop.id}"] = origin

    def source(self, kind: str, item_id: str) -> str | None:
        return self.sources.get(f"{kind}:{item_id}")

    # -- catalysts -----------------------------------------------------------
    def catalysts(self) -> list[Catalyst]:
        return list(self._catalysts.values())

    def catalyst(self, cid: str) -> Catalyst:
        try:
            return self._catalysts[cid]
        except KeyError:
            raise KeyError(f"Unknown catalyst '{cid}'. Library: {sorted(self._catalysts)}") from None

    def add_catalyst(self, cat: Catalyst, persist: bool = True,
                     filename: str = "user_catalysts.yaml") -> None:
        self._catalysts[cat.id] = cat
        self.sources[f"catalyst:{cat.id}"] = "user"
        if persist:
            path = self.base / "catalysts" / filename
            doc = (_read(path) if path.exists() else None) or {"catalysts": []}
            items = [c for c in doc.get("catalysts", []) if c.get("id") != cat.id]
            items.append(cat.model_dump(exclude_none=True))
            doc["catalysts"] = items
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(yaml.safe_dump(doc, sort_keys=False))

    # -- units -----------------------------------------------------------
    def units(self) -> list[ProcessUnit]:
        return list(self._units.values())

    def unit(self, uid: str) -> ProcessUnit:
        try:
            return self._units[uid]
        except KeyError:
            raise KeyError(f"Unknown unit '{uid}'. Library: {sorted(self._units)}") from None

    def add_unit(self, unit: ProcessUnit, persist: bool = True) -> None:
        self._units[unit.id] = unit
        self.sources[f"unit:{unit.id}"] = "user"
        if persist:
            path = self.base / "units" / f"{unit.id}.yaml"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(yaml.safe_dump({"unit": unit.model_dump(exclude_none=True)},
                                           sort_keys=False))

    # -- proposals -----------------------------------------------------------
    def proposals(self, unit_id: str | None = None) -> list[Proposal]:
        return [p for p in self._proposals.values() if unit_id is None or p.unit_id == unit_id]

    def proposal(self, pid: str) -> Proposal:
        if pid in self._proposals:
            return self._proposals[pid]
        # allow "current" loading of a unit as "<unit_id>:current"
        if pid.endswith(":current"):
            unit = self.unit(pid.split(":")[0])
            if unit.current_loading is None:
                raise KeyError(f"Unit '{unit.id}' has no current_loading defined.")
            return unit.current_loading
        raise KeyError(f"Unknown proposal '{pid}'. Library: {sorted(self._proposals)}")

    def add_proposal(self, prop: Proposal, persist: bool = True) -> None:
        self._proposals[prop.id] = prop
        self.sources[f"proposal:{prop.id}"] = "user"
        if persist:
            path = self.base / "proposals" / f"{prop.id}.yaml"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(yaml.safe_dump({"proposal": prop.model_dump(exclude_none=True)},
                                           sort_keys=False))


_LIBRARY: Library | None = None


def get_library() -> Library:
    global _LIBRARY
    if _LIBRARY is None:
        _LIBRARY = Library()
    return _LIBRARY


def set_library(lib: Library) -> None:
    global _LIBRARY
    _LIBRARY = lib
