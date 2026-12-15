"""
Smoke tests for CBPlot (matplotlib output of FVA results).
"""

import pytest

matplotlib = pytest.importorskip('matplotlib')
matplotlib.use('Agg')

from matplotlib import pyplot  # noqa: E402

from cbmpy import CBPlot, CBSolver  # noqa: E402


def test_plot_flux_variability_writes_image(cplex, core_model, tmp_path):
    data, names = CBSolver.cplx_FluxVariabilityAnalysis(core_model, quiet=True)
    try:
        CBPlot.plotFluxVariability(
            data, names, 'core_fva', work_dir=str(tmp_path), autoclose=False
        )
        out = tmp_path / 'core_fva.png'
        assert out.is_file() and out.stat().st_size > 0

        ax = pyplot.gcf().gca()
        bars = ax.patches
        assert len(bars) > 0
        # bars are edge-aligned, so each tick label sits at its bar's centre
        centres = [b.get_x() + b.get_width() / 2.0 for b in bars]
        assert list(ax.get_xticks()) == pytest.approx(centres)
    finally:
        pyplot.close('all')
