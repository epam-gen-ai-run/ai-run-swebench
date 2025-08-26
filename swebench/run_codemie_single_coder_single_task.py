from datasets import load_dataset

from logger.logger import LOGGER
from codemie_api.index import Index
from vars.agents_vars import CODER
from vars.file_system_setting_vars import FILE_SYSTEM_SETTING, REPO_BASE_PATH
from vars.project_vars import SWE_PROJECT
from vars.system_vars import HOST, HEADERS


def main():
    dataset = load_dataset("yepas/swe-verified-25")["train"]

    # Define the instance_id you're looking for
    target_instance_id = "django__django-14500"

    # Filter the dataset to find the row with the specified instance_id
    issue = [record for record in dataset if record["instance_id"] == target_instance_id][0]
    instance_id = issue["instance_id"]
    repo_path = issue["repo"].replace("/", "__")
    link = "https://github.com/swe-bench/" + repo_path
    base_commit = issue["base_commit"]
    task = f"{issue['problem_statement']}\n\n"

    index = Index(
        host=HOST,
        headers=HEADERS,
        project=SWE_PROJECT,
        name=instance_id,
        link=link,
        base_commit=base_commit,
    )
    CODER.set_index(index)
    FILE_SYSTEM_SETTING.set_root_dir(f"{REPO_BASE_PATH}/{instance_id}")
    resp = CODER.ask(task)
    LOGGER.info(resp)


if __name__ == "__main__":
    main()
