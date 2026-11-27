from fastapi import APIRouter, Response, HTTPException, Path, status, Query
from typing import Annotated

from app.api.dependencies import (
    ProjectDependence,
    RepositoryDependence
)
from app.git_services.git_service import (
    getFileBlob,
    getBranches
)
from app.datamodels.git_models import (
    GitBranch
)


router = APIRouter(prefix="/projects/{projectSlug}", tags=["projects_git"])

@router.get("/branches", response_model=list[GitBranch])
def getBranchesEndpoint(
    project:ProjectDependence,
    repo : RepositoryDependence
    ):
    return getBranches(repo)

@router.get("/tree/{internalPath:path}")
def getFileBlobEndpoint(
    project:ProjectDependence,
    internalPath : Annotated[str, Path()],
    repo : RepositoryDependence,
    branch : Annotated[str|None , Query()] = None,
    commit : Annotated[str|None, Query()] = None,
    ):
    content = getFileBlob(
        repo, 
        internalPath, 
        branch if branch else project.default_branch, 
        commit
        )

    return Response(content=content, media_type="text/plain")