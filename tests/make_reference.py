"""
Regenerate tests/data/reference.json, the expected values the test suite checks
the built-in models against.

Usage (from the repository root, in an environment with CPLEX):

    python tests/make_reference.py            # CPLEX values
    python tests/make_reference.py --glpk     # also GLPK values

Review the diff of reference.json before committing it: the tests trust these
numbers. GLPK is opt-in because, with swiglpk 5.0, glpk_analyzeModel aborts the
Python process inside the GLPK library.
"""

import argparse
import json
import os
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TESTS_DIR))  # use cbmpy from this checkout

import cbmpy  # noqa: E402
from cbmpy import CBSolver  # noqa: E402

REFERENCE_FILE = os.path.join(TESTS_DIR, 'data', 'reference.json')
DIGITS = 9

# FVA on the whole ecoli model is slow; these reactions cover uptake/secretion,
# central carbon metabolism, ATP synthase and the objective.
ECOLI_FVA_REACTIONS = [
    'R_BIOMASS_Ecoli',
    'R_EX_glc__D_e',
    'R_EX_o2_e',
    'R_EX_co2_e',
    'R_EX_ac_e',
    'R_EX_nh4_e',
    'R_EX_pi_e',
    'R_EX_h2o_e',
    'R_PGI',
    'R_PFK',
    'R_CS',
    'R_ATPS4r',
]

FVA_REACTIONS = {'cbmpy_test_core': None, 'cbmpy_test_ecoli': ECOLI_FVA_REACTIONS}

BACKENDS = {
    'CPLEX': ('cplx_analyzeModel', 'cplx_FluxVariabilityAnalysis'),
    'GLPK': ('glpk_analyzeModel', 'glpk_FluxVariabilityAnalysis'),
}


def load(name):
    return cbmpy.readSBML3FBC(name, xoptions={'validate': False})


def model_facts(model):
    objective = model.getActiveObjective()
    return {
        'reactions': len(model.reactions),
        'species': len(model.species),
        'genes': len(model.getGeneIds()),
        'objective': objective.getId(),
        'objective_reactions': objective.getFluxObjectiveReactions(),
    }


def solve(name, solver):
    fba_name, fva_name = BACKENDS[solver]
    fba = getattr(CBSolver, fba_name)(load(name), quiet=True)
    selected = FVA_REACTIONS[name]
    model = load(name)
    if selected is not None:
        missing = [r for r in selected if r not in model.getReactionIds()]
        assert not missing, 'reactions not in {}: {}'.format(name, missing)
    data, names = getattr(CBSolver, fva_name)(model, selected_reactions=selected, quiet=True)
    fva = {
        rid: [round(float(row[2]), DIGITS), round(float(row[3]), DIGITS)]
        for rid, row in zip(names, data)
    }
    return round(float(fba), DIGITS), fva


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--glpk', action='store_true', help='also record GLPK values')
    args = parser.parse_args()

    solvers = ['CPLEX'] + (['GLPK'] if args.glpk else [])
    for solver in solvers:
        if solver not in CBSolver.__AVAILABLE_SOLVERS__:
            sys.exit('{} is not installed'.format(solver))

    reference = {
        '_about': {
            'made_by': 'tests/make_reference.py',
            'cbmpy_version': cbmpy.__version__,
            'solvers': solvers,
            'fva': 'min/max per reaction at 100% of the FBA optimum',
        }
    }
    for name in ('cbmpy_test_core', 'cbmpy_test_ecoli'):
        entry = model_facts(load(name))
        entry['fva_reactions'] = FVA_REACTIONS[name]
        entry['fba'] = {}
        entry['fva'] = {}
        for solver in solvers:
            entry['fba'][solver], entry['fva'][solver] = solve(name, solver)
        reference[name] = entry

    os.makedirs(os.path.dirname(REFERENCE_FILE), exist_ok=True)
    with open(REFERENCE_FILE, 'w') as fh:
        json.dump(reference, fh, indent=2, sort_keys=True)
        fh.write('\n')
    print('wrote {}'.format(REFERENCE_FILE))


if __name__ == '__main__':
    main()
