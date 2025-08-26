#!/usr/bin/env python3

"""This python script is designed to run inference on a dataset using CodeMie backend.
It sorts instances by length and continually writes the outputs to a specified file,
so that the script can be stopped and restarted without losing progress.
"""

import json
import time
import numpy as np
import os
from argparse import ArgumentParser
from datasets import load_dataset, load_from_disk
from pathlib import Path
from tqdm.auto import tqdm
from string import Template
from logger.logger import LOGGER
from post_processing import get_diff, git_reset
from codemie_api.index import Index
from vars.agents_vars import SINGLE_AGENT
from vars.file_system_setting_vars import FILE_SYSTEM_SETTING, REPO_BASE_PATH
from vars.project_vars import SWE_PROJECT
from vars.system_vars import HOST, HEADERS
from resultcheck.rating import rate_result


def codemie_inference(test_dataset, output_file, existing_ids, reset_changes_after):
    """
    Runs inference on a dataset using the codemie API.

    Args:
    test_dataset (datasets.Dataset): The dataset to run inference on.
    output_file (str): The path to the output file.
    existing_ids (set): A set of ids that have already been processed.
    """
    basic_args = {
        "model_name_or_path": "EPAM",
    }
    print(f"Filtered to {len(test_dataset)} instances")
    with open(output_file, "a+") as f:
        for datum in tqdm(test_dataset, desc="Inference"):
            instance_id = datum["instance_id"]
            base_commit = datum["base_commit"]
            if instance_id in existing_ids:
                continue
            output_dict = {"instance_id": instance_id}
            output_dict.update(basic_args)
            # output_dict["text"] = f"{datum['problem_statement']}\n\n"

            repo_path = datum["repo"].replace("/", "__")
            link = "https://github.com/swe-bench/" + repo_path

            max_attempts = 3
            attempt = 0
            error_prefixes = (
                "AI Agent run failed with error",
                "Agent stopped due to iteration limit"
            )
            while attempt < max_attempts:
                git_reset(instance_id, REPO_BASE_PATH, base_commit)
                completion = resolve_task(
                    text=f"{datum['problem_statement']}\n\n",
                    instance_id=instance_id,
                    link=link,
                    base_commit=datum["base_commit"],
                )
                if not any(completion["response"].startswith(prefix) for prefix in error_prefixes):
                    break
                LOGGER.warning(
                    f"Attempt {attempt + 1} failed for {instance_id} - {completion["response"]}")
                attempt += 1
                if attempt < max_attempts:  # Don't wait after the last attempt                                            
                    time.sleep(200)

            output_dict["full_output"] = completion
            output_dict["model_patch"] = get_diff(instance_id, REPO_BASE_PATH)
            output_dict["rating"] = rate_result(instance=datum)
            if reset_changes_after:
                git_reset(instance_id, REPO_BASE_PATH, base_commit)
            print(json.dumps(output_dict), file=f, flush=True)
            existing_ids.add(instance_id)


msg_template = Template("""I've uploaded a python code repository to the file system. Consider the following PR description:

<pr_description>
$pr_description
</pr_description>

Can you help me implement the necessary changes to the repository so that the requirements specified in the <pr_description> are met?
I've already taken care of all changes to any of the test files described in the <pr_description>. This means you DON'T have to modify the testing logic or any of the tests in any way!
Your task is to make the minimal changes to non-tests files to ensure the <pr_description> is satisfied.

Follow these steps to resolve the issue:
1. As a first step, it might be a good idea to explore the repo to familiarize yourself with its structure.
2. Create a script to reproduce the error and execute it with `python <filename.py>` using the CommandLineTool, to confirm the error
3. Edit the sourcecode of the repo to resolve the issue
4. Rerun your reproduce script and confirm that the error is fixed!
5. Think about edgecases and make sure your fix handles them as well

Your thinking should be thorough and so it's fine if it's very long.""")


def resolve_task(text, instance_id, link, base_commit):
    # index = Index(
    #     host=HOST,
    #     headers=HEADERS,
    #     project=SWE_PROJECT,
    #     name=instance_id,
    #     link=link,
    #     base_commit=base_commit,
    # )
    # SINGLE_AGENT.set_index(index)
    FILE_SYSTEM_SETTING.set_root_dir(f"{REPO_BASE_PATH}/{instance_id}")
    msg = msg_template.substitute(pr_description=text)
    return SINGLE_AGENT.ask(msg)


def main(dataset_name_or_path, split, shard_id, num_shards, output_dir, reset_changes_after):
    if shard_id is None and num_shards is not None:
        LOGGER.warning(
            f"Received num_shards={num_shards} but shard_id is None, ignoring")
    if shard_id is not None and num_shards is None:
        LOGGER.warning(
            f"Received shard_id={shard_id} but num_shards is None, ignoring")
    output_file = f"{dataset_name_or_path.split('/')[-1]}__{split}"

    if shard_id is not None and num_shards is not None:
        output_file += f"__shard-{shard_id}__num_shards-{num_shards}"
    output_file = Path(output_dir, output_file + ".jsonl")
    LOGGER.info(f"Will write to {output_file}")
    existing_ids = set()
    if os.path.exists(output_file):
        with open(output_file) as f:
            for line in f:
                data = json.loads(line)
                instance_id = data["instance_id"]
                existing_ids.add(instance_id)
    LOGGER.info(
        f"Read {len(existing_ids)} already completed ids from {output_file}")
    if Path(dataset_name_or_path).exists():
        dataset = load_from_disk(dataset_name_or_path)
    else:
        dataset = load_dataset(dataset_name_or_path)
    if split not in dataset:
        raise ValueError(
            f"Invalid split {split} for dataset {dataset_name_or_path}")
    dataset = dataset[split]
    lens = np.array(list(map(len, dataset["problem_statement"])))
    dataset = dataset.select(np.argsort(lens))
    if len(existing_ids) > 0:
        dataset = dataset.filter(
            lambda x: x["instance_id"] not in existing_ids,
            desc="Filtering out existing ids",
            load_from_cache_file=False,
        )

    include_ids = set()
    include_file_path = f"{REPO_BASE_PATH}/include.txt"
    try:
        with open(include_file_path, "r") as file:
            for line in file:
                # Strip whitespace and add non-empty lines to the set
                stripped_line = line.strip()
                if stripped_line:
                    include_ids.add(stripped_line)
    except FileNotFoundError:
        print(f"File not found: {include_file_path}")
    except IOError:
        print(f"Error reading file: {include_file_path}")

    if len(include_ids) > 0:
        dataset = dataset.filter(
            lambda x: x["instance_id"] in include_ids,
            desc="Leaving only include ids",
            load_from_cache_file=False,
        )

    if shard_id is not None and num_shards is not None:
        dataset = dataset.shard(num_shards, shard_id, contiguous=True)
    inference_args = {
        "test_dataset": dataset,
        "output_file": output_file,
        "existing_ids": existing_ids,
        "reset_changes_after": reset_changes_after,
    }
    codemie_inference(**inference_args)
    LOGGER.info("Done!")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset_name_or_path",
        type=str,
        required=True,
        help="HuggingFace dataset name or local path",
    )
    parser.add_argument(
        "--split",
        type=str,
        default="dev",
        help="Dataset split to use",
    )

    parser.add_argument(
        "--shard_id",
        type=int,
        default=None,
        help="Shard id to process. If None, process all shards.",
    )

    parser.add_argument(
        "--num_shards",
        type=int,
        default=None,
        help="Number of shards. If None, process all shards.",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default=None,
        required=True,
        help="Path to the output file.",
    )

    parser.add_argument(
        "--reset_changes_after",
        type=bool,
        default=False,
        help="Reset changes after task processing",
    )

    args = parser.parse_args()
    main(**vars(args))
