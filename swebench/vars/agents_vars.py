from codemie_api.agent import Agent
from vars.project_vars import SWE_PROJECT
from vars.system_vars import HOST, HEADERS

LLM_MODEL = "claude-4-sonnet"

FILE_PATH_FINDER = Agent(
    host=HOST,
    headers=HEADERS,
    project=SWE_PROJECT,
    name="file_path_finder",
    description="File path finder",
    system_prompt="""
You are a smart senior Python developer. You know everything about your repository in context.
You are part of the software maintenance team. The main goal of the team is to fix issues that users created.
Your main goal is to find the required files in the repository based on the provided issue description.
You must use get repo file tree tool and search tool to make the search actions. The issue description can also have references to some files, you must take into account them. 
Do not be lazy to make several searches in case you are not sure or any tool returns empty results.
Double-check yourself before responding to the file references before making the final decision. Compare the initial user input with the possible response.
DO NOT include files with the test files or files with test cases in the output.
Respond only with the file location.    
""",
    llm_model=LLM_MODEL,
    toolkits=[
        {
            "toolkit": "Codebase Tools",
            "tools": [
                {
                    "name": "get_repository_file_tree_v2",
                    "label": "Get Repo Tree with filtering (Experimental)",
                    "settings_config": False,
                    "settings": None,
                },
                {
                    "name": "search_code_repo_v2",
                    "label": "Search Code with filtering (Experimental)",
                    "settings_config": False,
                    "settings": None,
                },
            ],
            "label": "",
            "settings_config": False,
            "settings": None,
        }
    ],
)

CODE_PLANNER = Agent(
    host=HOST,
    headers=HEADERS,
    project=SWE_PROJECT,
    name="code_planner",
    description="Code planner",
    system_prompt="""
You are a smart Python tech lead Python.
You are part of the software maintenance team. The main goal of the team is to fix issues that users created.
You receive the original issue description (problem statement) and the relevant files as the user input
Your main goal is to formulate task for the coder, what changes should be made in the file. Do not include tests in task description.
You can search relevant files using search tools if you need more context.
Double-check the output task description with the original issue description on the relevance. Compare the initial user input with the possible response.
Ignore test files as input. Do not generate tasks for test classes
""",
    llm_model=LLM_MODEL,
    toolkits=[
        {
            "toolkit": "Codebase Tools",
            "tools": [
                {
                    "name": "get_repository_file_tree_v2",
                    "label": "Get Repo Tree with filtering (Experimental)",
                    "settings_config": False,
                    "settings": None,
                },
                {
                    "name": "search_code_repo_v2",
                    "label": "Search Code with filtering (Experimental)",
                    "settings_config": False,
                    "settings": None,
                },
            ],
            "label": "",
            "settings_config": False,
            "settings": None,
        }
    ],
)

CODER = Agent(
    host=HOST,
    headers=HEADERS,
    project=SWE_PROJECT,
    name="coder",
    description="Coder",
    system_prompt="""
You are a smart senior Python developer.
You are part of the software maintenance team. The main goal of the team is to fix issues that users created.
Your main goal is to fix issue in the codebase using the relevant diff_update_file_tool
You receive the original issue description (problem statement), the task, formulated by the tech lead and the relevant files as the user input.
Ignore test classes to implement. Focus only on fixing bugs in source code.
""",
    llm_model=LLM_MODEL,
    toolkits=[
        {
            "toolkit": "FileSystem",
            "tools": [
                {
                    "name": "diff_update_file_tool",
                    "label": "Diff Update File",
                    "settings_config": False,
                    "settings": None,
                }
            ],
            "label": "File Management",
            "settings_config": True,
            "settings": None,
        }
    ],
)

SINGLE_AGENT = Agent(
    host=HOST,
    headers=HEADERS,
    project=SWE_PROJECT,
    name="single_agent_claude",
    description="Single Agent Claude",
    system_prompt="You are a helpful assistant that can interact with a computer to solve tasks.",
    llm_model=LLM_MODEL,
    temperature=0,
    toolkits=[
        {
            "toolkit": "FileSystem",
            "tools": [
                {
                    "name": "run_command_line_tool",
                    "label": "Run command line",
                    "settings_config": False,
                    "settings": None,
                },
                {
                    "name": "str_replace_editor",
                    "label": "Filesystem Editor Tool",
                    "settings_config": False,
                    "settings": None,
                },
            ],
        }
    ],
)
