"""Bundled examples, user data folder overrides, `hydromcp init` and the CLI."""

import yaml

from hydromcp import config
from hydromcp.cli import init_data_folder, main
from hydromcp.connectors.tagmap import load_tagmap
from hydromcp.core.library import Library


def test_examples_bundled():
    assert config.sample_data_path().is_file()
    lib = Library(root=config.default_data_dir() / "does-not-exist")
    assert "ULSD-1" in [u.id for u in lib.units()]
    assert lib.source("unit", "ULSD-1") == "example"
    assert lib.errors == []


def test_examples_can_be_hidden(tmp_path):
    lib = Library(root=tmp_path, include_examples=False)
    assert lib.catalysts() == [] and lib.units() == []


def test_init_templates_load_as_empty(tmp_path):
    res = init_data_folder(tmp_path / "mydata")
    folder = res["folder"]
    for rel in ("README.md", "catalysts/my_catalysts.yaml", "units/my_unit.yaml",
                "tagmaps/my_tagmap.yaml", "equations/README.md", "equations/my_equations.yaml",
                "proposals/README.md"):
        assert (folder / rel).is_file(), rel
    assert (folder / "output").is_dir()
    lib = Library(root=folder, include_examples=False)
    assert lib.catalysts() == [] and lib.units() == [] and lib.errors == []
    # running again keeps the user's files
    again = init_data_folder(folder)
    assert again["created"] == [] and len(again["skipped"]) == len(res["created"])


def test_init_with_examples_and_user_override(tmp_path):
    folder = init_data_folder(tmp_path / "d", with_examples=True)["folder"]
    assert (folder / "units/example_ulsd.yaml").is_file()
    assert (folder / "sample/synthetic_ulsd.csv").is_file()
    # edit a copied example: the user's version wins over the bundled one
    path = folder / "catalysts/example_catalysts.yaml"
    doc = yaml.safe_load(path.read_text())
    for c in doc["catalysts"]:
        if c["id"] == "CAT-COMO-REF":
            c["deactivation_rate_f_per_month"] = 9.9
    path.write_text(yaml.safe_dump(doc))
    lib = Library(root=folder)
    assert lib.catalyst("CAT-COMO-REF").deactivation_rate_f_per_month == 9.9
    assert lib.source("catalyst", "CAT-COMO-REF") == "user"


def test_saves_go_to_user_folder(tmp_path):
    from hydromcp.core.schemas import Catalyst

    lib = Library(root=tmp_path)
    lib.add_catalyst(Catalyst(id="NEW-1", function="hds", density_sock_lb_ft3=45))
    assert (tmp_path / "catalysts/user_catalysts.yaml").is_file()
    assert not (config.examples_dir() / "catalysts/user_catalysts.yaml").exists()
    assert Library(root=tmp_path).source("catalyst", "NEW-1") == "user"


def test_tagmap_falls_back_to_examples():
    assert any(m.name == "feed_rate_bpd" for m in load_tagmap("example"))


def test_cli_init_and_paths(tmp_path, capsys):
    assert main(["init", str(tmp_path / "cli")]) == 0
    out = capsys.readouterr().out
    assert "units/my_unit.yaml" in out and '"command": "uvx"' in out
    assert main(["paths"]) == 0
    assert "bundled examples" in capsys.readouterr().out


def test_sample_dataset_tool(call):
    s = call("analysis_load_sample_dataset", dataset_id="sample_tool")
    assert s["rows"] == 2520 and "feed_rate_bpd" in s["columns"]
