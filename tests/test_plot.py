"""
Smoke tests for CBPlot (matplotlib output of FVA results).
"""

import pytest

matplotlib = pytest.importorskip('matplotlib')
matplotlib.use('Agg')

from matplotlib import pyplot  # noqa: E402
import numpy  # noqa: E402

from cbmpy import CBPlot, CBSolver  # noqa: E402


def test_plot_flux_variability_skips_nan_values(tmp_path):
    """A NaN FBA value drops the row; a NaN min or max drops only that side of the bar."""
    nan = numpy.nan
    # columns: fba value, reduced cost, min, max, span, min status, max status
    data = numpy.array(
        [
            [1.0, 0.0, 0.0, 3.0, 3.0, 1, 1],  # both sides: bar from 0 to 3
            [1.0, 0.0, nan, 4.0, nan, 1, 1],  # no min: bar from 1 to 4
            [1.0, 0.0, -1.0, nan, nan, 1, 1],  # no max: bar from -1 to 1
            [nan, 0.0, 0.0, 2.0, nan, 1, 1],  # no FBA value: no bar
        ]
    )
    names = ['R_both', 'R_nomin', 'R_nomax', 'R_nofba']
    try:
        CBPlot.plotFluxVariability(
            data, names, 'nan_fva', work_dir=str(tmp_path), autoclose=False, fluxval=False
        )
        bars = pyplot.gcf().gca().patches
        ends = [y for b in bars for y in (b.get_y(), b.get_y() + b.get_height())]
        assert ends == pytest.approx([0.0, 3.0, 1.0, 4.0, -1.0, 1.0])
        labels = [t.get_text() for t in pyplot.gca().get_xticklabels()]
        assert labels == ['R_both', 'R_nomin', 'R_nomax']
    finally:
        pyplot.close('all')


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
