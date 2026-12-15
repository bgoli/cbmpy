"""
Tests for what importing cbmpy sets up.
"""

import pytest

import cbmpy
from cbmpy import CBConfig, CBSolver


def test_version_matches_config():
    assert cbmpy.__version__ == CBConfig.current_version()


@pytest.mark.parametrize(
    'name',
    [
        'doFBA',
        'doFVA',
        'doFBAMinSum',
        'loadModel',
        'readSBML3FBC',
        'readSBML2FBA',
        'readCOBRASBML',
        'saveModel',
        'writeSBML3FBC',
        'writeSBML3FBCV2',
        'writeSBML3FBCV3',
        'writeCOBRASBML',
        'writeModelToExcel97',
        'writeFVAtoCSV',
        'deSerialize',
    ],
)
def test_top_level_function_exists(name):
    assert callable(getattr(cbmpy, name))


def test_a_solver_is_active():
    assert CBSolver.__AVAILABLE_SOLVERS__
    assert cbmpy.__CBCONFIG__['SOLVER_ACTIVE'] in CBSolver.__AVAILABLE_SOLVERS__
