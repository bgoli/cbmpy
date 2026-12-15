# CBMPy
PySCeS Constraint Based Modelling (https://systemsbioinformatics.github.io/cbmpy/)
Copyright (C) 2010-2024 Brett G. Olivier, Vrije Universiteit Amsterdam, Amsterdam, The Netherlands

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>

Author: Brett G. Olivier (@bgoli)

## About
CBMPy (https://systemsbioinformatics.github.io/cbmpy/) is a new platform for constraint
based modelling and analysis. It has been designed using principles developed
in the PySCeS simulation software project: usability, flexibility and accessibility.
Its architecture is both extensible and flexible using data structures that are intuitive
to  the biologist (metabolites, reactions, compartments) while transparently translating
these into the underlying mathematical structures used in advanced analysis (LP's, MILP's).

CBMPy fully supports all the SBML Flux Balance Constraints (FBC) interoperability standards.

CBMPy implements popular analyses such as FBA, FVA, element/charge
balancing, network analysis and model editing as well as advanced methods
developed specifically for the ecosystem modelling: minimal distance methods,
flux minimization and input selection. To cater for a diverse range of modelling
needs CBMPy supports user interaction via:

- interactive console, scripting for advanced use or as a library for software development
- GUI, for quick access to a visual representation of the model, analysis methods and annotation tools
- SOAP based web services: using the Mariner framework much high level functionality is exposed for integration into web tools

For more information on the development and use of CBMPy (https://systemsbioinformatics.github.io/cbmpy/)

## Compatibility
CBMPy is Python 3 only. It is developed on Python 3.12 and tested on Python 3.10, 3.11 and 3.12;
older Python versions are no longer supported.

| Component | Supported / tested | Notes |
|---|---|---|
| Python | 3.10, 3.11, 3.12 | Python 2 support has been removed |
| NumPy | 2.x (tested with 2.5) | NumPy 1.x should still work |
| SciPy | tested with 1.18 | |
| python-libsbml | 5.18 or newer (tested with 5.22) | required for SBML import/export |
| CPLEX (`cplex`) | tested with 22.2 | default and recommended solver; needed for `doFBAMinSum` |
| GLPK (`swiglpk`) | see note | **known issue:** with swiglpk 5.0 / GLPK 5.0 the GLPK backend aborts the Python process when solving; use CPLEX until this is fixed |
| xlrd, xlwt, XlsxWriter | optional | Excel import/export |
| matplotlib | optional | plotting |

CBMPy selects CPLEX when it is installed and falls back to GLPK. To force a solver for one run, set the
environment variable `CBMPY_USE_CPLX=1` or `CBMPY_USE_GLPK=1` before importing cbmpy.
The free community edition of CPLEX (`pip install cplex`) is limited to 1000 variables and constraints,
which is enough for small models but not for genome-scale ones.

CBMPy has been used on Windows (7 to 11), macOS and Ubuntu Linux; the current release is tested on
Windows 11 and, in continuous integration, on Ubuntu.

## Installation
Use the install instructions in the *cbmpy-dev-install.md* file included in this folder.

A quick check that the installation works, using the E. coli model built into CBMPy:

```bash
python -c "import cbmpy; m = cbmpy.readSBML3FBC('cbmpy_test_ecoli'); print(cbmpy.doFBA(m))"   # about 0.92195
```

## Running the tests
The test suite uses [pytest](https://pytest.org) and only the models built into CBMPy, so it needs no
external files. From the root of this repository:

```bash
pip install pytest                  # or: pip install .[test]
pytest                              # all tests except the GLPK ones
pytest -m "not slow"                # skip the tests on the large E. coli model
pytest -m "not slow and not cplex"  # when CPLEX is not installed
pytest tests/test_fba.py            # one test module
pytest -m glpk                      # GLPK backend tests (currently abort with swiglpk 5.0)
```

The tests import CBMPy from the checkout, not from an installed copy. Solver tests are skipped
automatically for solvers that are not installed. A few tests are marked as expected failures
(`xfail`): they cover known bugs and will start passing when those bugs are fixed.
Reference results for the solver tests are stored in `tests/data/reference.json` and are generated
with `python tests/make_reference.py`.

Continuous integration runs `pytest -m "not glpk and not slow"` on Python 3.10, 3.11 and 3.12 with
the community edition of CPLEX for every pull request to `main` and `develop`.

