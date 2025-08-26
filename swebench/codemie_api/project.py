import json
from typing import Dict

import requests


class Project:
    host: str
    headers: Dict

    name: str

    def __init__(self, host: str, headers: Dict, name: str):
        self.host = host
        self.headers = headers

        self.name = name
        self.create()

    def create(self):
        url = self.host + "/admin/application"
        data = {"name": self.name}
        response = requests.post(url=url, data=json.dumps(data), headers=self.headers)
        return response
