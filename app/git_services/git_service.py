import pygit2
from pygit2 import Repository
from pathlib import Path

def getRepo(path:Path):
    repo = Repository(str(path))
    try:
        yield repo
    finally:
        repo.free()

def initRepo(path:Path, initialBranch="main"):
    repo =  pygit2.init_repository(
        path, 
        bare=True, 
        initial_head=f"/refs/heads/{initialBranch}"
        )
    repo.set_head(f"/refs/heads/{initialBranch}")

# def getCommitHistory(repo:Repository, branch:str, limit=10):
#     repo.listall_branches()

#     return repo.walk()
