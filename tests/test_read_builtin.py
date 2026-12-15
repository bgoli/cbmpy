"""
Tests for reading the built-in models with cbmpy.readSBML3FBC.
"""

import numpy
import pytest
import scipy.sparse

import cbmpy


@pytest.mark.parametrize(
    'nmatrix_type, array_type',
    [('numpy', numpy.ndarray), ('scipy_csr', scipy.sparse.csr_matrix), (None, None)],
)
def test_stoichiometric_matrix_type(nmatrix_type, array_type):
    model = cbmpy.readSBML3FBC(
        'cbmpy_test_core', xoptions={'validate': False, 'nmatrix_type': nmatrix_type}
    )
    if array_type is None:
        assert model.N is None
    else:
        assert isinstance(model.N.array, array_type)


def test_stoichiometric_matrix_shape(builtin_model):
    """N has a row per non-boundary species and a column per reaction."""
    name, model = builtin_model
    internal_species = [s.getId() for s in model.species if not s.is_boundary]

    assert model.N.array.shape == (len(internal_species), len(model.reactions))
    assert sorted(model.N.row) == sorted(internal_species)
    assert sorted(model.N.col) == sorted(model.getReactionIds())


def test_load_model_detects_written_file(core_model, tmp_path):
    cbmpy.writeSBML3FBCV2(core_model, 'core.xml', directory=str(tmp_path))
    loaded = cbmpy.loadModel(str(tmp_path / 'core.xml'))
    assert loaded.getReactionIds() == core_model.getReactionIds()


def test_builtin_model_matches_reference(builtin_model, reference):
    name, model = builtin_model
    expected = reference[name]
    objective = model.getActiveObjective()

    assert len(model.reactions) == expected['reactions']
    assert len(model.species) == expected['species']
    assert len(model.getGeneIds()) == expected['genes']
    assert objective.getId() == expected['objective']
    assert objective.getFluxObjectiveReactions() == expected['objective_reactions']


def test_builtin_load_leaves_later_file_reads_working(tmp_path):
    """Loading a built-in model must not change how later reads treat a file name.

    readSBML3FBC used to share a mutable default ``xoptions`` dict and set
    ``read_model_string`` in it when loading a built-in model, so every later call
    that relied on the default parsed the file name as SBML text.
    """
    core = cbmpy.readSBML3FBC('cbmpy_test_core')
    cbmpy.writeSBML3FBCV2(core, 'core.xml', directory=str(tmp_path))

    from_file = cbmpy.readSBML3FBC(str(tmp_path / 'core.xml'))

    assert from_file is not None
    assert from_file.getReactionIds() == core.getReactionIds()


def test_caller_xoptions_are_not_modified():
    options = {'validate': False}
    cbmpy.readSBML3FBC('cbmpy_test_core', xoptions=options)
    assert options == {'validate': False}
