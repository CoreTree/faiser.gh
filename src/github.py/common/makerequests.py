import requests

class MakeRequests:
    def __init__(self, endpoint:str="https://api.github.com/"):
        self.endpoint = endpoint if endpoint[-1] != '/' else endpoint[:-1]
