"""
Tests for the CBModel object API on the built-in core model.

The SBO and Parameter/Reagent tests are ported from the nose suite in
https://github.com/bgoli/cbmpy-test-suite (test_Fbase.py, test_Reagent.py).
"""

import pytest

import cbmpy
from cbmpy import CBModel

SBO_TERM = 'SBO:0000176'


# -- SBO terms -----------------------------------------------------------------


@pytest.mark.parametrize('component', ['reactions', 'species', 'compartments'])
def test_sbo_term_set_and_get(core_model, component):
    objects = getattr(core_model, component)
    for obj in objects:
        obj.setSBOterm(SBO_TERM)
    assert [obj.getSBOterm() for obj in objects] == [SBO_TERM] * len(objects)


@pytest.mark.parametrize('component', ['reactions', 'species', 'compartments'])
def test_sbo_term_survives_fbc_v2_round_trip(core_model, component, tmp_path):
    for obj in getattr(core_model, component):
        obj.setSBOterm(SBO_TERM)
    cbmpy.writeSBML3FBCV2(core_model, 'sbo.xml', directory=str(tmp_path))

    reread = cbmpy.readSBML3FBC(str(tmp_path / 'sbo.xml'), xoptions={'validate': True})

    objects = getattr(reread, component)
    assert objects
    assert all(obj.getSBOterm() == SBO_TERM for obj in objects)


# -- parameters and reagents -------------------------------------------------------


def test_parameter_create_and_get(core_model):
    core_model.addParameter(CBModel.Parameter('par1', 1.0, 'parameter1', True))

    par = core_model.getParameter('par1')
    assert par.getId() == 'par1'
    assert par.getName() == 'parameter1'
    assert par.getValue() == 1.0
    assert par.constant is True


def test_reagent_coefficient_set(core_model):
    reaction = core_model.getReaction('R01')
    substrate = reaction.getReagentWithSpeciesRef('X0')
    product = reaction.getReagentWithSpeciesRef('A')

    substrate.setCoefficient(-10.0)
    product.setCoefficient(10.0)

    assert reaction.getReagentWithSpeciesRef('X0').getCoefficient() == -10.0
    assert reaction.getReagentWithSpeciesRef('A').getCoefficient() == 10.0


def test_reagent_coefficient_from_parameter(core_model):
    par_sub = CBModel.Parameter('par1', -10.0, 'parameter1', True)
    par_prod = CBModel.Parameter('par2', 10.0, 'parameter1', True)
    core_model.addParameter(par_sub)
    core_model.addParameter(par_prod)
    reaction = core_model.getReaction('R01')

    reaction.getReagentWithSpeciesRef('X0').setCoefficient(par_sub)
    reaction.getReagentWithSpeciesRef('A').setCoefficient(par_prod)

    assert reaction.getReagentWithSpeciesRef('X0').getCoefficient() == -10.0
    assert reaction.getReagentWithSpeciesRef('A').getCoefficient() == 10.0


def test_reaction_reagents(core_model):
    reaction = core_model.getReaction('R01')
    assert [(r.getSpecies(), r.getCoefficient()) for r in reaction.reagents] == [
        ('X0', -1.0),
        ('A', 1.0),
    ]
    assert reaction.reversible is False


# -- bounds ----------------------------------------------------------------------


def test_reaction_bounds_get(core_model):
    assert core_model.getReactionBounds('R01') == ('R01', 0.0, 1.0, None)
    assert core_model.getReactionLowerBound('R02') == -1000.0
    assert core_model.getReactionUpperBound('R02') == 1000.0


def test_reaction_bounds_set(core_model):
    core_model.setReactionBounds('R01', -2.0, 3.0)
    assert core_model.getReactionBounds('R01')[1:3] == (-2.0, 3.0)

    core_model.setReactionLowerBound('R01', 0.5)
    core_model.setReactionUpperBound('R01', 0.75)
    assert core_model.getReactionBounds('R01')[1:3] == (0.5, 0.75)


# -- structure ---------------------------------------------------------------------


def test_clone_is_independent(core_model):
    copy = core_model.clone()
    copy.setReactionBounds('R01', 0.0, 5.0)
    copy.getReaction('R02').setSBOterm(SBO_TERM)

    assert core_model.getReactionBounds('R01')[1:3] == (0.0, 1.0)
    assert core_model.getReaction('R02').getSBOterm() != SBO_TERM


def test_delete_reaction(core_model):
    n_before = len(core_model.reactions)
    core_model.deleteReactionAndBounds('R26')

    assert len(core_model.reactions) == n_before - 1
    assert 'R26' not in core_model.getReactionIds()
    assert core_model.getReaction('R26') is None


def test_exchange_reactions(core_model):
    assert sorted(core_model.getExchangeReactionIds()) == ['R01', 'R25', 'R26']


def test_compartments(core_model):
    assert core_model.getCompartmentIds() == ['Cell']


def test_gene_association(ecoli_model):
    assert ecoli_model.getGPRforReaction('R_PGI').getAssociationStr() == 'G_b4025'
