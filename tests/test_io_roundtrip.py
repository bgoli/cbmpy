"""
Write-then-read round trips for the model file formats cbmpy supports.
"""

import os

import pytest

import cbmpy
from cbmpy import CBTools, CBXML

SBML3_WRITERS = {
    'fbc_v2': (cbmpy.writeSBML3FBCV2, 'L3V1FBC2'),
    'fbc_v3': (cbmpy.writeSBML3FBCV3, 'L3V1FBC3'),
}


def bounds(model):
    return {rid: model.getReactionBounds(rid)[1:3] for rid in model.getReactionIds()}


def assert_same_model(original, reread):
    assert reread.getReactionIds() == original.getReactionIds()
    assert sorted(reread.getSpeciesIds()) == sorted(original.getSpeciesIds())
    assert bounds(reread) == bounds(original)
    assert (
        reread.getActiveObjective().getFluxObjectiveReactions()
        == original.getActiveObjective().getFluxObjectiveReactions()
    )
    assert reread.getActiveObjective().operation == original.getActiveObjective().operation


# -- SBML3 FBC ---------------------------------------------------------------------


@pytest.mark.parametrize('fmt', sorted(SBML3_WRITERS))
def test_sbml3_round_trip_core(core_model, fmt, tmp_path):
    writer, version_tag = SBML3_WRITERS[fmt]
    writer(core_model.clone(), 'core.xml', directory=str(tmp_path))
    path = str(tmp_path / 'core.xml')

    assert CBXML.sbml_fileFindVersion(path)[0] == version_tag
    assert_same_model(core_model, cbmpy.readSBML3FBC(path))


@pytest.mark.slow
def test_sbml3_round_trip_ecoli_keeps_genes(ecoli_model, tmp_path):
    cbmpy.writeSBML3FBCV2(ecoli_model.clone(), 'ecoli.xml', directory=str(tmp_path))
    reread = cbmpy.readSBML3FBC(str(tmp_path / 'ecoli.xml'))

    assert_same_model(ecoli_model, reread)
    assert sorted(reread.getGeneIds()) == sorted(ecoli_model.getGeneIds())
    assert reread.getGPRforReaction('R_PGI').getAssociationStr() == 'G_b4025'


@pytest.mark.parametrize('fmt', sorted(SBML3_WRITERS))
def test_sbml3_round_trip_keeps_fba_optimum(core_model, fmt, tmp_path, cplex, reference):
    writer, _ = SBML3_WRITERS[fmt]
    writer(core_model.clone(), 'core.xml', directory=str(tmp_path))
    reread = cbmpy.readSBML3FBC(str(tmp_path / 'core.xml'))

    assert cplex.fba(reread) == pytest.approx(reference['cbmpy_test_core']['fba']['CPLEX'])


@pytest.mark.xfail(
    strict=True,
    reason='known bug (Wing T7): the SBML writer adds an empty quadratic_objective annotation',
)
def test_writing_does_not_change_the_model(core_model, tmp_path):
    objective_annotation = dict(core_model.getActiveObjective().annotation)
    cbmpy.writeSBML3FBCV2(core_model, 'core.xml', directory=str(tmp_path))
    assert core_model.getActiveObjective().annotation == objective_annotation


@pytest.mark.xfail(
    strict=True,
    raises=IndexError,
    reason='known bug (Wing T7): FBC v3 read fails on an empty quadratic_objective annotation',
)
def test_fbc_v3_after_v2_write(core_model, tmp_path):
    cbmpy.writeSBML3FBCV2(core_model, 'v2.xml', directory=str(tmp_path))
    cbmpy.writeSBML3FBCV3(core_model, 'v3.xml', directory=str(tmp_path))
    assert_same_model(core_model, cbmpy.readSBML3FBC(str(tmp_path / 'v3.xml')))


# -- COBRA SBML --------------------------------------------------------------------


@pytest.mark.slow
@pytest.mark.xfail(
    strict=True,
    reason='known bug (Wing T9): the COBRA export writes LOWER_BOUND=INF and no UPPER_BOUND',
)
def test_cobra_round_trip(core_model, tmp_path, monkeypatch):
    # writeCOBRASBML only works in the current directory (Wing T8)
    monkeypatch.chdir(tmp_path)
    cbmpy.writeCOBRASBML(core_model.clone(), 'cobra.xml')
    assert CBXML.sbml_fileFindVersion('cobra.xml')[0] == 'COBRA'

    reread = cbmpy.readCOBRASBML(
        'cobra.xml', work_dir=str(tmp_path), output_dir=str(tmp_path), delete_intermediate=True
    )
    assert_same_model(core_model, reread)


# -- other formats -----------------------------------------------------------------


def test_pickle_round_trip(core_model, tmp_path):
    expected = core_model.clone()
    CBTools.storeObj(core_model, str(tmp_path / 'core'))
    reread = CBTools.loadObj(str(tmp_path / 'core.dat'))
    assert_same_model(expected, reread)


@pytest.mark.xfail(
    strict=True,
    raises=TypeError,
    reason='known bug (Wing T10): Model.__getstate__ clears the global id store of the live model',
)
def test_pickling_leaves_model_usable(core_model, tmp_path):
    CBTools.storeObj(core_model, str(tmp_path / 'core'))
    assert core_model.getReactionBounds('R01') == ('R01', 0.0, 1.0, None)


def test_serialize_round_trip(core_model):
    data = core_model.serialize()
    assert isinstance(data, bytes)
    assert_same_model(core_model, cbmpy.deSerialize(data))


def test_excel97_export(core_model, tmp_path):
    cbmpy.writeModelToExcel97(core_model, str(tmp_path / 'core'))
    assert (tmp_path / 'core.xls').stat().st_size > 0


def test_fva_csv_export(core_model, tmp_path, cplex):
    data, names = cbmpy.CBSolver.cplx_FluxVariabilityAnalysis(core_model, quiet=True)
    cbmpy.writeFVAtoCSV(data, names, 'core', Dir=str(tmp_path))

    written = [f for f in os.listdir(str(tmp_path)) if f.endswith('.csv')]
    assert len(written) == 1
    lines = (tmp_path / written[0]).read_text().splitlines()
    assert len(lines) == len(names) + 1  # header + one row per reaction
