from datasets import load_dataset

from swebench.harness.constants import SWEbenchInstance, MAP_REPO_VERSION_TO_SPECS
from swebench.harness.test_spec import replace_uninstallable_packages_requirements_txt
from swebench.harness.utils import get_environment_yml, get_requirements


def make_env_script_list(instance: SWEbenchInstance, specs: dict, env_name: str) -> list[str]:
    """
    Creates the list of commands to set up the conda environment for testing.
    This is the setup script for the environment image.

    Returns:
        list[str]: List of commands to set up the conda environment
    """
    HEREDOC_DELIMITER = "EOF_59812759871"
    reqs_commands = []
    # Create conda environment according to install instructinos
    pkgs = specs.get("packages", "")
    if pkgs == "requirements.txt":
        # Create environment
        cmd = f"conda create --prefix ./env python={specs['python']} -y"
        reqs_commands.append(cmd)

        # Install dependencies
        reqs = replace_uninstallable_packages_requirements_txt(get_requirements(instance))
        path_to_reqs = "$HOME/requirements.txt"
        reqs_commands.append(
            f"(cat <<'{HEREDOC_DELIMITER}' > {path_to_reqs}\n{reqs}\n{HEREDOC_DELIMITER}\n)"
        )
        cmd = f"conda activate ./env && python -m pip install -r {path_to_reqs}"
        reqs_commands.append(cmd)
        reqs_commands.append(f"rm {path_to_reqs}")
    elif pkgs == "environment.yml":
        # Create environment from yml
        reqs = get_environment_yml(instance, env_name)
        path_to_reqs = "environment.yml"
        reqs_commands.append(
            f"(cat <<'{HEREDOC_DELIMITER}' > {path_to_reqs}\n{reqs}\n{HEREDOC_DELIMITER}\n)"
        )
        if "no_use_env" in specs and specs["no_use_env"]:
            # `conda create` based installation
            cmd = f"conda create -c conda-forge --prefix ./env python={specs['python']} -y"
            reqs_commands.append(cmd)

            # Install dependencies
            cmd = f"conda env update -f {path_to_reqs} --prefix ./env"
            reqs_commands.append(cmd)
        else:
            # `conda env create` based installation
            cmd = f"conda env create --file {path_to_reqs} --prefix ./env"
            reqs_commands.append(cmd)

            cmd = f"conda activate ./env && conda install python={specs['python']} -y"
            reqs_commands.append(cmd)

        # Remove environment.yml
        reqs_commands.append(f"rm {path_to_reqs}")
    else:
        # Create environment + install dependencies
        cmd = f"conda create --prefix ./env python={specs['python']} {pkgs} -y"
        reqs_commands.append(cmd)

    reqs_commands.append("conda activate ./env")

    return reqs_commands


def create_instance_script(instance):
    repo = instance["repo"]
    version = instance["version"]
    specs = MAP_REPO_VERSION_TO_SPECS[repo][version]
    pkgs = specs.get("packages", "")
    if pkgs == "requirements.txt" or pkgs == "environment.yml":
        pkgs = ""
    reqs_commands = [
        '[ ! -d "./env" ]',
        'eval "$(conda shell.bash hook)"',
    ]
    cmd = make_env_script_list(instance, specs, "env")
    reqs_commands += cmd

    # Install additional packages if specified
    if "pip_packages" in specs:
        pip_packages = " ".join(specs["pip_packages"])
        cmd = f"python -m pip install {pip_packages}"
        reqs_commands.append(cmd)

    if "pre_install" in specs:
        for pre_install in specs["pre_install"]:
            reqs_commands.append(pre_install)

    if "install" in specs:
        reqs_commands.append(specs["install"])

    reqs_commands.append("conda deactivate")
    print("cd /app/codemie-repos/swe-bench/" + instance["instance_id"])
    print(" && ".join(reqs_commands))


instances = load_dataset("princeton-nlp/SWE-bench_Verified")
for i in instances["test"]:
    print("source ~/miniconda3/etc/profile.d/conda.sh")
    create_instance_script(i)
