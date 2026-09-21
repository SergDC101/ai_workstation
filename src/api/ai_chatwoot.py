from typing import List

import requests

from src.config import AI_CHATWOOT


def add_workstation(uuid: str):
    response = requests.post(AI_CHATWOOT + f"workstation/?external_token={uuid}")
    print(response.text)

def delete_workstation(uuid: str):
    response = requests.delete(AI_CHATWOOT + f"workstation?external_token={uuid}")
    print(response.text)

def get_chatwoot_tokens():
    response = requests.get(AI_CHATWOOT + "chatwoot/")
    print(response.text)
    return response.json()

def add_relation(token_value: str, workstation_tokens: List[str]):
    response = requests.post(AI_CHATWOOT + f"relations?token_value={token_value}", json=workstation_tokens)
    print(response.text)
    return response.json()