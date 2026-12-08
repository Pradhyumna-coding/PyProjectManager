from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.users import router as user_router
from app.api.teams import router as teams_router
from app.api.projects import router as project_router
from app.api.project_git import router as project_git_router
from app.api.git_http import router as git_router
from app.api.tasks import router as task_router


app = FastAPI(
    title="PyProjectManager",
    description="A git server with ability to form teams and projects for a Git repo",
    version="1.0"
)

@app.get("/health", tags=["system"])
def health():
    return {"status":"ok"}

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(teams_router)
app.include_router(project_router)
app.include_router(project_git_router)
app.include_router(git_router)
app.include_router(task_router)
