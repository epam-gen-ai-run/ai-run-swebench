import json
import requests
import time
from typing import Dict

from codemie_api.project import Project


class Workflow:
    host: str
    headers: Dict
    project: Project

    mode: str
    name: str
    id: str
    description: str
    supervisor_prompt: str
    yaml_config: str
    llm_model: str
    base_url: str

    def __init__(
        self,
        mode,
        name,
        description,
        project,
        supervisor_prompt,
        host,
        headers,
        llm_model,
        yaml_config,
    ):
        self.host = host
        self.base_url = f"{self.host}/workflows"
        self.headers = headers

        self.mode = mode
        self.name = name
        self.description = description
        self.project = project
        self.supervisor_prompt = supervisor_prompt
        self.llm_model = llm_model
        self.yaml_config = yaml_config
        self.id = self.get_id()
        # Update to ensure the values from vars are reconciled with the server state
        self.update()

    def get_id(self):
        wf_id = self.get_id_raw()
        if not wf_id:
            self.create()
            retries = 0
            max_retries = 10
            # Wait for elastic
            while retries < max_retries and not wf_id:
                wf_id = self.get_id_raw()
                retries += 1
                time.sleep(retries)
        return wf_id

    def get_id_raw(self):
        response = requests.get(url=self.base_url, headers=self.headers)
        filtered_items = [item for item in response.json() if item.get("name") == self.name]

        return filtered_items[0]["id"] if filtered_items else None

    def create(self):
        requests.post(url=self.base_url, data=json.dumps(self.dict_payload()), headers=self.headers)

    def update(self):
        requests.put(
            url=f"{self.base_url}/{self.id}",
            data=json.dumps(self.dict_payload()),
            headers=self.headers,
        )

    def dict_payload(self):
        return {
            "name": self.name,
            "description": self.description,
            "mode": self.mode,
            "project": self.project.name,
            "supervisor_prompt": self.supervisor_prompt,
            "shared": False,
            "icon_url": "",
            "yaml_config": self.yaml_config,
        }

    def ask(self, message: str):
        data = {
            "text": message,
            "contentRaw": message,
            "llmModel": self.llm_model,
            "history": [],
            "history_index": 0,
            "stream": True,
            "topK": 10,
        }
        response = requests.post(
            url=f"{self.base_url}/{self.id}/model", data=json.dumps(data), headers=self.headers
        )
        content_str = response.content.decode("utf-8")
        json_lines = parse_json_lines(content_str)
        return next((line["generated"] for line in json_lines if line["last"]), "None")


def parse_json_lines(json_lines):
    json_strings = json_lines.strip().split("}{")

    # Parse each JSON object
    parsed_data = []
    for i, json_str in enumerate(json_strings):
        # Add curly braces back except for the first and last items
        if i > 0:
            json_str = "{" + json_str
        if i < len(json_strings) - 1:
            json_str = json_str + "}"

        try:
            parsed_data.append(json.loads(json_str))
        except json.JSONDecodeError:
            print(f"Error decoding JSON: {json_str}")
    return parsed_data
