"""
Tests for model utilities in cbmpy.CBTools.
"""

import pytest

from cbmpy import CBTools


def test_split_reversible_reactions(core_model):
    reversible = [r.getId() for r in core_model.reactions if r.reversible]
    n_before = len(core_model.reactions)

    split = CBTools.splitReversibleReactions(core_model)

    assert len(split.reactions) == n_before + len(reversible)
    assert all(not r.reversible for r in split.reactions)
    ids = split.getReactionIds()
    for rid in reversible:
        assert '{}_fwd'.format(rid) in ids
        assert '{}_rev'.format(rid) in ids


def test_split_reversible_keeps_fba_optimum(core_model, cplex):
    expected = cplex.fba(core_model.clone())
    split = CBTools.splitReversibleReactions(core_model)
    assert cplex.fba(split) == pytest.approx(expected, abs=1e-6)


def test_balanced_reaction(ecoli_model):
    result = CBTools.checkReactionBalanceElemental(ecoli_model, Rid='R_PGI')['R_PGI']

    assert result['element_balanced'] is True
    assert result['charge_balanced'] is True
    assert all(v == 0.0 for v in result['elements'].values())


def test_scan_for_unbalanced_reactions(ecoli_model):
    unbalanced = CBTools.scanForUnbalancedReactions(ecoli_model)

    assert 'R_PGI' not in unbalanced
    assert unbalanced  # the ecoli model has known charge-unbalanced reactions
    for rid, info in unbalanced.items():
        assert not (info['charge_balanced'] and info['element_balanced']), rid


def test_add_flux_as_active_objective(core_model, cplex):
    CBTools.addFluxAsActiveObjective(core_model, 'R26', 'maximize')

    assert core_model.getActiveObjective().getFluxObjectiveReactions() == ['R26']
    assert core_model.getActiveObjective().operation == 'maximize'
    optimum = cplex.fba(core_model)
    assert core_model.getReaction('R26').getValue() == pytest.approx(optimum, abs=1e-6)
