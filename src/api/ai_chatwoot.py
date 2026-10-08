from typing import List, Optional
from uuid import UUID

import requests

from src.config import AI_CHATWOOT


def add_workstation(uuid: str):
    response = requests.post(AI_CHATWOOT + f"workstation/?external_token={uuid}")
    print(response.text)

def delete_workstation(uuid: str):
    response = requests.delete(AI_CHATWOOT + f"workstation?external_token={uuid}")
    print(response.text)

def get_chatwoot_tokens():
    try:
        response = requests.get(AI_CHATWOOT + "chatwoot/")
        status = response.status_code
        if status == 200:
            return response.json()
        else:
            print(response.text)
            return []
    except Exception as e:
        print(e)
        return []

def get_chatwoot_by_external_token(external_token: str):
    response = requests.get(AI_CHATWOOT + f"chatwoot/external/{external_token}")
    print(response.text)
    return response.json()

def add_relation(token_value: str, workstation_tokens: List[str]):
    response = requests.post(AI_CHATWOOT + f"relations?token_value={token_value}", json=workstation_tokens)
    print(response.text)
    return response.json()

def delete_relation(token_value: str, external_token: str):
    response = requests.delete(AI_CHATWOOT + f"relations?token_value={token_value}?source_uuid={external_token}")
    print(response.text)
    return response.json()