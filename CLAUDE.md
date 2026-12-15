# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Wing IDE rules for agents (commits via `vcs_commit`, new files via `create_tracked_file`, `test_run` for tests) live in `.wing/guides.md` and are loaded through `.claude/CLAUDE.md` / `AGENTS.md`; they are not repeated here.

## Project

CBMPy (PySCeS Constraint Based Modelling): a GPLv3 Python library for constraint-based metabolic modelling (FBA, FVA, min-sum flux, model editing) with full SBML Level 3 Flux Balance Constraints (FBC v1/v2, alpha v3) read/write. The package is `cbmpy/`, version 0.9.x, developed on Python 3.10–3.12 in a conda env (see `cbmpy-dev-install.md`). Active branch is `develop`; `main` is the default branch.

## Commands

```bash
# environment (conda, see cbmpy-dev-install.md for CPLEX/docplex setup)
conda activate cbmpy
pip install python-libsbml xlrd xlwt biopython xlsxwriter   # plus swiglpk for GLPK
pip install .                                               # install CBMPy from this checkout

# smoke test: built-in model shipped inside CBDefaultModels.py
python -c "import cbmpy; m = cbmpy.readSBML3FBC('cbmpy_test_ecoli'); print(cbmpy.doFBA(m))"   # ~0.92195

# force a solver for one run
CBMPY_USE_GLPK=1 python ...     # or CBMPY_USE_CPLX=1
```

Tests (pytest, configured in `pytest.ini`):

```bash
pytest                                   # everything except GLPK (~25 s with CPLEX)
pytest -m "not slow"                     # skip the E. coli model / heavy tests
pytest -m "not slow and not cplex"       # no CPLEX installed
pytest tests/test_fba.py::test_fba_core_matches_reference   # one test
pytest -m glpk                           # GLPK backend: currently aborts the process with swiglpk 5.0
```

- `pytest.ini` sets `pythonpath = .`, so tests import cbmpy from this checkout, not an installed copy. It collects `tests/` and the unittest classes in `cbmpy/fluxmodules/Test*.py` (most of those skip: their model files are not in the repo).
- `tests/conftest.py` provides the built-in models as fixtures (`core_model`, `ecoli_model`, `builtin_model`; each test gets a clone), a `backend` fixture parametrized over CPLEX/GLPK (skips when a solver is not installed), a `cplex` fixture, and `reference`.
- Expected values live in `tests/data/reference.json`, generated with CPLEX by `python tests/make_reference.py` (add `--glpk` for GLPK values). Regenerate only when a change in results is intended, and review the diff. Compare floats with `pytest.approx(..., abs=1e-6)`.
- Known library bugs have `xfail(strict=True)` tests that name their Wing task; when a fix lands, the test XPASSes and fails, so remove the marker.
- CI (`.github/workflows/cbmpy-build-test.yml`) runs `pytest -m "not glpk and not slow"` on Python 3.10–3.12 with community-edition CPLEX (1000 variable limit, so no E. coli solver tests).
- `develop-fbcv3/QP/*.py` are ad-hoc scripts (not unit tests) for FBC v3 work; they read/write XML files relative to their own directory.
- No linter is configured (flake8 is commented out in CI).

Version is set in `cbmpy/CBConfig.py` (`__VERSION_MAJOR__/MINOR/MICRO`); `setup.py` parses it from there.

## Architecture

**Import-time wiring (`cbmpy/__init__.py`).** Importing `cbmpy` loads `CBConfig.__CBCONFIG__` (a global config dict shared by most modules), selects a solver, and re-exports the public API as top-level shortcuts: `doFBA`/`analyzeModel`, `doFVA`/`FluxVariabilityAnalysis`, `doFBAMinSum` (CPLEX only), `readSBML3FBC`, `loadModel`, `writeSBML3FBC`, `writeSBML3FBCV2/V3`, `writeCOBRASBML`, etc. Many optional features degrade to a printed warning when a dependency (libSBML, a solver, xlrd) is missing rather than raising; import prints a banner and solver messages.

**Solver dispatch (`CBSolver.py`).** Backends are `CBGLPK.py` (swiglpk) and `CBCPLEX.py` (cplex/docplex); each defines functions prefixed `glpk_` / `cplx_`. `CBSolver` star-imports both, then `__setSolverInit__` rebinds the un-prefixed names in `__COMMON_METHODS__` (`analyzeModel`, `FluxVariabilityAnalysis`, `getOptimalSolution`, `MinimizeSumOfAbsFluxes`) to the active backend via `globals()`. Selection: `SOLVER_PREF` in `CBConfig` (default `'CPLEX'`), overridden by `CBMPY_USE_CPLX` / `CBMPY_USE_GLPK` env vars; falls back to whichever is importable. A new solver-generic function must exist in both backends with the right prefix and be listed in `__COMMON_METHODS__`. `CBGLPKOLD.py` is a retired backend kept for reference.

**Model object model (`CBModel.py`).** Everything derives from `Fbase` (id, name, annotation, MIRIAM/CV terms, notes, SBO, serialization). `Model` holds lists of `Reaction`, `Species`, `Compartment`, `FluxBound`, `Objective` (with `FluxObjective` and FBC v3 `FluxObjectiveQuadratic`), `Parameter`, `Gene`, `GeneProteinAssociation`, `Group`, and FBC v3 `UserDefinedConstraint`. Reactions own `Reagent`s (stoichiometry) referencing species by id; the stoichiometric matrix is built on demand (`PyscesStoich.py`, `CBModelTools.py`). `CBTools.py` holds model utilities plus `deSerialize`/`deSerializeFromDisk`.

**SBML I/O.** `CBXML.py` is the libSBML layer: readers `sbml_readSBML3FBC`, `sbml_readSBML2FBA`, `sbml_readCOBRASBML`; writer `sbml_writeSBML3FBC` (via `FBCconnect`/`CBMtoSBML3`, parameterised by FBC version); format detection `sbml_fileFindVersion` (returns tags like `L3V1FBC2`, `COBRA`, `L2FBA`). `CBRead.py` and `CBWrite.py` are the user-facing wrappers (also Excel, CSV, COMBINE archive, text formats via `CBReadtxt.py`). `readSBML3FBC` accepts the built-in model names `cbmpy_test_core` and `cbmpy_test_ecoli`, which are embedded as strings in `CBDefaultModels.py` (very large; avoid reading it whole).

**Other modules.** `CBMultiCore.py` runs parallel FVA by pickling the model and launching `_multicorefva.py` / `_multicoreenvfva.py` as subprocesses (`MULTICORE_PYTHON_BIN_OVERRIDE` in config picks the interpreter). `CBMultiModel.py` / `CBMultiEnv.py` combine models (community/multi-environment). `fluxmodules/` is a self-contained flux-module decomposition subpackage. `CBGUI.py`, `CBQt4.py`, `CBWx.py`, `CBSandBox.py`, `CBSolverX.py` are legacy/experimental and not imported by `__init__`.

**Scratch directories.** `develop-fbcv3/` (FBC v3 prototypes and example XML) and `develop-aidocs/` (docstring-rewritten copies of `CBRead.py`/`CBWrite.py`) are working areas, not part of the installed package. `build/` and `cbmpy.egg-info/` are build outputs.

## Conventions

- The code is Python 3 only (no `__future__` imports or Python 2 fallbacks). Modules start with the GPL licence docstring; keep it in new modules.
- Naming is camelCase for methods/functions (`getReactionIds`, `setFluxBound`), with module-prefixed function families (`sbml_*`, `xml_*`, `glpk_*`, `cplx_*`).
- Docstrings are being migrated toward numpydoc (`gpt-dev.md`, `develop-aidocs/`).
