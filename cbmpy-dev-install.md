# Install CBMPy, with MiniConda and CPLEX

## Python environment
Install miniconda from: https://www.anaconda.com/docs/getting-started/miniconda/main

When using any CPLEX 22.1.2 or newer with DOCPLEX (recommended)
- `conda create -n cbmpy python=3.12 ipython pip wheel numpy scipy matplotlib`

Or alternatively when using CPLEX 22.1.1 (not recommended)
- `conda create -n cbmpy python=3.10 ipython pip wheel numpy scipy matplotlib`

Then activate your conda evironment with:
- `conda activate cbmpy`
- `pip install python-libsbml xlrd xlwt biopython xlsxwriter`

## Install Solver
CPLEX can be installed but is limited in functionality, install CPLEX 22.1.2 or newer (recommended) or use the CPLEX 22.1.11 with Python 3.10 workaround (not recommended)

### With CPLEX 22.1.2 and Python 3.12
Download and install: `cplex_studio2212.win_x86_64.exe` 
- https://academic.ibm.com/a2mt/downloads/data_science#/
- https://academic.ibm.com/a2mt/downloads/data_science?cardID=52

If necessary activate your CBMPy environment: `conda activate cbmpy` 
- `pip install cplex docplex`

Point docplex to your CPLEX studio 22.1.2 base directory
- `docplex config --upgrade c:\...\CPLEX_Studio2212\`

Note if you get an error message similar to:
```bash
ERROR: unable to determine COS architecture mneumonic by searching for cplex2220.dll in C:\...\CPLEX_Studio2212\cplex\bin. Please check your COS installation
```
go to the the `\CPLEX_Studio2212\cplex\bin\x64_win64` and copy the `cplex2212.dll` file to `cplex2220.dll`

### Using old cplex 22.1.1 and Python 3.10 (not recommmended)
- `cd CPLEX_Studio2212\cplex\python\3.10\x64_win64`
- `pip install .`

## Install CBMPy
If necessary activate your CBMPy environment: `conda activate cbmpy` 

### With git installed
```bash
git clone https://github.com/bgoli/cbmpy.git
cd cbmpy
```
To switch to the latest and greatest branch 
```bash
git checkout dev
git status
```
In either case you can now install CBMPy2
```bash
pip install .
```

## Test installation

If necessary activate your new conda environment and open a python console, like ipython:
```bash
conda activate cbmpy
ipython
```

Import CBMPy, load and test the built-in test model
```python
import cbmpy
cmod = cbmpy.readSBML3FBC('cbmpy_test_ecoli')
cbmpy.doFBA(cmod)
```
```bash
Solution available (status=optimal) type: 1
Model is optimal

analyzeModel objective value: 0.9219480949672006

Out[3]: 0.9219480949672006
```