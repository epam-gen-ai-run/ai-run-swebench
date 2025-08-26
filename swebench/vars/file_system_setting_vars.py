from vars.project_vars import SWE_PROJECT
from codemie_api.file_system_setting import FileSystemSetting
from vars.system_vars import HOST, HEADERS

REPO_BASE_PATH = f"/app/codemie-repos/{SWE_PROJECT.name}"

FILE_SYSTEM_SETTING = FileSystemSetting(
    host=HOST, headers=HEADERS, project=SWE_PROJECT, alias=SWE_PROJECT.name
)
