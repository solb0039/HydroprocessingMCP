# HydroprocessingMCP data folder

This folder holds your own data. The server reads it after the bundled examples, so an
entry here with the same `id` as an example replaces it. Everything saved through the
tools (catalysts, units, proposals, equations, exports) is written here.

| Folder | What goes in it |
|---|---|
| `catalysts/` | Catalyst and inert/grading material definitions with performance values |
| `units/` | One file per process unit: reactors, beds, current loading, design basis |
| `proposals/` | Catalyst-system proposals (written by the `proposals_create_proposal` tool, or by hand) |
| `tagmaps/` | Maps from historian/LIMS tag names to the names the equations use |
| `equations/` | Your own equations, which can override the built-in ones |
| `output/` | Exported datasets (created when first used) |

The `my_*.yaml` files are starting points. They load as empty until you uncomment or
fill them in. Copy the bundled examples for complete, working versions:

    hydromcp init <this folder> --with-examples

To hide the bundled examples once your own data is in place, set
`HYDROMCP_LOAD_EXAMPLES=false` in your MCP client configuration.

Units throughout are US field units: degF, psia (psig where named), BPD, SCF/bbl, wppm,
lb, ft, lb/ft3.
