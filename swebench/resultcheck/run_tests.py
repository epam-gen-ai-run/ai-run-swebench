import subprocess
#from vars.file_system_setting_vars import REPO_BASE_PATH
REPO_BASE_PATH = f"/app/codemie-repos/swe-bench"
from swebench.harness.constants import MAP_REPO_VERSION_TO_SPECS
from swebench.harness.log_parsers import MAP_REPO_TO_PARSER
from datasets import load_dataset
import json
import os
from tqdm import tqdm
from concurrent.futures import ProcessPoolExecutor, as_completed

# Add timeout for sympy tests to skip slow tests and lower test runtime from 2 hours to 20 minutes
for version in MAP_REPO_VERSION_TO_SPECS['sympy/sympy']:
    MAP_REPO_VERSION_TO_SPECS['sympy/sympy'][version]['test_cmd'] = "PYTHONWARNINGS='ignore::UserWarning,ignore::SyntaxWarning' bin/test -C --verbose --timeout 1"

def run_instance_tests(instance):
    """
    Runs unit tests for a given instance

    Args:
        instance (dict): Dictionary containing instance information

    Returns:
        str: Output from running the test commands
    """
    repo = instance["repo"]
    version = instance["version"]
    specs = MAP_REPO_VERSION_TO_SPECS[repo][version]
    repo_path = f"{REPO_BASE_PATH}/{instance["instance_id"]}"
    test_commands = [f'. ~/miniconda3/etc/profile.d/conda.sh',
                     'conda activate ./env',
                     specs["test_cmd"],
                     ]
    # Combine commands with && to ensure they run sequentially
    combined_command = ' && '.join(test_commands)

    try:
        # Run commands in the specified directory using shell=True to handle conda activation
        process = subprocess.run(
            combined_command,
            shell=True,
            cwd=repo_path,
            capture_output=True,
            text=True,
            executable='/bin/bash',  # Specify bash as the shell
            timeout=1800
        )

        # Combine stdout and stderr
        output = process.stdout + process.stderr
        return output

    except subprocess.SubprocessError as e:
        return f"Error running tests: {str(e)}"
    except Exception as e:
        return f"Unexpected error: {str(e)}"


def transform_test_output(test_output):
    # Initialize counters
    passed_count = 0
    failed_count = 0
    
    # Count values
    for status in test_output.values():
        if status in ['PASSED', 'XFAIL']:
            passed_count += 1
        elif status in ['FAILED', 'ERROR']:
            failed_count += 1
    
    # Return only if there are any counts
    result = {}
    if passed_count > 0:
        result['PASSED'] = passed_count
    if failed_count > 0:
        result['FAILED'] = failed_count
    
    return result


def get_instance_test_results(instance):
    test_output = run_instance_tests(instance)
    
    repo = instance["repo"]
    log_parser = MAP_REPO_TO_PARSER[repo]
    
    try:
        parsed_results = log_parser(test_output)
    except Exception:
        parsed_results = {}
        
    if not parsed_results:
        parsed_results = {}   
    
    test_results = transform_test_output(parsed_results)
    return test_results


def run_all_tests_parallel(output_file=f"{REPO_BASE_PATH}/initial_test_results.jsonl", max_workers=4):
    """
    Runs tests for all instances and saves results to a JSONL file.
    Skips instances that have already been tested.
    
    Args:
        output_file (str): Path to the output JSONL file
        max_workers (int): Number of parallel processes
        
    Returns:
        dict: Summary of execution {total: int, completed: int, skipped: int}
    """
    instances = load_dataset("princeton-nlp/SWE-bench_Verified")
    instances = instances["test"]

    stats = {"total": instances.num_rows, "completed": 0, "skipped": 0}
    
    # Load existing results
    existing_results = set()
    try:
        if os.path.exists(output_file):
            with open(output_file, 'r') as f:
                for line in f:
                    try:
                        result = json.loads(line)
                        existing_results.add(result['instance_id'])
                    except json.JSONDecodeError:
                        print(f"Corrupted line in {output_file}")
                        continue
    except Exception as e:
        print(f"Error reading existing results: {e}")
        existing_results = set()

    # Filter instances that need to be processed
    instances_to_process = [
        instance for instance in instances 
        if instance['instance_id'] not in existing_results 
        and os.path.exists(f"{REPO_BASE_PATH}/{instance['instance_id']}")
    ]
    stats["skipped"] = stats["total"] - len(instances_to_process)

    # Process instances in parallel
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all test runs
        future_to_instance = {
            executor.submit(run_instance_tests, instance): instance 
            for instance in instances_to_process
        }
        
        # Process completed tests
        with open(output_file, 'a') as f:
            for future in tqdm(as_completed(future_to_instance), total=len(future_to_instance)):
                instance = future_to_instance[future]
                instance_id = instance['instance_id']
                
                try:
                    test_output = future.result()
                    repo = instance["repo"]
                    log_parser = MAP_REPO_TO_PARSER[repo]
                    parsed_results = log_parser(test_output)
                    if not parsed_results:
                        parsed_results = test_output[:1000]
                    
                    result = {
                        "instance_id": instance_id,
                        "test_output": parsed_results,
                        "status": "completed"
                    }
                    stats["completed"] += 1
                    
                except Exception as e:
                    print(f"Error processing instance {instance_id}: {e}")
                    result = {
                        "instance_id": instance_id,
                        "error": str(e),
                        "status": "error"
                    }
                
                f.write(json.dumps(result) + '\n')
                f.flush()
                #print(f"Completed instance {instance_id}")

    print(f"\nExecution summary:")
    print(f"Total instances: {stats['total']}")
    print(f"Completed: {stats['completed']}")
    print(f"Skipped: {stats['skipped']}")
    
    return stats