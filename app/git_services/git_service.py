import pygit2
from pygit2 import Repository, GitError, Blob
from pathlib import Path
from fastapi.exceptions import HTTPException
from fastapi import status
from contextlib import contextmanager

from app.datamodels.git_models import (
    GitBranch
)

MAX_FILE_SIZE = 1 * 1024 * 1024  # 1 MB file limit while returning file blob

@contextmanager
def getRepo(path:Path):
    repo = Repository(str(path))
    try:
        yield repo
    finally:
        repo.free()

def initRepo(path:Path, initialBranch="main"):
    """Initlialises a repo at given path with given branch
    
    Attributes:
        path : server path where the bare repo should be initialized
        initialBranch : branch at which repo should be initilized and HEAD should be set
    
    Returns:
        Repository object containing all info about the bare repo
    """
    repo =  pygit2.init_repository(
        path, 
        bare=True, 
        initial_head=f"/refs/heads/{initialBranch}"
        )
    repo.set_head(f"/refs/heads/{initialBranch}")

def getBranches(repo:Repository):
    """Returns a list of branches in repo
    
    Attributes:
        repo: Repository of which branches should be returned
        
    Returns:
        list[GitBranch] containing name of all branches
    """
    return [GitBranch(branch_name=branch) for branch in list(repo.branches)]

def getFileBlob(
    repo:Repository, 
    internalPath:Path, 
    branch : str,
    commitSha : str|None = None
    ):
    if repo.is_empty:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository is empty"
        )

    try:
        if commitSha:
            commit = repo.revparse_single(commitSha)
        else:
            commit = repo.revparse_single(branch)
    except GitError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branch or Commit not found"
        )

    root_tree = commit.tree
    try:
        entry = root_tree[str(internalPath).strip("/")]
    except:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File path not found"
        )

    if entry.type_str == "tree":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Given path is to a folder not file"
        )
    
    blob:Blob = repo[entry.id]
    if blob.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File size above max limit"
        )
    if blob.is_binary:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="File is non textual"
        )

    return blob.data.decode()
    
# TODO: Implement getProjectTree
