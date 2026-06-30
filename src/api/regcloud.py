import requests

from src.config import REGCLOUD_URL, REGCLOUD_API_KEY


class RegCloudAPI:

    def __init__(self):
        self.url = REGCLOUD_URL
        self.token = REGCLOUD_API_KEY

    def get_ip_server(self):
            response = requests.get(self.url + "/reglets",
                                    headers={
                                        "Content-Type": "application/json",
                                        "Authorization": "Bearer " + self.token
                                    })
            return response.json()['reglets'][-1]['ip']