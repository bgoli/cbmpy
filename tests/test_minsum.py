"""
Minimising the sum of absolute fluxes (doFBAMinSum, CPLEX only).
"""

import pytest

from cbmpy import CBSolver


def test_minsum_core(core_model, cplex, reference):
    total = CBSolver.cplx_MinimizeSumOfAbsFluxes(core_model, quiet=True)

    assert total == pytest.approx(13.0, abs=1e-6)
    # the minimal-sum solution still reaches the FBA optimum
    optimum = reference['cbmpy_test_core']['fba']['CPLEX']
    assert core_model.getReaction('R25').getValue() == pytest.approx(optimum, abs=1e-6)


def test_minsum_sum_matches_reported_fluxes(core_model, cplex):
    total = CBSolver.cplx_MinimizeSumOfAbsFluxes(core_model, quiet=True)
    fluxes = core_model.getReactionValues()
    assert sum(abs(v) for v in fluxes.values()) == pytest.approx(total, abs=1e-6)


@pytest.mark.slow
def test_minsum_ecoli_keeps_optimum(ecoli_model, cplex, reference):
    CBSolver.cplx_MinimizeSumOfAbsFluxes(ecoli_model, quiet=True)
    optimum = reference['cbmpy_test_ecoli']['fba']['CPLEX']
    assert ecoli_model.getReaction('R_BIOMASS_Ecoli').getValue() == pytest.approx(
        optimum, abs=1e-6
    )
