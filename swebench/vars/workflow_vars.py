from codemie_api.workflow import Workflow
from vars.system_vars import HOST, HEADERS
from vars.project_vars import SWE_PROJECT
from vars.agents_vars import LLM_MODEL, CODER, CODE_PLANNER, FILE_PATH_FINDER

SWE_BENCH_WORKFLOW = Workflow(
    host=HOST,
    headers=HEADERS,
    project=SWE_PROJECT,
    name="swe_bench_workflow",
    description="SWE Bench Workflow",
    mode="Sequential",
    supervisor_prompt="",
    llm_model=LLM_MODEL,
    yaml_config=f"""
assistants:
  - id: file_path_finder
    assistant_id: {FILE_PATH_FINDER.id}
    model: '{FILE_PATH_FINDER.llm_model}'
  - id: code_planner
    assistant_id: {CODE_PLANNER.id}
    model: '{CODE_PLANNER.llm_model}'
  - id: coder
    assistant_id: {CODER.id}
    model: '{CODER.llm_model}'

states:
  - id: file_path_finder   # ID of state inside this configuration
    assistant_id: file_path_finder
    task: |
      Find the file paths related to the issue description
    output_schema: |
      {{
        "files": "List of files, related to the issue"
      }}
    next:
      state_id: code_planner    # ID of next state
  - id: code_planner   # ID of state inside this configuration
    assistant_id: code_planner
    task: |
      Formulate the task description for the coder based on the found files
      and original issue description
    output_schema: |
      {{
        "task_details": "Task for the coder, that will fix original issue"
      }}
    next:
      state_id: coder    # ID of next state
  - id: coder   # ID of state inside this configuration
    assistant_id: coder
    task: |
      Implement task by the formulated task_details from the code_planner, along with the
      files found by the file_path_finder
    next:
      state_id: end        
""",
)
