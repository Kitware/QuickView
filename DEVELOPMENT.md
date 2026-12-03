# Development setup

For Python development while you can use a mix of conda and pip install, it is generally not recommended. So we will provide 2 setups and it will be up to the user to choose what better match their usage.

## Conda setup

```sh
# Grab the code you aim to work with
git clone git@github.com:Kitware/QuickView.git
cd QuickView

# Set up conda environment
conda env create -f quickview-env.yml
conda activate quickview

# Install QuickView with the development tools
pip install -e ".[dev]"

# Install git hooks: file checks (ruff, prettier, codespell...) on commit,
# and Conventional Commits check on the commit message
pre-commit install
```

Then to run the application

```sh
quickview
```

## UV setup with Downloaded ParaView

This assume you already have ParaView installed on your system and that you've downloaded it from https://www.paraview.org/download/

For the current setup we will assume ParaView 6.2+.

```
# Grab the code you aim to work with
git clone git@github.com:Kitware/QuickView.git
cd QuickView

# Setup your python environment
uv venv -p 3.12 # force python version to match ParaView 6 Python version
uv sync --all-extras --dev

# Activate environment
source .venv/bin/activate

# Install git hooks: file checks (ruff, prettier, codespell...) on commit,
# and Conventional Commits check on the commit message
pre-commit install
```

Then to run the application, you will need ParaView. The example below provide an example for macOS.

```sh
/Applications/ParaView-6.2.1.app/Contents/bin/pvpython --venv .venv -m e3sm_quickview.app
```

With this setup, any commit will be automatically checked with the pre-commit hooks. But you can also run those manually via the command line below:

```sh
pre-commit run --all-files
```

## Tests

Tests live under `tests/` and use `pytest` (part of the `dev` extra). They check
the application flow described in the user guide (`docs/guides`), one test
module per guide page, on small generated data, so they need the same
ParaView-enabled environment as the application itself.

- `tests/test_*.py` run the application headless, without a browser.
- `tests/ui/` start `quickview` and drive it in headless Chromium with
  [Playwright](https://playwright.dev/python/) (keyboard shortcuts, toolbar,
  dialogs, filter box, downloads...). They are skipped when Playwright is not
  installed, and can be deselected with `-m "not ui"`.

```sh
# Conda environment
pip install -e ".[dev]"
python -m playwright install chromium  # once, for tests/ui
python -m pytest
python -m pytest -m "not ui"           # skip the browser tests (faster)

# uv environment with a downloaded ParaView (macOS example)
/Applications/ParaView-6.2.1.app/Contents/bin/pvpython --venv .venv -m pytest
```

A test marked `xfail` records a known mismatch between the guide and the
application; it fails as soon as the application is fixed (`strict=True`), so
the marker has to be removed together with the fix.
