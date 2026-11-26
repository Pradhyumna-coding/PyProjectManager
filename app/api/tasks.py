from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Path, Query, status
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import (
    CurrentActiveUserDependence,
    DatabaseDependence,
    ProjectDependence,
    UserProjectAccessDependence,
)
from app.database.database import (
    createTask,
    deleteTask,
    getTaskById,
    getTasks,
    getUserById,
    modifyTask,
)
from app.datamodels.tasks import Task, TaskCreate, TaskModify, TaskPriority, TaskStatus
from app.datamodels.team import TeamRole

router = APIRouter(prefix="/projects/{projectSlug}", tags=["tasks"])


@router.post(
    "/tasks/createTask",
    response_model=Task,
    status_code=status.HTTP_201_CREATED,
)
def createTaskEndpoint(
    project: ProjectDependence,
    accessLevel: UserProjectAccessDependence,
    payload: Annotated[TaskCreate, Body()],
    db: DatabaseDependence,
    user: CurrentActiveUserDependence,
):
    if accessLevel[1] not in (TeamRole.LEAD, TeamRole.CONTRIBUTOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current user cannot modify tasks in this project",
        )

    if payload.project_id != project.project_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Task project_id must match the project in the URL",
        )

    assignee = getUserById(db, payload.assigned_to)
    if assignee is None or assignee.disabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignee not found",
        )

    try:
        return createTask(db, payload, user.user_id)
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Task could not be created because it conflicts with existing data",
        )


@router.get("/tasks", response_model=list[Task])
def getProjectTasks(
    project: ProjectDependence,
    accessLevel: UserProjectAccessDependence,
    db: DatabaseDependence,
    assignedTo: Annotated[str | None, Query()] = None,
    taskStatus: Annotated[TaskStatus | None, Query(alias="status")] = None,
    priority: Annotated[TaskPriority | None, Query()] = None,
):
    return getTasks(
        db,
        project_id=project.project_id,
        assigned_to=assignedTo,
        status=taskStatus,
        priority=priority,
    )


@router.get("/tasks/{taskId}", response_model=Task)
def getProjectTask(
    taskId: Annotated[str, Path(min_length=1, max_length=100)],
    project: ProjectDependence,
    accessLevel: UserProjectAccessDependence,
    db: DatabaseDependence,
):
    task = getTaskById(db, taskId)
    if task is None or task.project_id != project.project_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return task


@router.patch("/tasks/{taskId}", response_model=Task)
def patchProjectTask(
    taskId: Annotated[str, Path(min_length=1, max_length=100)],
    project: ProjectDependence,
    accessLevel: UserProjectAccessDependence,
    payload: Annotated[TaskModify, Body()],
    db: DatabaseDependence,
):
    if accessLevel[1] not in (TeamRole.LEAD, TeamRole.CONTRIBUTOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current user cannot modify tasks in this project",
        )

    task = getTaskById(db, taskId)
    if task is None or task.project_id != project.project_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    if payload.assigned_to is not None:
        assignee = getUserById(db, payload.assigned_to)
        if assignee is None or assignee.disabled:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assignee not found",
            )

    updatedTask = modifyTask(db, taskId, payload)
    if updatedTask is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return updatedTask


@router.delete(
    "/tasks/{taskId}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def deleteProjectTask(
    taskId: Annotated[str, Path(min_length=1, max_length=100)],
    project: ProjectDependence,
    accessLevel: UserProjectAccessDependence,
    db: DatabaseDependence,
):
    if accessLevel[1] not in (TeamRole.LEAD, TeamRole.CONTRIBUTOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current user cannot modify tasks in this project",
        )

    task = getTaskById(db, taskId)
    if task is None or task.project_id != project.project_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    deleteTask(db, taskId)
