import json
import requests
import time
from typing import List, Dict
from typing import Optional

from codemie_api.index import Index
from codemie_api.project import Project


class Agent:
    host: str
    headers: Dict

    project: Project
    id: str
    name: str
    description: str
    system_prompt: str
    llm_model: str
    context: Optional[List]
    toolkits: List
    base_url: str
    temperature: Optional[float] = None
    top_p: Optional[float] = None

    def __init__(
        self,
        host: str,
        headers: Dict,
        project: Project,
        name: str,
        description: str,
        system_prompt: str,
        llm_model: str,
        toolkits: List,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
    ):
        self.host = host
        self.base_url = f"{self.host}/assistants"
        self.headers = headers

        self.project = project
        self.name = name
        self.description = description
        self.system_prompt = system_prompt
        self.llm_model = llm_model
        self.toolkits = toolkits
        self.context = []
        self.temperature = temperature
        self.top_p = top_p
        self.id = self.get_id()
        # Update to ensure the values from vars are reconciled with the server state
        self.update()

    def get_id(self):
        agent_id = self.get_id_raw()
        if not agent_id:
            self.create()
            retries = 0
            max_retries = 10
            # Wait for elastic
            while retries < max_retries and not agent_id:
                agent_id = self.get_id_raw()
                retries += 1
                time.sleep(retries)
        return agent_id

    def get_id_raw(self):
        response = requests.get(url=self.base_url, headers=self.headers)
        filtered_items = [item for item in response.json(
        )["data"] if item.get("name") == self.name]

        return filtered_items[0]["id"] if filtered_items else None

    def create(self):
        requests.post(url=self.base_url, data=json.dumps(
            self.dict_payload()), headers=self.headers)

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
            "system_prompt": self.system_prompt,
            "project": self.project.name,
            "toolkits": self.toolkits,
            "llm_model_type": self.llm_model,
            "context": self.context,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "is_react": False,
        }

    def get(self):
        return requests.get(url=f"{self.base_url}/id/{self.id}", headers=self.headers)

    def set_index(self, index: Index):
        if index.name:
            self.context = [{"name": index.name, "context_type": "code"}]
        self.update()

        # Wait for repo_name updated in elastic
        if index.name:
            retries = 0
            max_retries = 10
            es_repo_name = None
            while retries < max_retries and es_repo_name != index.name:
                es_repo_name = self.get().json()["context"][0]["name"]
                retries += 1
                time.sleep(retries)

    def ask(self, message: str):
        url = f"{self.host}/assistants/{self.id}/model"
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
            url=url, data=json.dumps(data), headers=self.headers)
        content_str = response.content.decode("utf-8")
        json_lines = parse_json_lines(content_str)
        traj = extract_traj(json_lines)
        final_response = next((line["generated"]
                              for line in json_lines if line["last"]), "None")

        return {"traj": traj,
                "response": final_response}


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


def extract_traj(parsed_response):
    aggregated = {}
    for item in parsed_response:
        try:
            thought = item['thought']
            if thought:
                thought_id = thought['id']

                if thought_id not in aggregated:
                    aggregated[thought_id] = {
                        'author_name': thought['author_name'],
                        'message': ''
                    }

                # Concatenate the message
                if thought['message']:
                    aggregated[thought_id]['message'] += thought['message']

                # Update author info and input (this will keep the last occurrence)
                aggregated[thought_id]['author_name'] = thought['author_name']
                aggregated[thought_id]['input_text'] = thought['input_text']
        except Exception as e:
            aggregated["extract_exception"] = str(e)
    return aggregated
