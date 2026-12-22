# Proposals

Catalyst-system proposals for your units, one YAML file each. The
`proposals_create_proposal` tool writes files here; you can also write them by hand:

```yaml
proposal:
  id: PROP-1
  name: Stacked CoMo / NiMo
  unit_id: MY-UNIT
  beds:                      # flow order
    - reactor_id: R-1
      bed_name: bed1
      layers:                # top to bottom; one of depth_ft, volume_ft3, mass_lb, bed_fraction
        - {catalyst_id: MY-COMO-1, loading_method: dense, depth_ft: 16.0}
    - reactor_id: R-1
      bed_name: bed2
      layers:
        - {catalyst_id: MY-NIMO-1, loading_method: dense, bed_fraction: 0.95}
```
