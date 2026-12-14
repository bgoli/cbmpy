"""
Regression tests for code paths that used Python 2 (or NumPy 1) only APIs.

Each test runs a line that used to raise in Python 3 / NumPy 2: ``__div__``,
``has_key``, ``it.next()``, ``izip_longest``, ``httplib``, ``numpy.NaN``.
"""

import itertools
from fractions import Fraction

import http.client

from cbmpy import CBMultiCore, CBNetDB, PyscesSED
from cbmpy.fluxmodules import sparserationals


def test_sparse_matrix_true_division():
    m = sparserationals.Matrix([[2, 4], [6, 8]])

    half = m / 2

    assert isinstance(half, sparserationals.Matrix)
    assert half == sparserationals.Matrix([[1, 2], [3, 4]])
    assert m == sparserationals.Matrix([[2, 4], [6, 8]])  # / does not modify


def test_sparse_matrix_in_place_division():
    m = sparserationals.Matrix([[1, 3]])
    m /= 3
    assert m == sparserationals.Matrix([[Fraction(1, 3), 1]])


def test_sparse_matrix_slicing_and_assignment():
    m = sparserationals.Matrix([[1, 2, 3], [4, 5, 6]])

    assert m[:, ::-1] == sparserationals.Matrix([[3, 2, 1], [6, 5, 4]])
    m[0, 1] = 7
    assert m.toNumpy().tolist() == [[1, 7, 3], [4, 5, 6]]


def test_revslice():
    assert sparserationals.revslice(4, (0, 10, 2)) == 2
    assert sparserationals.revslice(3, (0, 10, 2)) is None
    assert sparserationals.revslice(7, (9, -1, -1)) == 2
    assert sparserationals.revslice(1, (0, 10, 0)) is None


def test_sed_data_generator_ids_count_up():
    sed = PyscesSED.SED.__new__(PyscesSED.SED)  # skip __init__'s web-service probe
    sed.cntr = itertools.count()
    sed.datagens = {}

    sed.addDataGenerator('Time', 'task1')
    sed.addDataGenerator('A', 'task1')

    assert sed.datagens['dg_task1_time']['varId'] == 'time_0'
    assert sed.datagens['dg_task1_A']['varId'] == 'A_1'


def test_multicore_grouper():
    assert list(CBMultiCore.grouper(2, 'abcde', 'x')) == [
        ('a', 'b'),
        ('c', 'd'),
        ('e', 'x'),
    ]


def test_rest_client_connect_uses_http_client():
    client = CBNetDB.RESTClient()
    client.Connect('example.invalid')  # HTTPConnection does not connect until a request

    assert isinstance(client.conn, http.client.HTTPConnection)
    assert client.CONNECTED is True
    assert 'example.invalid' in client.GetLog()


def test_numpy_2_names():
    """The NumPy aliases removed in 2.0 must not be used anywhere in cbmpy."""
    import pathlib
    import re

    pkg = pathlib.Path(sparserationals.__file__).resolve().parents[1]
    removed = re.compile(r'\bnumpy\.(NaN|Inf|NINF|PINF|alltrue|sometrue|float_|complex_)\b')
    hits = []
    for path in pkg.rglob('*.py'):
        for n, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
            if removed.search(line) and not line.lstrip().startswith('#'):
                hits.append('{}:{}'.format(path.name, n))
    assert hits == []
