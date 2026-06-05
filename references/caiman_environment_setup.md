# CaImAn Environment Setup

Most lab users should be assumed not to have a working CaImAn environment. Detect first; if missing, install before automatic FOV crop/CNMF-E execution.

Official reference: CaImAn installation docs at `https://caiman.readthedocs.io/en/latest/Installation.html`.

## Detect existing environment

Run non-destructive checks:

```bash
conda env list
python -c "import caiman as cm; print(cm.__version__)"
```

If the user has a dedicated environment, test it explicitly:

```bash
conda activate caiman
python -c "import caiman as cm; print(cm.__version__)"
caimanmanager --help
```

If these fail, treat CaImAn as not installed.

## Install with conda/mamba

CaImAn's official docs recommend the conda-forge package route for most users. Use a dedicated environment:

```bash
mamba create -n caiman caiman
conda activate caiman
caimanmanager install
mamba install -n caiman -c conda-forge tifffile pillow opencv
```

The extra `tifffile`, `pillow`, and `opencv` packages are needed by the bundled auto-crop reference script to read TIFF/AVI files and write preview PNGs.

If `mamba` is unavailable, install Miniforge first or ask the lab admin to provide a prepared installer. Do not make new users debug conda solver failures alone.

Windows note: the official docs recommend running CaImAn conda commands in an Anaconda/Miniforge prompt rather than ordinary PowerShell.

Mac note: confirm Apple Silicon vs Intel. If installation fails on Apple Silicon, check the current CaImAn docs before improvising.

## Verify before processing

Before running the pipeline:

```bash
conda activate caiman
python -c "import caiman as cm; print('CaImAn', cm.__version__)"
python -c "import tifffile, PIL, cv2; print('auto-crop dependencies OK')"
python <skill_dir>/scripts/auto_crop_miniscope_fov.py --help
python <project_root>/code/run_cnmfe_1p.py --help
```

If the environment cannot import CaImAn, do not run conversion/CNMF-E. Stop and ask someone familiar with this workflow to fix the environment.

## Environment record

Record:

- operating system.
- conda distribution and path.
- environment name.
- CaImAn version.
- Python path used by batch scripts.
- installation date.
