import json
import time
from typing import Dict

import requests

from codemie_api.project import Project
from logger.logger import LOGGER


class Index:
    host: str
    header: Dict
    project: Project
    name: str
    link: str
    base_commit: str

    def __init__(
        self, host: str, headers: Dict, project: Project, name: str, link: str, base_commit: str
    ):
        self.host = host
        self.headers = headers
        self.project = project
        self.name = name
        self.link = link
        self.base_commit = base_commit
        self.ensure_index()

    def get(self):
        url = self.host + "/index?per_page=1000"

        response = requests.get(url=url, headers=self.headers)

        if response.status_code == 200:
            filtered_items = [
                item for item in response.json()["data"] if item.get("repo_name") == self.name
            ]
        else:
            filtered_items = None

        index_info = filtered_items[0] if filtered_items else None

        return index_info

    def create(self):
        url = self.host + f"/application/{self.project.name}/index"
        data = {
            "name": self.name,
            "description": self.name,
            "indexType": "code",
            "link": self.link,
            "branch": self.base_commit,
            "embeddingsModel": "ada-002",
            "projectSpaceVisible": True,
            "reindexOnEdit": "",
            "filesFilter": "*.py",
        }
        response = requests.post(url=url, data=json.dumps(data), headers=self.headers)
        return response

    def ensure_index(self):
        index_info = self.get()
        if not index_info:
            LOGGER.info(f"Create index for {self.name}")
            res = self.create()
            LOGGER.info(res.json()["message"])
            retries = 0
            max_retries = 5
            # Wait for indexing to start for max_retries. When it started wait for it to finish or fail
            while (retries < max_retries and not index_info) or index_info:
                index_info = self.get()
                index_completed = index_info["completed"] if index_info else None
                index_error = index_info["error"] if index_info else None
                index_current_state = index_info["current_state"] if index_info else None
                index_complete_state = index_info["complete_state"] if index_info else None
                if index_error:
                    LOGGER.error(f"Failed to create index for instance {self.name}")
                    break
                if index_completed:
                    LOGGER.info(f"Index for instance {self.name} is created")
                    break
                if index_info and index_current_state < index_complete_state:
                    LOGGER.info(
                        f"Indexing progress: {index_current_state} of {index_complete_state}\r"
                    )
                if not index_info:
                    LOGGER.info(f"Waiting for indexing for {self.name} to begin {retries} \r")
                retries += 1
                time.sleep(5)
        return index_info
