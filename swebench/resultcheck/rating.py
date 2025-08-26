from resultcheck.run_tests import get_instance_test_results
from resultcheck.consts import BASELINE_TEST_RESULTS
import json

def compare_test_results(baseline_results, new_results):
    result = {
        'PASSED': 0,
        'FAILED': 0,
    }

    # Get values with default 0
    baseline_passed = baseline_results.get('PASSED', 0)
    baseline_failed = baseline_results.get('FAILED', 0)
    new_passed = new_results.get('PASSED', 0)
    new_failed = new_results.get('FAILED', 0)

    passed_diff = new_passed - baseline_passed
    failed_diff = new_failed - baseline_failed

    result['PASSED'] = passed_diff
    result['FAILED'] = failed_diff

    return result


def rate_result(instance):
    instance_id = instance["instance_id"]
    #

    # run unit tests
    baseline_test_result = BASELINE_TEST_RESULTS.get(instance_id)
    test_result_diff=None
    if baseline_test_result:
        test_result_after = get_instance_test_results(instance)
        test_result_diff = compare_test_results(
            baseline_results=baseline_test_result, new_results=test_result_after)
    return test_result_diff


def compare_instances(instance1, instance2):
    """
    Returns True if instance1 is worse than instance2
    """
    # Get checks for both instances
    checks1 = instance1
    checks2 = instance2
    
    # Rule 1: empty_patch comparison
    if checks1['empty_patch'] != checks2['empty_patch']:
        return checks1['empty_patch']
    
    # Rule 2: iteration_limit comparison (if empty_patch is the same)
    if checks1['iteration_limit'] != checks2['iteration_limit']:
        return checks1['iteration_limit']
    
    # Rule 3: regression_count comparison (if both above are the same)
    if checks1['regression_count'] != checks2['regression_count']:
        return checks1['regression_count'] > checks2['regression_count']
    
    # Rule 4: if everything is equal, first instance is better
    return False


def get_attempt_traj(pass_instance):
    empty_patch = pass_instance["model_patch"]==''
    iteration_limit = 'Agent stopped due to iteration' in pass_instance["full_output"]["response"]
    if pass_instance["rating"] and pass_instance["rating"]["FAILED"]>=0 and not empty_patch:
        regression_count = pass_instance["rating"]["FAILED"] 
    else:
        regression_count = 0
    traj = {key: {k: v for k, v in value.items() if k != 'author_type'} 
            for key, value in pass_instance["full_output"]["traj"].items()}
    attempt =  {"traj": traj,
                "checks":{
                    "empty_patch":empty_patch,
                    "iteration_limit":iteration_limit,
                    "regression_count":regression_count,
                    }
                }
    return attempt


def save(instance_id,traj,model_patch,output_dir):
    output_file = f'{output_dir}/all_preds.jsonl'
    with open(output_file, "a+") as f:
        output_dict = {"instance_id": instance_id,
                       "model_name_or_path": "epam-ai-run",
                       "model_patch":model_patch}
        print(json.dumps(output_dict), file=f, flush=True)
    
    with open(f'{output_dir}/trajs/{instance_id}.traj', 'w') as f:
        json.dump(traj, f, indent=4)