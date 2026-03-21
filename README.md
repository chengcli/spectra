# venus_atm_1d

A 1D Venus reference-column workflow that:
- builds a fixed Venus temperature-pressure profile,
- downloads CO2 line data from HITRAN through HAPI,
- downloads CO2-CO2 CIA data from HITRAN,
- computes spectral opacity on a `1 cm^-1` grid,
- runs `pydisort` for SW and LW fluxes,
- writes NetCDF output.

## Quick Start

```bash
PYTHONPATH=src python -m pytest
PYTHONPATH=src python -m venus_atm_1d.cli run
```

## Notes

- The current implementation is a fixed-profile diagnostic RT workflow, not an iterated radiative-equilibrium solver.
- The default spectral spacing is `1 cm^-1` in both SW and LW.
- `pydisort`, `torch`, and `hapi` must already be available in the runtime environment.
- Default output path: `output/venus_reference.nc` inside the project root.
- Default HITRAN cache path: `data/hitran_cache` inside the project root.
- The line-opacity stage uses 6 worker processes by default on this machine.
