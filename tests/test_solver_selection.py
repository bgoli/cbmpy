"""
Tests for choosing the solver backend at import time.

cbmpy binds its solver shortcuts (doFBA, doFVA, doFBAMinSum) once, when it is
imported, so each case runs in a fresh Python process with its own environment.
"""

import json
import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PROBE = """
import json
import cbmpy
from cbmpy import CBSolver

result = {
    'available': CBSolver.__AVAILABLE_SOLVERS__,
    'active': cbmpy.__CBCONFIG__['SOLVER_ACTIVE'],
    'have_doFBA': hasattr(cbmpy, 'doFBA'),
    'minsum_is_cplex': getattr(cbmpy, 'doFBAMinSum', None) is getattr(CBSolver, 'cplx_MinimizeSumOfAbsFluxes', 0),
}
if result['minsum_is_cplex']:
    model = cbmpy.readSBML3FBC('cbmpy_test_core')
    result['minsum_value'] = cbmpy.doFBAMinSum(model, quiet=True)
print('RESULT ' + json.dumps(result))
"""


def run_probe(**env_vars):
    """Import cbmpy from this checkout in a new process and return what it reports."""
    env = {
        k: v for k, v in os.environ.items() if k not in ('CBMPY_USE_CPLX', 'CBMPY_USE_GLPK')
    }
    env.update(env_vars)
    env['PYTHONPATH'] = REPO_ROOT + os.pathsep + env.get('PYTHONPATH', '')
    proc = subprocess.run(
        [sys.executable, '-c', PROBE],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    for line in proc.stdout.splitlines():
        if line.startswith('RESULT '):
            return json.loads(line[len('RESULT '):])
    pytest.fail(
        'probe produced no result (exit {}):\n{}\n{}'.format(
            proc.returncode, proc.stdout[-2000:], proc.stderr[-2000:]
        )
    )


@pytest.fixture(scope='module')
def available_solvers():
    return run_probe()['available']


def test_use_cplx_env_var_selects_cplex(available_solvers):
    if 'CPLEX' not in available_solvers:
        pytest.skip('CPLEX is not installed')
    result = run_probe(CBMPY_USE_CPLX='1')
    assert result['active'] == 'CPLEX'
    assert result['have_doFBA']


def test_minsum_enabled_when_cplex_is_active(available_solvers):
    if 'CPLEX' not in available_solvers:
        pytest.skip('CPLEX is not installed')
    result = run_probe(CBMPY_USE_CPLX='1')
    assert result['minsum_is_cplex']
    assert result['minsum_value'] is not None


def test_use_glpk_env_var_selects_glpk_without_minsum(available_solvers):
    if 'GLPK' not in available_solvers:
        pytest.skip('GLPK is not installed')
    result = run_probe(CBMPY_USE_GLPK='1')
    assert result['active'] == 'GLPK'
    assert result['have_doFBA']
    assert not result['minsum_is_cplex']
