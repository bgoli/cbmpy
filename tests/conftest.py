"""
Shared fixtures for the CBMPy test suite.

Models: the two models built into cbmpy (CBDefaultModels) are each loaded once per
test session; tests get a fresh clone, so they can change it freely.

Solvers: cbmpy binds doFBA/doFVA to one backend when it is imported, so tests
that compare backends use the ``backend`` fixture, which calls the cplx_* and
glpk_* functions directly. Each backend is skipped unless it is installed, and
carries its marker (``cplex`` / ``glpk``) so it can be selected with -m.
"""

import json
import os

import matplotlib

matplotlib.use('Agg')

import pytest

import cbmpy
from cbmpy import CBSolver

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REFERENCE_FILE = os.path.join(TESTS_DIR, 'data', 'reference.json')

BUILTIN_MODELS = ('cbmpy_test_core', 'cbmpy_test_ecoli')


def load_builtin(name):
    """Load a built-in model with validation off, as the reference values were made."""
    return cbmpy.readSBML3FBC(name, xoptions={'validate': False})


# -- working directory -------------------------------------------------------


@pytest.fixture(scope='session', autouse=True)
def _session_work_dir(tmp_path_factory):
    """Run the session in a temp dir: several cbmpy writers default to os.getcwd()."""
    work_dir = tmp_path_factory.mktemp('cbmpy_work')
    old_dir = os.getcwd()
    os.chdir(work_dir)
    yield work_dir
    os.chdir(old_dir)


# -- models ------------------------------------------------------------------


@pytest.fixture(scope='session')
def _core_master():
    return load_builtin('cbmpy_test_core')


@pytest.fixture(scope='session')
def _ecoli_master():
    return load_builtin('cbmpy_test_ecoli')


@pytest.fixture
def core_model(_core_master):
    """A fresh copy of the built-in core model (26 reactions)."""
    return _core_master.clone()


@pytest.fixture
def ecoli_model(_ecoli_master):
    """A fresh copy of the built-in E. coli iJR904 model (1075 reactions)."""
    return _ecoli_master.clone()


@pytest.fixture(params=BUILTIN_MODELS)
def builtin_model(request):
    """Each built-in model in turn, as (name, fresh copy)."""
    master = request.getfixturevalue(
        '_core_master' if request.param == 'cbmpy_test_core' else '_ecoli_master'
    )
    return request.param, master.clone()


# -- reference values --------------------------------------------------------


@pytest.fixture(scope='session')
def reference():
    """Expected values per model, made by tests/make_reference.py."""
    with open(REFERENCE_FILE) as fh:
        return json.load(fh)


# -- solver backends -----------------------------------------------------------


class Backend(object):
    """The solver functions of one cbmpy backend, called directly."""

    def __init__(self, name, fba, fva):
        self.name = name
        self._fba = fba
        self._fva = fva

    def fba(self, model):
        return self._fba(model, quiet=True)

    def fva(self, model, selected_reactions=None):
        """Return {reaction id: (min, max)} at 100% of the optimum."""
        data, names = self._fva(model, selected_reactions=selected_reactions, quiet=True)
        return {rid: (float(row[2]), float(row[3])) for rid, row in zip(names, data)}

    def __repr__(self):
        return 'Backend({})'.format(self.name)


def _make_backend(name):
    if name not in CBSolver.__AVAILABLE_SOLVERS__:
        pytest.skip('{} is not installed'.format(name))
    if name == 'CPLEX':
        return Backend(
            name, CBSolver.cplx_analyzeModel, CBSolver.cplx_FluxVariabilityAnalysis
        )
    return Backend(
        name, CBSolver.glpk_analyzeModel, CBSolver.glpk_FluxVariabilityAnalysis
    )


@pytest.fixture(
    params=[
        pytest.param('CPLEX', marks=pytest.mark.cplex),
        pytest.param('GLPK', marks=pytest.mark.glpk),
    ]
)
def backend(request):
    """Each installed solver backend in turn."""
    return _make_backend(request.param)


@pytest.fixture
def cplex():
    """The CPLEX backend; the test is skipped when CPLEX is not installed."""
    return _make_backend('CPLEX')


def pytest_collection_modifyitems(items):
    """Mark tests that use the ``cplex`` fixture, so -m "not cplex" deselects them."""
    for item in items:
        if 'cplex' in getattr(item, 'fixturenames', ()):
            item.add_marker(pytest.mark.cplex)
