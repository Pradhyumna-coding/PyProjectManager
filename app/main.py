from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session

from app.api.auth import router as auth_router
from app.api.users import router as user_router
from app.api.teams import router as teams_router
from app.api.projects import router as project_router
from app.api.project_git import router as project_git_router
from app.api.git_http import router as git_router
from app.api.tasks import router as task_router
from app.api.dependencies import getCurrentActiveUser
from app.database.database import getDb
from app.database.dataschemas.user import User as UserDb
from app.database.dataschemas.team import Team as TeamDb
from app.database.dataschemas.project import Project as ProjectDb
from app.database.dataschemas.task import Task as TaskDb
from app.datamodels.tasks import TaskStatus


app = FastAPI(
    title="PyProjectManager",
    description="A git server with ability to form teams and projects for a Git repo",
    version="1.0"
)

@app.get("/health", tags=["system"])
def health():
    return {"status":"ok"}


@app.get("/stats", tags=["system"])
def stats(
    db: Session = Depends(getDb),
    current_user=Depends(getCurrentActiveUser),
):
    """Return simple counts for the project manager data."""
    return {
        "users": db.query(UserDb).count(),
        "teams": db.query(TeamDb).count(),
        "projects": db.query(ProjectDb).count(),
        "tasks": db.query(TaskDb).count(),
        "tasks_not_started": db.query(TaskDb).filter(TaskDb.status == TaskStatus.NOT_STARTED).count(),
        "tasks_in_progress": db.query(TaskDb).filter(TaskDb.status == TaskStatus.IN_PROGRESS).count(),
        "tasks_completed": db.query(TaskDb).filter(TaskDb.status == TaskStatus.COMPLETED).count(),
    }

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(teams_router)
app.include_router(project_router)
app.include_router(project_git_router)
app.include_router(git_router)
app.include_router(task_router)
