from fastapi import FastAPI
from .api import teams,auth

app = FastAPI()

app.include_router(teams.router)
app.include_router(auth.router)