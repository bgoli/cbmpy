"""
Flux variability analysis on the built-in models, per solver backend.
"""

import pytest

ABS_TOL = 1e-6  # the solvers agree with the reference to about 1e-9


def assert_ranges_match(actual, expected):
    assert sorted(actual) == sorted(expected)
    for rid, (lo, hi) in expected.items():
        assert actual[rid][0] == pytest.approx(lo, abs=ABS_TOL), rid
        assert actual[rid][1] == pytest.approx(hi, abs=ABS_TOL), rid


def test_fva_core_matches_reference(backend, core_model, reference):
    expected = reference['cbmpy_test_core']['fva'][backend.name]
    assert_ranges_match(backend.fva(core_model), expected)


@pytest.mark.slow
def test_fva_ecoli_subset_matches_reference(backend, ecoli_model, reference):
    ref = reference['cbmpy_test_ecoli']
    actual = backend.fva(ecoli_model, selected_reactions=ref['fva_reactions'])
    assert_ranges_match(actual, ref['fva'][backend.name])


def test_fva_ranges_contain_fba_flux(backend, core_model):
    ranges = backend.fva(core_model)
    backend.fba(core_model)
    for rid, flux in core_model.getReactionValues().items():
        lo, hi = ranges[rid]
        assert lo - ABS_TOL <= flux <= hi + ABS_TOL, rid
