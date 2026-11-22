"""Project endpoints (Prajrumba).

createProject, getProject, deleteProject, patchProject, projectTree.
"""

import re
import shutil
from pathlib import Path as FilePath
from typing import Annotated
from fastapi import APIRouter, HTTPException, Path, status, Query, Body
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import (
    CurrentActiveUserDependence, 
    DatabaseDependence, 
    UserProjectAccessDependence,
    ProjectDependence
)
from app.database.database import (
    createProject,
    deleteProjectDb,
    getProjectBySlug,
    modifyProject,
)
from app.datamodels.project import *
from app.core.config import BASE_PROJECTS_FOLDER
from app.datamodels.team import TeamRole
# from app.services.git_service import get_tree_entries, init_bare_repo

router = APIRouter(prefix="/projects", tags=["projects"])

SlugPath = Annotated[str, Path(min_length=1, max_length=120, pattern=r"^[a-z0-9-]+$")]


def makeSlug(name: str) -> str:
    """Turn a project name into a URL-safe slug.

    Args:
        name: Project name, e.g. "My First App".

    Returns:
        Slug like "my-first-app".

    Raises:
        HTTPException: 422 if nothing usable is left (e.g. name is "...").
    """
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:100].strip("-")
    if not slug:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Project name must contain at least one letter or digit",
        )
    return slug


def repoPath(slug: str) -> FilePath:
    """Return the bare repo path: storage/projects/<slug>.git."""
    return BASE_PROJECTS_FOLDER / f"{slug}.git"




@router.post(
    "/createProject", response_model=ProjectRead, status_code=status.HTTP_201_CREATED
)
def createProjectEndpoint(payload: Annotated[ProjectCreate, Body()], db: DatabaseDependence, user: CurrentActiveUserDependence):
    """Create a project row and its bare git repo."""
    if getProjectBySlug(db, payload.slug) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A project with this slug already exists"
        )

    path = repoPath(payload.slug)
    try:
        # init_bare_repo(path) 
        #TODO : Update
        pass
    except Exception:
        shutil.rmtree(path, ignore_errors=True)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not create the git repository"
        )

    try:
        return createProject(db, payload)
    except IntegrityError:  # someone took the slug between our check and save
        shutil.rmtree(path, ignore_errors=True)
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A project with this name already exists"
        )
    except Exception:
        db.rollback()
        shutil.rmtree(path, ignore_errors=True)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not save the project"
        )


@router.get("/{projectSlug}", response_model=ProjectRead)
def getProject(
    project:ProjectDependence,
    accessLevel:UserProjectAccessDependence):
    """Return a project you own, or any public project."""
    return project


@router.patch("/{projectSlug}", response_model=ProjectRead)
def patchProject(
    projectSlug: SlugPath, 
    payload: ProjectUpdate, 
    db: DatabaseDependence,
    accessLevel:UserProjectAccessDependence
):
    """Update name, description and/or is_private (owner only)."""
    if accessLevel[1] not in [TeamRole.CONTRIBUTOR, TeamRole.LEAD]:
        raise HTTPException(
            status_code= status.HTTP_403_FORBIDDEN,
            detail="Current user cannot modify the project"
        )
    
    try:
        return modifyProject(db, projectSlug, payload)
    except Exception:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not update the project"
        )


@router.delete("/{projectSlug}", status_code=status.HTTP_204_NO_CONTENT)
def deleteProjectEndpoint(
    projectSlug: SlugPath, 
    db: DatabaseDependence, 
    user: CurrentActiveUserDependence,
    accessLevel:UserProjectAccessDependence
    ):
    """Delete the project row, then its git repo (owner only)."""
    if accessLevel[1] != TeamRole.LEAD:
        raise HTTPException(
            status_code= status.HTTP_403_FORBIDDEN,
            detail="Current user cannot delete the project"
        )

    path = repoPath(projectSlug)
    try:
        deleteProjectDb(db, projectSlug)
    except Exception:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not delete the project"
        )
    shutil.rmtree(path, ignore_errors=True)


# @router.get("/{projectSlug}/project-tree")
# def projectTree(projectSlug: SlugPath, db: DatabaseDependence, user: CurrentActiveUserDependence):
#     """Return the file tree of the project's default branch as JSON."""
#     project = loadProject(db, projectSlug, user)
#     try:
#         return get_tree_entries(repoPath(project.slug), project.default_branch)
#     except Exception:
#         # A brand-new repo has no commits yet, so there is nothing to list.
#         return []