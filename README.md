# venus_atm_1d

`venus_atm_1d` is a fixed-profile 1D Venus radiative-transfer workflow. It builds a reference Venus atmosphere, downloads CO2 spectroscopy from HITRAN, adds CO2-CO2 CIA, computes spectral opacity on a regular wavenumber grid, runs `pydisort` for SW and LW fluxes, and writes NetCDF output.

This is a diagnostic radiative-transfer tool. It does not yet iterate temperature to radiative equilibrium.

## Requirements

The code expects these packages to already be available in the runtime environment:
- `hapi`
- `pydisort`
- `torch`
- `numpy`
- `scipy`
- `xarray`
- `netCDF4`
- `matplotlib`

Run the test suite with:

```bash
PYTHONPATH=src python -m pytest
```

## Project Layout

- [src/venus_atm_1d](/Users/fstlab/Model/scix/workspace/venus_atm_1d/src/venus_atm_1d): package source
- [hitran](/Users/fstlab/Model/scix/workspace/venus_atm_1d/hitran): cached HITRAN line and CIA files
- [output](/Users/fstlab/Model/scix/workspace/venus_atm_1d/output): NetCDF outputs, progress files, and cached line-opacity files
- [tests](/Users/fstlab/Model/scix/workspace/venus_atm_1d/tests): automated tests

## Python API

The package exports these main entrypoints:

```python
from pathlib import Path

from venus_atm_1d import SpectralBandConfig, VenusRunConfig
from venus_atm_1d import build_reference_profile, compute_absorption_spectrum, run_reference_case
```

### Build the reference atmosphere

```python
from pathlib import Path

from venus_atm_1d import VenusRunConfig, build_reference_profile

config = VenusRunConfig(
    output_path=Path("output/venus_reference.nc"),
    hitran_cache_dir=Path("hitran"),
)
profile = build_reference_profile(config)

print(profile.temperature_level_k.shape)
print(profile.pressure_level_pa.shape)
```

### Run the full reference-column workflow

`run_reference_case(...)` performs the full workflow:
- build the Venus reference profile
- download or reuse HITRAN CO2 line data
- download or reuse HITRAN CO2-CO2 CIA data
- compute SW and LW opacity
- reuse or write cached line-opacity NetCDF files
- run `pydisort`
- write the final NetCDF dataset

```python
from pathlib import Path

from venus_atm_1d import SpectralBandConfig, VenusRunConfig, run_reference_case

config = VenusRunConfig(
    output_path=Path("output/venus_reference.nc"),
    hitran_cache_dir=Path("hitran"),
    sw_band=SpectralBandConfig("sw", 2000.0, 50000.0, 1.0),
    lw_band=SpectralBandConfig("lw", 20.0, 2500.0, 1.0),
    nlevel=121,
    top_altitude_m=120_000.0,
)

dataset = run_reference_case(config)
print(dataset)
```

Important defaults:
- default spectral resolution is `1 cm^-1`
- default line-opacity worker count is `6`
- cached line-opacity files are written into the same directory as `output_path`
- run progress is written to `output_path.with_suffix(".progress.json")`

### Compute absorption at one pressure-temperature state

`compute_absorption_spectrum(...)` computes line, CIA, and total molecular cross sections on a single spectral grid for one thermodynamic state. It also includes the corresponding state-dependent absorption coefficients. The HITRAN 2024 CIA files are interpreted as binary coefficients in `cm^5 molecule^-2`.

```python
from pathlib import Path

from venus_atm_1d import SpectralBandConfig, VenusRunConfig, compute_absorption_spectrum

band = SpectralBandConfig("single_state", 20.0, 2500.0, 1.0)
config = VenusRunConfig(
    output_path=Path("output/co2_absorption_300K_1bar.nc"),
    hitran_cache_dir=Path("hitran"),
    sw_band=band,
    lw_band=band,
)

spectrum = compute_absorption_spectrum(
    config=config,
    band=band,
    temperature_k=300.0,
    pressure_pa=1.0e5,
)

print(spectrum.kappa_total_cm1.shape)
```

The returned `AbsorptionSpectrum` contains:
- `wavenumber_cm1`
- `sigma_line_cm2_molecule`
- `sigma_cia_cm2_molecule`
- `sigma_total_cm2_molecule`
- `kappa_line_cm1`
- `kappa_cia_cm1`
- `kappa_total_cm1`
- `attenuation_line_m1`
- `attenuation_cia_m1`
- `attenuation_total_m1`
- `temperature_k`
- `pressure_pa`

## CLI Usage

The package provides a CLI through `python -m venus_atm_1d.cli`.

### Full RT run

```bash
PYTHONPATH=src python -m venus_atm_1d.cli run
```

Default paths:
- output NetCDF: `output/venus_reference.nc`
- progress JSON: `output/venus_reference.progress.json`
- HITRAN cache: `hitran/`

Example with a small spectral smoke test:

```bash
PYTHONPATH=src python -m venus_atm_1d.cli run \
  --output output/smoke.nc \
  --sw-min 2000 \
  --sw-max 2002 \
  --lw-min 20 \
  --lw-max 22 \
  --resolution 1 \
  --nlevel 5 \
  --top-altitude-m 4000
```

### Check run progress

```bash
PYTHONPATH=src python -m venus_atm_1d.cli status \
  --progress output/venus_reference.progress.json
```

### Compute and plot a single-state absorption spectrum

This computes CO2 line absorption, CO2-CO2 CIA, and total absorption, then writes both NetCDF and PNG output.

```bash
PYTHONPATH=src python -m venus_atm_1d.cli spectrum \
  --temperature-k 300 \
  --pressure-bar 1 \
  --wn-min 20 \
  --wn-max 2500 \
  --resolution 1
```

Default outputs:
- `output/co2_absorption_300K_1bar.nc`
- `output/co2_absorption_300K_1bar.png`

## Output Files

The full RT NetCDF output contains:
- reference temperature and pressure profiles
- SW and LW line, CIA, and total absorption coefficients
- SW and LW optical depths
- SW and LW upwelling, downwelling, and net spectral fluxes

The single-state spectrum NetCDF contains:
- `sigma_line_cm2_molecule`
- `sigma_cia_cm2_molecule`
- `sigma_total_cm2_molecule`
- `kappa_line_cm1`
- `kappa_cia_cm1`
- `kappa_total_cm1`
- `attenuation_line_m1`
- `attenuation_cia_m1`
- `attenuation_total_m1`

## Caching Behavior

- HITRAN line tables and CIA files are cached under [hitran](/Users/fstlab/Model/scix/workspace/venus_atm_1d/hitran)
- computed line-opacity caches are written under [output](/Users/fstlab/Model/scix/workspace/venus_atm_1d/output)
- line-opacity cache filenames are keyed by band grid and layer `T/P` state
- rerunning the same case reuses cached line opacity instead of recomputing it

## Example Generated Files

The repository currently includes a live-generated single-state example:
- [output/co2_absorption_300K_1bar.nc](/Users/fstlab/Model/scix/workspace/venus_atm_1d/output/co2_absorption_300K_1bar.nc)
- [output/co2_absorption_300K_1bar.png](/Users/fstlab/Model/scix/workspace/venus_atm_1d/output/co2_absorption_300K_1bar.png)
