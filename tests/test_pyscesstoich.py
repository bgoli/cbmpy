"""
Tests for cbmpy.PyscesStoich (PySCeS stoichiometric analysis).

The module is not used by the rest of cbmpy; these tests make sure it at
least imports and runs under current NumPy / SciPy (it used to rely on the
removed scipy.* NumPy aliases and MachAr).
"""

import numpy
import pytest

import cbmpy.PyscesStoich as PyscesStoich


def test_stoich_init_sets_precision():
    s = PyscesStoich.Stoich(numpy.array([[1.0, -1.0], [0.0, 1.0]]))
    assert s.stoichiometric_analysis_fp_zero == pytest.approx(
        numpy.finfo(float).eps * 2.0e4
    )
    assert s.nmatrix_col == (0, 1)
    assert s.nmatrix_row == (0, 1)


def test_analyse_k_and_l_linear_chain():
    # X0 -> S1 -> S2 -> : rank 2, one steady-state flux mode, no moieties
    N = numpy.array([[1.0, -1.0, 0.0], [0.0, 1.0, -1.0]])
    s = PyscesStoich.Stoich(N)
    s.AnalyseK()
    s.AnalyseL()
    assert s.kmatrix.shape == (3, 1)
    assert numpy.allclose(N @ s.kmatrix, 0.0)
    assert not numpy.allclose(s.kmatrix, 0.0)
    assert s.lmatrix.shape == (2, 2)
    assert numpy.allclose(s.lmatrix, numpy.identity(2))


def test_analyse_l_detects_conserved_moiety():
    # S1 <-> S2 in a closed system: S1 + S2 is conserved
    N = numpy.array([[-1.0, 1.0], [1.0, -1.0]])
    s = PyscesStoich.Stoich(N)
    s.AnalyseK()
    s.AnalyseL()
    assert s.kmatrix.shape == (2, 1)
    assert numpy.allclose(N @ s.kmatrix, 0.0)
    assert s.lmatrix.shape == (2, 1)
    assert s.conservation_matrix.shape == (1, 2)
    assert numpy.allclose(s.conservation_matrix @ N, 0.0)


def test_svd_rank_check_runs():
    s = PyscesStoich.Stoich(numpy.array([[-1.0, 1.0], [1.0, -1.0]]))
    s.AnalyseK()
    s.AnalyseL()
    s.SVD_Rank_Check()
