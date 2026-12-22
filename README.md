# HydroprocessingMCP: Hydroprocessing MCP Server

<!-- mcp-name: io.github.solb0039/hydromcp -->

**Hydroprocessing MCP server** for refinery hydrotreating and hydrocracking engineering. It lets
AI assistants and agents analyze unit data, plan catalyst loadings, forecast catalyst
deactivation and compare catalyst systems.

It covers hydrotreaters (naphtha, kerosene, ULSD, VGO/FCC pretreat) and hydrocrackers, and is
built with [FastMCP](https://gofastmcp.com); everything also works as a plain Python library. Its layout follows [ChemMCP](https://github.com/OSU-NLP-Group/ChemMCP): tools
are grouped by domain, each one is usable from an LLM client or from Python, and
[RDKit](https://github.com/rdkit/rdkit) backs the molecule tools.

| Section | Namespace | What it does |
|---|---|---|
| 1. Historical analysis | `analysis_*` | Load time-series data from CSV/Excel/Parquet, SQL or PI Web API. Map tags, clean data, detect steady state, and apply hydroprocessing equations over a whole dataset. You can add your own equations or override the built-in ones. |
| 2. Reactor loading | `loading_*` | Vessel and head geometry; layer-by-layer loading plans (depth, volume, mass, sock vs dense, outage, bottom-head fill); order quantities and package counts; Ergun ΔP screening. |
| 3. Forecasting | `forecast_*` | Fit deactivation of normalized WABT (linear, quadratic, piecewise or exponential) and predict end of run with an uncertainty band. Forecast variables and yields (Holt, ARIMA, linear). Run what-if scenarios. |
| 4. Proposals | `proposals_*` | Catalyst library with performance values. Define catalyst systems (type, quantity and location per bed and layer) and calibrate a kinetic model on the existing unit. Predict SOR WABT, product S/N/aromatics, H₂ consumption, yields and cycle length, then compare and rank proposals. |
| Chemistry | `chemistry_*` | RDKit tools for model compounds (DBT, 4,6-DMDBT, quinoline, carbazole and others): properties, S/N wt%, H₂ stoichiometry for HDS/HDN/HDA pathways, and reaction balance checks. |

The server has 54 tools and three resources (`hydromcp://equations`, `hydromcp://catalysts`,
`hydromcp://units`). DataFrames and fitted models stay on the server, and tools pass
`dataset_id`, `model_id` and `calibration_id` references, so results sent to the LLM stay small.

## Install

The quickest way is [uv](https://docs.astral.sh/uv/), which downloads and runs the server in
one step (Python 3.11 or newer):

```bash
uvx hydromcp --version        # check it runs
uvx hydromcp init             # create your data folder at ~/.hydromcp with starter templates
```

Or install it into an environment with `pip install hydromcp`, which gives the same `hydromcp`
command. The bundled examples (an example ULSD unit, generic catalysts, two proposals and a
synthetic historian dataset) work straight away, so you can try everything before adding your
own data.

### Connect an MCP client

The server speaks standard MCP over stdio, so it works with any MCP-compatible client or
agent framework. Configure the client to launch `uvx hydromcp`. Most desktop clients accept
a JSON entry in this common `mcpServers` format (the config file's name and location depend
on the client):

```json
{
  "mcpServers": {
    "hydromcp": {
      "command": "uvx",
      "args": ["hydromcp"],
      "env": { "PI_WEB_API_URL": "https://your-pi-server/piwebapi", "PI_DATA_SERVER": "PISRV01" }
    }
  }
}
```

The `env` block is optional; add only the settings you need (see below). For clients that
connect over HTTP instead of launching a process, run `uvx hydromcp --http` (streamable HTTP on
127.0.0.1:8000; `--host` and `--port` change it).

### Your data folder

Your catalysts, units, proposals, tag maps and equations live in a data folder that you own:
`~/.hydromcp` by default, or any folder named by `HYDROMCP_DATA_DIR`. `hydromcp init [FOLDER]`
creates it with commented templates (`my_catalysts.yaml`, `my_unit.yaml`, `my_tagmap.yaml`,
`my_equations.yaml`) and a README describing each file. Add `--with-examples` to also copy the
complete examples as a starting point. Existing files are never overwritten unless you pass
`--force`.

The server reads the bundled examples first and your folder second, so an entry of yours with
the same `id` as an example replaces it. Everything saved through the tools goes to your folder.
Once your own data is in place, set `HYDROMCP_LOAD_EXAMPLES=false` to hide the examples.
`hydromcp paths` shows which folders are in use.

### Development setup

```bash
git clone https://github.com/solb0039/HydroprocessingMCP.git
cd HydroprocessingMCP
uv sync
uv run pytest                 # 46 tests
uv run hydromcp               # run the server from the source tree
uv run fastmcp dev src/hydromcp/server.py   # MCP inspector
uv run python scripts/generate_sample_data.py   # rebuild the bundled sample dataset
```

> Intel macOS: newer RDKit releases ship no Intel-Mac builds, so the package caps RDKit at
> the last release that does on that platform. Other platforms get the latest RDKit.

### Configuration (environment variables)

| Variable | Purpose |
|---|---|
| `HYDROMCP_DATA_DIR` | Your data folder with `catalysts/ units/ proposals/ equations/ tagmaps/` (default `~/.hydromcp`) |
| `HYDROMCP_LOAD_EXAMPLES` | Set to `false` to hide the bundled example catalysts, unit and proposals |
| `HYDROMCP_OUTPUT_DIR` | Export folder (default `<data>/output`) |
| `HYDROMCP_SQL_<ALIAS>` | SQLAlchemy URL for a named connection, e.g. `HYDROMCP_SQL_LIMS=mssql+pyodbc://...`. Tools refer to it as `connection="lims"`, so credentials never pass through the chat. |
| `PI_WEB_API_URL`, `PI_DATA_SERVER` | PI Web API base URL and default Data Archive |
| `PI_WEB_API_USER` / `PI_WEB_API_PASSWORD` or `PI_WEB_API_TOKEN` | Basic or bearer auth |
| `PI_WEB_API_VERIFY_SSL` | Set to `false` to skip TLS verification (for internal CAs) |

SQL access is read-only: only single `SELECT`/`WITH` statements are accepted. Install drivers
with `pip install "hydromcp[sql]"` (or `uv sync --extra sql` in a source checkout).

## Units

Field units are used throughout: °F, psia (gauge inputs end in `_psig`), BPD, SCF/bbl at
60 °F and 1 atm, wppm, lb, ft, lb/ft³. `hydromcp.core.units` has pint-based `convert()` plus
helpers (`psig_to_psia`, `f_to_k`, `api_to_sg`, …).

## Typical workflow (example requests to your AI assistant)

1. "Load the sample dataset." (`analysis_load_sample_dataset` loads the bundled synthetic
   ULSD data with the example tag map; for your own data, give a file path and tag map.)
2. "Compute bed WABTs, then the catalyst-weighted reactor WABT, LHSV, H₂ partial pressure,
   H₂ consumption and normalized WABT (reference: 12,000 wppm feed S, 8 wppm product,
   900 psia, LHSV 1.8). Then add catalyst age."
3. "Fit the deactivation trend and tell me when we hit the 760 °F EOR."
4. "Calibrate ULSD-1 on the last 60 days, then compare `ULSD-1:current`, `PROP-COMO-HA`
   and `PROP-STACKED` at 8 wppm product sulfur."
5. "What if feed rate goes to 40,000 BPD?"

The same functions work as a library:

```python
from hydromcp.core.library import get_library
from hydromcp.proposals.predict import calibrate, predict
lib = get_library(); unit = lib.unit("ULSD-1")
cal = calibrate(unit, lib.proposal("ULSD-1:current"), unit.design_basis)
predict(lib.proposal("PROP-COMO-HA"), cal, unit.design_basis, product_sulfur_target_wppm=8)
```

## Data files

All data files are YAML (JSON also works) and are validated by the Pydantic models in
`src/hydromcp/core/schemas.py`. The folders below sit inside your data folder; the bundled
examples, in `src/hydromcp/examples/`, use the same layout.

- **`catalysts/*.yaml`**: `Catalyst` entries. Each has a function (inert, grading, hdm,
  hds, hdn, hck, …), shape and size, sock and dense loaded densities, void fractions,
  **RVA per reaction** (hds/hdn/hda/hck), activation energy, reaction order, H₂PP exponent,
  deactivation rate (°F/month), H₂ consumption factor, max temperature, hydrocracking yield
  selectivity, package size and cost. The examples are generic and illustrative; replace
  them with your vendor data.
- **`units/*.yaml`**: a `ProcessUnit` with its reactors (ID, head type) and beds
  (straight-side height, bottom-head fill, internals area, minimum outage), plus
  `current_loading`, `design_basis`, max WABT and the product sulfur spec.
- **`proposals/*.yaml`**: a `Proposal`, i.e. a catalyst system. Beds are listed in flow
  order and layers top to bottom. Each layer has a `catalyst_id`, a `loading_method`
  (sock or dense) and exactly one of `depth_ft`, `volume_ft3`, `mass_lb` or `bed_fraction`.
  Layers are stacked from the bed support upward. Material below the bottom tangent line
  fills the head using the head's real shape.
- **`tagmaps/*.yaml`**: maps raw tags to canonical names, with optional unit, scale and offset.
- **`equations/`**: your equations. See [the equations guide](https://github.com/solb0039/HydroprocessingMCP/blob/main/src/hydromcp/templates/equations/README.md).

## Built-in equations

Each can be replaced by a user equation with the same name:

- **Temperature:** `wabt_bed`, `wabt_bed_multipoint`, `wabt_reactor`, `bed_temperature_rise`
- **Space velocity:** `lhsv`, `whsv`
- **Hydrogen:** `treat_gas_ratio`, `h2_partial_pressure`, `h2_consumption`
- **Kinetics:** `removal_pct`, `apparent_rate_constant`, `normalized_wabt`,
  `required_temperature_change`
- **Catalyst:** `catalyst_life`
- **Balance:** `mass_balance_closure`, `liquid_yield`, `sulfur_removed_lb_day`
- **Properties:** `api_gravity`, `specific_gravity`, `cetane_index_d4737`
- **Hydraulics:** `pressure_drop_normalized`

## Model basis and limitations (Section 4)

- **Kinetics:** the model runs layer-by-layer plug flow. HDS uses nth-order kinetics
  (default n = 1.5); HDN, HDA and HCK use first order. Rate constants follow Arrhenius, with
  an H₂PP power-law term:
  `k = k_ref · RVA · exp[−Ea/R (1/T − 1/T_ref)] · (PH₂/PH₂,ref)^α`. Every layer is solved at
  its own LHSV. Per-bed temperature offsets from WABT are optional.
- **Calibration:** `k_ref` is fitted to the unit's own measured performance with its existing
  loading. Catalyst age is corrected back to a fresh-catalyst basis. RVAs therefore need to
  be relative to the same reference catalyst.
- **Deactivation:** each catalyst's °F/month rate is treated as an effective temperature
  loss. The cycle is simulated month by month until the required WABT reaches the max WABT,
  so mixed systems age realistically.
- **H₂ and yields:** H₂ consumption is stoichiometric (S, N, aromatics saturated,
  hydrocracking conversion) times the catalyst H₂ factors. Default mol-H₂ ratios can be
  overridden (for example from `chemistry_h2_for_feed`). Yields are wt% of feed: H₂S, NH₃,
  hydrocracked cuts from the catalyst selectivities, and treated liquid. The mass balance
  closes to 100 + H₂ wt%.
- **Simplifications:** the model has no explicit H₂S or nitrogen inhibition, no
  aromatics-equilibrium limit, no heat balance (WABT is an input or is solved for), and no
  trickle-flow wetting or hydrodynamics. The Ergun ΔP is a clean-bed screening index.
  Any of these can be added as user equations or by extending `proposals/kinetics.py`.

## Layout

```
src/hydromcp/
  cli.py               `hydromcp` command: run the server, init, paths
  server.py            root FastMCP server; mounts the five namespaces
  core/                equation registry, units, schemas, library (YAML), session store
  connectors/          files, sql, pi (PI Web API), tagmap
  analysis/            built-in equations, time-series operations
  loading/             geometry, loading plans, hydraulics
  forecast/            deactivation/EOR, time-series forecasts, what-if
  proposals/           kinetic model, calibration, prediction, comparison
  chemistry/           RDKit molecule utilities, model compounds, stoichiometry
  tools/               MCP tool wrappers, one sub-server per section
  examples/            bundled example catalysts, unit, proposals, tag map, sample dataset
  templates/           starter files copied by `hydromcp init`
scripts/generate_sample_data.py   synthetic ULSD historian export, generated from the model
tests/                 unit tests plus an end-to-end MCP workflow test
```

## License

MIT. See [LICENSE](https://github.com/solb0039/HydroprocessingMCP/blob/main/LICENSE).
