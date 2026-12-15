"""
Flux balance analysis on the built-in models, per solver backend.
"""

import math

import pytest


def test_fba_core_matches_reference(backend, core_model, reference):
    expected = reference['cbmpy_test_core']['fba'][backend.name]
    assert backend.fba(core_model) == pytest.approx(expected, abs=1e-6)


@pytest.mark.slow
def test_fba_ecoli_matches_reference(backend, ecoli_model, reference):
    expected = reference['cbmpy_test_ecoli']['fba'][backend.name]
    assert backend.fba(ecoli_model) == pytest.approx(expected, abs=1e-6)


def test_fba_core_sparse_matrix_with_cplex(cplex, reference):
    import cbmpy
    from cbmpy import CBCPLEX

    # the CPLEX loader takes its sparse path only when the SciPy import succeeded
    assert CBCPLEX.HAVE_SCIPY
    model = cbmpy.readSBML3FBC(
        'cbmpy_test_core', xoptions={'validate': False, 'nmatrix_type': 'scipy_csr'}
    )
    expected = reference['cbmpy_test_core']['fba'][cplex.name]
    assert cplex.fba(model) == pytest.approx(expected, abs=1e-6)


def test_fba_stores_solution_on_model(backend, core_model):
    optimum = backend.fba(core_model)

    assert core_model.getObjFuncValue() == pytest.approx(optimum)
    assert core_model.getOptimalValue() == pytest.approx(optimum)
    # the objective reaction R25 carries the optimal flux
    assert core_model.getReaction('R25').getValue() == pytest.approx(optimum)

    values = core_model.getReactionValues()
    assert sorted(values) == sorted(core_model.getReactionIds())


def test_fba_solution_vector(backend, core_model):
    backend.fba(core_model)
    vector, names = core_model.getSolutionVector(names=True)
    assert len(vector) == len(names) == len(core_model.reactions)


def test_fba_respects_tightened_bound(backend, core_model):
    core_model.setReactionUpperBound('R01', 0.5)
    assert backend.fba(core_model) == pytest.approx(0.5, abs=1e-6)


def test_fba_infeasible_model_reports_nan(backend, core_model):
    # uptake fixed at 2 but the objective flux fixed at 5: no steady state exists
    core_model.setReactionBounds('R01', 2.0, 2.0)
    core_model.setReactionBounds('R25', 5.0, 5.0)

    result = backend.fba(core_model)

    assert math.isnan(result)
    assert core_model.SOLUTION_STATUS == 'LPS_INFEAS'
