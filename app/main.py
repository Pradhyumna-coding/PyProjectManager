from fastapi import FastAPI
from app.api.auth import router as auth_router
from app.api.users import router as user_router
from app.api.projects import router as project_router
from app.api.git_http import router as git_router


app = FastAPI()
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(project_router)
app.include_router(git_router)
