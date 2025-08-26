# init conda

Scripts to set up Miniconda and create conda environments for multiple SWEBench repositories.

## Contents

- `init_conda/installconda.sh`: Script to install Miniconda
- `init_repos.py`: Python script to generate a bash script for creating conda environments

## Usage

Follow these steps to set up your conda environments:

1. Install Miniconda:
   ```
   bash init_conda/installconda.sh
   ```

2. Generate the initialization script for repositories:
   ```
   pip install swebench==2.1.7
   python ./init_repos.py > init_repos.sh
   ```

3. Run the generated script to create conda environments:
   ```
   bash init_repos.sh
   ```

## How it works

1. The `installconda.sh` script installs Miniconda on your system.
2. The `init_repos.py` script generates a bash script (`init_repos.sh`) that creates conda environments for all specified repositories.
3. Running `init_repos.sh` sets up the conda environments based on the generated script.

## Note
Automatic script fails for the following repositories

```
astropy__astropy-7671
astropy__astropy-7336
astropy__astropy-7606
astropy__astropy-7166
```
It works in during the SWE Bench docker images build, but does not on our test pod. The problem needs to be investigated.

Meanwhile you can create conda envs for these repos manually using the script below
```
[ ! -d "./env" ]  
eval "$(conda shell.bash hook)"  
conda create --prefix ./env python=3.6 -y  
conda activate ./env  
python -m pip install attrs==17.3.0 exceptiongroup==0.0.0a0 execnet==1.5.0 hypothesis==3.44.2 cython==0.27.3 jinja2==2.10 MarkupSafe==1.0 numpy==1.16.0 packaging==16.8 pluggy==0.6.0 psutil==5.4.2 pyerfa==1.7.0 pytest-arraydiff==0.1 pytest-astropy-header==0.1 pytest-astropy==0.2.1 pytest-cov==2.5.1 pytest-doctestplus==0.1.2 pytest-filter-subpackage==0.1 pytest-forked==0.2 pytest-mock==1.6.3 pytest-openfiles==0.2.0 pytest-remotedata==0.2.0 pytest-xdist==1.20.1 pytest==3.3.1 PyYAML==3.12 sortedcontainers==1.5.9 tomli==0.2.0 
python -m pip install setuptools==38.2.4
python -m pip install -e .[test] --verbose  
conda deactivate
```
