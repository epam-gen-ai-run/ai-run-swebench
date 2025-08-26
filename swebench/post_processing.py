import json
import os
import re
import subprocess


def get_diff(instance_id, repos_root_path):
    # Path to the Git repository
    repo_path = f"{repos_root_path}/{instance_id}"
    try:
        subprocess.run(
            [
                "git",
                "add",
                "-u",
            ],
            cwd=repo_path,
        )
        # Execute the git diff command
        result = subprocess.run(
            ["git", "diff", "--staged", "--diff-filter=ad"],
            cwd=repo_path,
            capture_output=True,
            text=True,
        )

        # Check if the command was successful
        if result.returncode == 0:
            # Print the output of git diff
            print(f"{instance_id} - done")
            return result.stdout
        else:
            # Print an error message
            print("Error executing git diff:", result.stderr)
            return None
    except Exception as e:
        print("Error executing git diff:", str(e))
        return None


def git_reset(instance_id: str, repos_root_path: str,base_commit: str):
    repo_path = f"{repos_root_path}/{instance_id}"
    try:
        # Git add everything except ./env folder
        add_result = subprocess.run(
            ['git', 'add', '--', '.', ':!env'], cwd=repo_path, capture_output=True, text=True
        )
        
        # perform git reset
        reset_result = subprocess.run(
            ["git", "reset", "--hard"], cwd=repo_path, capture_output=True, text=True
        )
        # checkout base commit
        checkot_result = subprocess.run(
            ["git", "checkout", base_commit], cwd=repo_path, capture_output=True, text=True
        )

        # Check if git reset was successful
        if reset_result.returncode == 0:
            print(f"{instance_id} - reset done")
        else:
            print(f"Error executing git reset for {instance_id}:", reset_result.stderr)
            return None
    except Exception as e:
        print(f"Error executing git operations for {instance_id}:", str(e))
        return None


def add_git_patches_to_results(results_path, repos_root_path):
    # Open the file in read mode and read its content into a variable
    with open(results_path, "r") as file:
        json_objects = [json.loads(line) for line in file]

    # Put diffs from git repo into model_patch
    for item in json_objects:
        item["model_patch"] = get_diff(item["instance_id"], repos_root_path)

    with open(results_path, "w") as file:
        for obj in json_objects:
            file.write(json.dumps(obj) + "\n")


def extract_name(line):
    pattern = r"AssistantContext=\[Context\(.*?name='(.*?)'.*?\)\]"
    match = re.search(pattern, line)
    if match:
        return match.group(1)
    return None


def split_log_file(input_directory):
    # Iterate through all files in the directory
    for filename in sorted(os.listdir(input_directory)):
        # Get the full path of the file
        file_path = os.path.join(input_directory, filename)

        # Check if it's a file (not a subdirectory)
        if os.path.isfile(file_path) and file_path.endswith(".log"):
            # Process the file
            print(f"Processing file: {filename}")
            # Add your file processing logic here
            output_directory = file_path + "split"
            input_file = file_path
            # Create the output directory if it doesn't exist
            if not os.path.exists(output_directory):
                os.makedirs(output_directory)

            # Initialize variables
            current_call = []
            call_count = 0

            start_swe = False  # Indicates the first line in logs that relates for SWE bench

            # Read the input file
            with open(input_file, "r") as file:
                for line in file:
                    if "Message: Building agent. Finished." in line:
                        instance_id = extract_name(line)
                    # Check if the line indicates the start of a new call
                    if "GET //v1/index?per_page=1000" in line:
                        start_swe = True
                        # If we have content from a previous call, write it to a file
                        if current_call:
                            write_call_to_file(
                                current_call, output_directory, call_count, instance_id
                            )
                            call_count += 1
                            current_call = []
                            instance_id = ""

                    if not start_swe:
                        # Skip first lines before actual logs related to swe bench
                        continue

                    # Add the current line to the current call
                    current_call.append(line)

            # Write the last call if there's any content left
            if current_call:
                write_call_to_file(current_call, output_directory, call_count, instance_id)


def write_call_to_file(call_content, output_directory, call_count, instance_id):
    if instance_id:
        name = instance_id
    else:
        name = call_count
    output_file = os.path.join(output_directory, f"{name}.log")
    with open(output_file, "w") as file:
        file.writelines(call_content)
