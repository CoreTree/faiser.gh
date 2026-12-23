import subprocess

class CLIRequests:
    def __init__(self, command_alias:str="gh"):
        self.command_alias = command_alias
    
    def authenticate(self, )