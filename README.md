# spectra

`spectra` is a small 1D spectroscopy and radiative-transfer library built around HITRAN line data, HITRAN CIA data, and `pydisort`.

It currently supports:
- single-state molecular absorption cross sections, attenuation coefficients, and transmission
- HITRAN CIA binary coefficient, attenuation, and transmission plots
- HITRAN line-position and intensity plots
- a fixed reference-column radiative-transfer workflow for diagnostic experiments

The code is library-first: the reusable functionality lives in the `spectra` package, and the files in `scripts/` are thin wrappers around shared package helpers.

## Requirements

The runtime expects these packages to already be available:
- `hapi`
- `pydisort`
- `torch`
- `numpy`
- `scipy`
- `xarray`
- `netCDF4`
- `matplotlib`

Optional external data used by the H2O continuum path:
- `external/MT_CKD_H2O/data/absco-ref_wv-mt-ckd.nc`

Clone with submodules or initialize them after cloning:

```bash
git clone --recurse-submodules <repo-url>
cd spectra
git submodule update --init --recursive
```

If the repository is already cloned without submodules:

```bash
git submodule update --init --recursive
```

Run tests with:

```bash
python -m pytest
```

## Layout

- [spectra](/home/chengcli/scix/repos/spectra/spectra): library code
- [scripts](/home/chengcli/scix/repos/spectra/scripts): command-line plotting helpers
- [hitran](/home/chengcli/scix/repos/spectra/hitran): cached HITRAN line and CIA files
- [output](/home/chengcli/scix/repos/spectra/output): generated plots and NetCDF products
- [tests](/home/chengcli/scix/repos/spectra/tests): automated tests
- [external/MT_CKD_H2O](/home/chengcli/scix/repos/spectra/external/MT_CKD_H2O): MT_CKD H2O continuum model data managed as a git submodule

## Public API

The package exports the main high-level entry points from [spectra/__init__.py](/home/chengcli/scix/repos/spectra/spectra/__init__.py):

```python
from spectra import (
    AbsorptionSpectrum,
    AtmosphereProfile,
    RunConfig,
    SpectralBandConfig,
    build_reference_atmosphere,
    compute_absorption_spectrum,
    run_reference_case,
)
```

### Core configuration objects

- `RunConfig`: top-level workflow and spectroscopy configuration
- `SpectralBandConfig`: regular wavenumber grid definition
- `AtmosphereProfile`: reference-column geometry and thermodynamic state
- `AbsorptionSpectrum`: single-state line, CIA/continuum, and total spectral outputs

### Main library modules

- [spectra/config.py](/home/chengcli/scix/repos/spectra/spectra/config.py): species metadata and runtime configuration
- [spectra/atmosphere.py](/home/chengcli/scix/repos/spectra/spectra/atmosphere.py): reference atmosphere construction
- [spectra/hitran_lines.py](/home/chengcli/scix/repos/spectra/spectra/hitran_lines.py): HITRAN/HAPI line download, cross sections, and line-list plots
- [spectra/hitran_cia.py](/home/chengcli/scix/repos/spectra/spectra/hitran_cia.py): HITRAN CIA download, parsing, interpolation, and CIA plotting utilities
- [spectra/spectrum.py](/home/chengcli/scix/repos/spectra/spectra/spectrum.py): single-state molecular absorption and plotting
- [spectra/transmittance.py](/home/chengcli/scix/repos/spectra/spectra/transmittance.py): single-state molecular transmission
- [spectra/pipeline.py](/home/chengcli/scix/repos/spectra/spectra/pipeline.py): reference-column workflow
- [spectra/cia_plot_cli.py](/home/chengcli/scix/repos/spectra/spectra/cia_plot_cli.py): shared CLI helpers for CIA scripts
- [spectra/molecule_plot_cli.py](/home/chengcli/scix/repos/spectra/spectra/molecule_plot_cli.py): shared CLI helpers for molecular scripts
- [spectra/mt_ckd_h2o.py](/home/chengcli/scix/repos/spectra/spectra/mt_ckd_h2o.py): MT_CKD H2O continuum wrapper

## Library usage

### Build the reference atmosphere

```python
from pathlib import Path

from spectra import RunConfig, build_reference_atmosphere

config = RunConfig(
    output_path=Path("output/reference_column.nc"),
    hitran_cache_dir=Path("hitran"),
)
profile = build_reference_atmosphere(config)

print(profile.temperature_level_k.shape)
print(profile.pressure_level_pa.shape)
```

### Compute a single-state molecular absorption spectrum

```python
from pathlib import Path

from spectra import RunConfig, SpectralBandConfig, compute_absorption_spectrum

band = SpectralBandConfig("single_state", 20.0, 2500.0, 1.0)
config = RunConfig(
    output_path=Path("output/h2o_absorption_300K_1bar.nc"),
    hitran_cache_dir=Path("hitran"),
    species_name="H2O",
    sw_band=band,
    lw_band=band,
)

spectrum = compute_absorption_spectrum(
    config=config,
    band=band,
    temperature_k=300.0,
    pressure_pa=1.0e5,
)

print(spectrum.sigma_total_cm2_molecule.shape)
print(spectrum.attenuation_total_m1.shape)
```

The returned `AbsorptionSpectrum` includes:
- `sigma_line_cm2_molecule`
- `sigma_cia_cm2_molecule`
- `sigma_total_cm2_molecule`
- `kappa_line_cm1`
- `kappa_cia_cm1`
- `kappa_total_cm1`
- `attenuation_line_m1`
- `attenuation_cia_m1`
- `attenuation_total_m1`

### Run the reference-column workflow

```python
from pathlib import Path

from spectra import RunConfig, SpectralBandConfig, run_reference_case

config = RunConfig(
    output_path=Path("output/reference_column.nc"),
    hitran_cache_dir=Path("hitran"),
    sw_band=SpectralBandConfig("sw", 2000.0, 50000.0, 1.0),
    lw_band=SpectralBandConfig("lw", 20.0, 2500.0, 1.0),
)

dataset = run_reference_case(config)
print(dataset)
```

## Command-line interfaces

### Package CLI

The package exposes [spectra/cli.py](/home/chengcli/scix/repos/spectra/spectra/cli.py):

```bash
python -m spectra.cli run
python -m spectra.cli spectrum --species H2O --temperature-k 300 --pressure-bar 1 --wn-min 20 --wn-max 40000 --resolution 1
python -m spectra.cli transmittance --species H2O --temperature-k 300 --pressure-bar 1 --path-length-m 1 --wn-min 2000 --wn-max 2100 --resolution 0.01
```

Default outputs:
- reference-column NetCDF: `output/reference_column.nc`
- progress file: `output/reference_column.progress.json`

### CIA plotting scripts

- [plot_cia_binary.py](/home/chengcli/scix/repos/spectra/scripts/plot_cia_binary.py): binary CIA coefficient in `cm^5 / molecule^2`
- [plot_cia_attenuation.py](/home/chengcli/scix/repos/spectra/scripts/plot_cia_attenuation.py): CIA attenuation in `1/m`
- [plot_cia_transmission.py](/home/chengcli/scix/repos/spectra/scripts/plot_cia_transmission.py): CIA transmission over a fixed path length

Example:

```bash
python scripts/plot_cia_binary.py --pair H2-H2 --temperature-k 300 --wn-min 20 --wn-max 10000 --resolution 1
python scripts/plot_cia_attenuation.py --pair H2-H2 --temperature-k 300 --pressure-bar 1 --wn-min 20 --wn-max 10000 --resolution 1
python scripts/plot_cia_transmission.py --pair H2-H2 --temperature-k 300 --pressure-bar 1 --path-length-km 1 --wn-min 20 --wn-max 10000 --resolution 1
```

Known built-in HITRAN CIA pairs include `CO2-CH4`, `CO2-H2`, `H2-He`, and `N2-CH4` in addition to the self pairs. When a pair is known, `--filename` can be omitted and is resolved automatically.

### Molecular plotting scripts

- [plot_molecule_xsection.py](/home/chengcli/scix/repos/spectra/scripts/plot_molecule_xsection.py): total molecular absorption cross section in `cm^2 / molecule`
- [plot_molecule_attenuation.py](/home/chengcli/scix/repos/spectra/scripts/plot_molecule_attenuation.py): total molecular attenuation in `1/m`
- [plot_molecule_transmission.py](/home/chengcli/scix/repos/spectra/scripts/plot_molecule_transmission.py): total molecular transmission over a fixed path length
- [plot_molecule_overview.py](/home/chengcli/scix/repos/spectra/scripts/plot_molecule_overview.py): 5-row US-letter PDF overview of lines, cross section, self-CIA or continuum when available, attenuation, and transmittance
- [gen_molecule_overview.py](/home/chengcli/scix/repos/spectra/scripts/gen_molecule_overview.py): multi-page PDF wrapper over one or more species and repeated wavenumber ranges
- [gen_atm_overview.py](/home/chengcli/scix/repos/spectra/scripts/gen_atm_overview.py): 4-row atmospheric mixture overview PDF plus a JSON manifest of resolved opacity sources

Example:

```bash
python scripts/plot_molecule_xsection.py --species H2O --temperature-k 300 --pressure-bar 1 --wn-min 2000 --wn-max 2100 --resolution 1
python scripts/plot_molecule_attenuation.py --species H2O --temperature-k 300 --pressure-bar 1 --wn-min 2000 --wn-max 2100 --resolution 1
python scripts/plot_molecule_transmission.py --species H2O --temperature-k 300 --pressure-bar 1 --path-length-km 1 --wn-min 2000 --wn-max 2100 --resolution 1
```

Species support details and overview plot examples live in [SUPPORT_SPECIES.md](/home/chengcli/scix/repos/spectra/SUPPORT_SPECIES.md).

Batch overview example:

`--species` accepts a comma-separated list, and `--wn-range` can be repeated.

```bash
python scripts/gen_molecule_overview.py --species H2,CO2,H2O,CH4,N2 --wn-range=25,2500 --wn-range=2501,20000 --temperature-k 300 --pressure-bar 1 --path-length-km 1 --figure output/molecule_overviews_300K_1bar_1km.pdf
```

Atmospheric overview example:

```bash
python scripts/gen_atm_overview.py --composition H2O:0.1,H2:0.9 --temperature-k 300 --pressure-bar 1 --path-length-km 1 --wn-range=25,2500 --wn-range=2501,20000 --resolution 1 --figure output/atm_overview_h2o_h2.pdf
```

## Caching behavior

- HITRAN line and CIA files are cached in [hitran](/home/chengcli/scix/repos/spectra/hitran)
- computed line-opacity caches are written next to the configured output path
- rerunning the same band/species/state reuses cached HITRAN tables when available

## Notes

- The reference-column atmosphere is still a fixed diagnostic profile, not a self-consistent equilibrium model.
- The molecular scripts and package API are the preferred surface for single-state spectroscopy work.
- The files in `scripts/` are intentionally thin wrappers; if you need new behavior, prefer adding it to the `spectra` package and keeping the scripts small.
