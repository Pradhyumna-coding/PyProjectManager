"""Project endpoints (Prajrumba).

createProject, getProject, deleteProject, patchProject, projectTree.
"""

import re
import shutil
from pathlib import Path as FilePath
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import getCurrentActiveUser
from app.core.security import createUUID
from app.database.database import (
    createProject,
    deleteProject,
    getDb,
    getProjectAccess,
    getProjectBySlug,
    modifyProject,
)
from app.database.dataschema.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.datamodels.project import Project
from app.datamodels.user import User
from app.services.git_service import get_tree_entries, init_bare_repo

router = APIRouter(prefix="/projects", tags=["projects"])

PROJECTS_DIR = FilePath("storage/projects")  # TODO: move to core/config.py

DbDep = Annotated[Session, Depends(getDb)]
CurrentUser = Annotated[User, Depends(getCurrentActiveUser)]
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
    return PROJECTS_DIR / f"{slug}.git"


def loadProject(
    db: Session, slug: str, user: User, need_owner: bool = False
) -> Project:
    """Find a project and check the user may access it.

    Args:
        db: Active session.
        slug: Project slug from the URL.
        user: The logged-in user.
        need_owner: True for write actions (patch, delete).

    Returns:
        The project.

    Raises:
        HTTPException: 404 if missing or hidden (private, not yours),
            403 if you can read it but writing needs the owner.
    """
    project = getProjectBySlug(db, slug)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    access = getProjectAccess(db, project, user)
    if access == "none":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    if need_owner and access != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the owner can do this")
    return project


@router.post(
    "/createProject", response_model=ProjectRead, status_code=status.HTTP_201_CREATED
)
def createProjectEndpoint(payload: ProjectCreate, db: DbDep, user: CurrentUser):
    """Create a project row and its bare git repo."""
    slug = makeSlug(payload.name)
    if getProjectBySlug(db, slug) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A project with this name already exists"
        )

    path = repoPath(slug)
    try:
        init_bare_repo(path)
    except Exception:
        shutil.rmtree(path, ignore_errors=True)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not create the git repository"
        )

    project = Project(
        id=createUUID(),
        name=payload.name,
        slug=slug,
        description=payload.description,
        is_private=payload.is_private,
        owner_user_id=user.user_id,
    )
    try:
        return createProject(db, project)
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
def getProject(projectSlug: SlugPath, db: DbDep, user: CurrentUser):
    """Return a project you own, or any public project."""
    return loadProject(db, projectSlug, user)


@router.patch("/{projectSlug}", response_model=ProjectRead)
def patchProject(
    projectSlug: SlugPath, payload: ProjectUpdate, db: DbDep, user: CurrentUser
):
    """Update name, description and/or is_private (owner only)."""
    project = loadProject(db, projectSlug, user, need_owner=True)
    changes = payload.model_dump(exclude_unset=True)
    try:
        return modifyProject(db, project, changes)
    except Exception:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not update the project"
        )


@router.delete("/{projectSlug}", status_code=status.HTTP_204_NO_CONTENT)
def deleteProjectEndpoint(projectSlug: SlugPath, db: DbDep, user: CurrentUser):
    """Delete the project row, then its git repo (owner only)."""
    project = loadProject(db, projectSlug, user, need_owner=True)
    path = repoPath(project.slug)
    try:
        deleteProject(db, project)
    except Exception:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not delete the project"
        )
    shutil.rmtree(path, ignore_errors=True)


@router.get("/{projectSlug}/project-tree")
def projectTree(projectSlug: SlugPath, db: DbDep, user: CurrentUser):
    """Return the file tree of the project's default branch as JSON."""
    project = loadProject(db, projectSlug, user)
    try:
        return get_tree_entries(repoPath(project.slug), project.default_branch)
    except Exception:
        # A brand-new repo has no commits yet, so there is nothing to list.
        return []