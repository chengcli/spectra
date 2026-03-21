# Supported Species

Current built-in species metadata in [spectra/config.py](/home/chengcli/scix/repos/spectra/spectra/config.py):
- `CO2`
- `H2O`
- `H2`
- `CH4`
- `N2`

## Notes

- `H2O` uses HITRAN lines plus the MT_CKD H2O continuum wrapper.
- `CO2` uses HITRAN lines plus configured HITRAN CIA.
- `H2` uses HITRAN lines only in the molecular-spectrum path unless a CIA file is explicitly provided.
- `CH4` uses HITRAN lines plus configured HITRAN CIA (`CH4-CH4_2011.cia`).
- `N2` uses HITRAN lines plus configured HITRAN CIA (`N2-N2_2021.cia`).

## Overview Examples

```bash
python scripts/plot_molecule_overview.py --species H2O --temperature-k 300 --pressure-bar 1 --path-length-km 1 --wn-min 2000 --wn-max 2100 --resolution 1 --figure output/molecule_overview.pdf
python scripts/plot_molecule_overview.py --species CO2 --temperature-k 300 --pressure-bar 1 --path-length-km 1 --wn-min 25 --wn-max 2500 --resolution 1 --cia-filename CO2-CO2_2024.cia --cia-pair CO2-CO2 --figure output/co2_overview_300K_1bar_1km_25_2500.pdf
python scripts/plot_molecule_overview.py --species H2O --temperature-k 300 --pressure-bar 1 --path-length-km 1 --wn-min 25 --wn-max 2500 --resolution 1 --figure output/h2o_overview_300K_1bar_1km_25_2500.pdf
python scripts/plot_molecule_overview.py --species CH4 --temperature-k 300 --pressure-bar 1 --wn-min 25 --wn-max 2500 --resolution 1 --path-length-km 1 --cia-filename CH4-CH4_2011.cia --cia-pair CH4-CH4 --figure output/ch4_overview_300K_1bar_1km_25_2500.pdf
python scripts/plot_molecule_overview.py --species N2 --temperature-k 300 --pressure-bar 1 --wn-min 25 --wn-max 2500 --resolution 1 --path-length-km 1 --cia-filename N2-N2_2021.cia --cia-pair N2-N2 --figure output/n2_overview_300K_1bar_1km_25_2500.pdf
python scripts/plot_molecule_overview.py --species H2 --temperature-k 300 --pressure-bar 1 --wn-min 25 --wn-max 2500 --resolution 1 --path-length-km 1 --cia-filename H2-H2_2011.cia --cia-pair H2-H2 --figure output/h2_overview_300K_1bar_1km_25_2500.pdf
```
