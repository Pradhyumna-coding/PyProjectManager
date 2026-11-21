import re
import shutil
from pathlib import Path as FilePath
from typing import Annotated
 
from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
 
from app.api.dependencies import *
from app.core.security import createUUID
from app.database import project_functions as crud  # -> app.database.database
from app.database.dataschemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.datamodels.project import Project
from app.datamodels.user import User
from app.services.git_service import get_tree_entries, init_bare_repo
from app.core.config import BASE_PROJECTS_FOLDER
 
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
            "Project must have atleast a single character",
        )
    return slug
 
 
def repoPath(slug: str) -> FilePath:
    """Return the bare repo path: storage/projects/<slug>.git."""
    return BASE_PROJECTS_FOLDER / f"{slug}.git"
 
 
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
    project = crud.getProjectBySlug(db, slug)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    access = crud.getProjectAccess(db, project, user)
    if access == "none":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    if need_owner and access != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the owner can do this")
    return project
 
 
@router.post(
    "/createProject", response_model=ProjectRead, status_code=status.HTTP_201_CREATED
)
def createProject(payload: ProjectCreate, db: DatabaseDependence, user: CurrentActiveUserDependence):
    """Create a project row and its bare git repo."""
    slug = makeSlug(payload.name)
    if crud.getProjectBySlug(db, slug) is not None:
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

    #No need to create new model here give the payload to createProject and let it manage using dict
    project = Project(
        id=createUUID(),
        name=payload.name,
        slug=slug,
        description=payload.description,
        is_private=payload.is_private,
        owner_user_id=user.user_id,
    )
    try:
        return crud.createProject(db, project)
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
def getProject(projectSlug: SlugPath, db: DatabaseDependence, user: CurrentActiveUserDependence):
    """Return a project you own, or any public project."""
    return loadProject(db, projectSlug, user)
 
 
@router.patch("/{projectSlug}", response_model=ProjectRead)
def patchProject(
    projectSlug: SlugPath, payload: ProjectUpdate, db: DatabaseDependence, user: CurrentActiveUserDependence
):
    """Update name, description and/or is_private (owner only)."""
    project = loadProject(db, projectSlug, user, need_owner=True)
    changes = payload.model_dump(exclude_unset=True)
    try:
        return crud.modifyProject(db, project, changes)
    except Exception:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not update the project"
        )
 
 
@router.delete("/{projectSlug}", status_code=status.HTTP_204_NO_CONTENT)
def deleteProject(projectSlug: SlugPath, db: DatabaseDependence, user: CurrentActiveUserDependence):
    """Delete the project row, then its git repo (owner only)."""
    project = loadProject(db, projectSlug, user, need_owner=True)
    path = repoPath(project.slug)
    try:
        crud.deleteProject(db, project)
    except Exception:
        db.rollback()
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not delete the project"
        )
    shutil.rmtree(path, ignore_errors=True)
 
 
@router.get("/{projectSlug}/project-tree")
def projectTree(projectSlug: SlugPath, db: DatabaseDependence, user: CurrentActiveUserDependence):
    
    project = loadProject(db, projectSlug, user)
    try:
        return get_tree_entries(repoPath(project.slug), project.default_branch)
    except Exception:
        
        return []
