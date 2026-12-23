from enum import Enum
import requests

class AuthMethod(Enum):
    ACCESSTOKEN = "ACCESSTOKEN"
    COMMANDLINE = "COMMANDLINE"
    APPLICATION = "APPLICATION"

class Auth:
    def __init__(self, base_url:str="https://github.com"):
        if base_url[-1] == "/":
            self.base_url = base_url[:-1]
        else:
            self.base_url = base_url

    def authenticate_pat(self, personal_access_token:str) -> str:
        self.auth_used = AuthMethod.ACCESSTOKEN
        headers = {
            "Authorization": f"Bearer {personal_access_token}",
            "X-GitHub-Api-Version": "2026-03-10"
        }
        req = requests.get(f"{self.base_url}/users/")
    
    def authenticate_gh_cli(self, minimal_output:bool=False):
        self.auth_used = AuthMethod.COMMANDLINE
    
    def 
