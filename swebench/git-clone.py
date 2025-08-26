import os
import shutil
from datasets import load_dataset
import subprocess
import git

print("Starting the repository processing script...")

# Load the dataset from Hugging Face
print("Loading dataset 'princeton-nlp/SWE-bench_Verified' from Hugging Face...")
dataset = load_dataset("princeton-nlp/SWE-bench_Verified")

# Assuming the dataset is split into train/test/validation, choose the appropriate split
data = dataset["test"]  # or whichever split you want to use
print(f"Dataset loaded. Number of entries: {len(data)}")

# Set up cache directory
CACHE_DIR = "repo_cache"
os.makedirs(CACHE_DIR, exist_ok=True)
print(f"Cache directory set up at: {CACHE_DIR}")


# Function to run shell commands
def run_command(command, cwd=None):
    print(f"Running command: {command}")
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True, cwd=cwd
    )
    output, error = process.communicate()
    if process.returncode != 0:
        print(f"Error: {error.decode('utf-8')}")
    return output.decode("utf-8")


# Function to get or create cached repo
def get_or_create_cached_repo(repo):
    cache_path = os.path.join(CACHE_DIR, repo.replace("/", "_"))
    if not os.path.exists(cache_path):
        print(f"Repository {repo} not found in cache. Cloning...")
        os.makedirs(cache_path)

        # Clone the full repository
        clone_command = f"git clone https://github.com/{repo} ."
        run_command(clone_command, cwd=cache_path)

        print(f"Repository {repo} cloned and cached.")
    else:
        print(f"Repository {repo} found in cache.")
    return cache_path


# Process each entry in the dataset
print("Starting to process dataset entries...")
for i, entry in enumerate(data, 1):
    print(f"\nProcessing entry {i}/{len(data)}:")
    repo = entry["repo"]
    base_commit = entry["base_commit"]
    instance_id = entry["instance_id"]
    print(f"  Repository: {repo}")
    print(f"  Base Commit: {base_commit}")
    print(f"  Instance ID: {instance_id}")

    # Get or create cached repo
    cached_repo_path = get_or_create_cached_repo(repo)

    # Create directory with instance_id as name
    instance_path = os.path.join(os.getcwd(), instance_id)
    if os.path.exists(instance_path):
        print(f"  Directory already exists. Skipping {instance_path}")
        continue  # Continue if exists

    # Copy from cache
    print(f"  Copying from cache to: {instance_path}")
    shutil.copytree(cached_repo_path, instance_path)

    # Reset the working directory to remove any file mode changes
    print("  Resetting the working directory")
    run_command("git reset --hard HEAD", cwd=instance_path)

    # Checkout to the base_commit in the instance directory
    print(f"  Checking out to base commit: {base_commit}")
    repo = git.Repo(instance_path)
    repo.git.checkout(base_commit)

    # Ensure working directory is clean
    print("  Ensuring working directory is clean")
    run_command("git reset --hard HEAD", cwd=instance_path)
    run_command("git clean -fd", cwd=instance_path)

    print(f"  Processed: {repo} - {instance_id}")

print("\nAll repositories processed.")
print("Script execution completed.")
