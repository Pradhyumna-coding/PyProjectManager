import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

DB_FILE = "projects.json"


class ProjectCreate(BaseModel):

    name: str
    description: str = ""
    owner: str


class ProjectUpdate(BaseModel):

    name: str | None = None
    description: str | None = None


def load_data():
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"next_id": 1, "projects": {}}


def save_data(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)


def get_owned_project(data, project_id, owner):
    project = data["projects"].get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if project["owner"] != owner:
        raise HTTPException(status_code=403, detail="Not your Project")
    return project


@app.post("/projects", status_code=201)
def create_project(payload: ProjectCreate):
    data = load_data()

    for project in data["projects"].values():
        if project["owner"] == payload.owner and project["name"] == payload.name:
            raise HTTPException(
                status_code=400,
                detail="Project already exists",
            )

    project_id = str(data["next_id"])
    data["next_id"] += 1

    project = {
        "id": project_id,
        "name": payload.name,
        "description": payload.description,
        "owner": payload.owner,
    }
    data["projects"][project_id] = project
    save_data(data)
    return project


@app.get("/projects")
def list_projects(owner: str | None = None):
    data = load_data()
    projects = list(data["projects"].values())
    if owner is not None:
        projects = [p for p in projects if p["owner"] == owner]
    return projects


@app.get("/projects/{project_id}")
def get_project(project_id: str, owner: str):
    data = load_data()
    return get_owned_project(data, project_id, owner)


@app.patch("/projects/{project_id}")
def update_project(project_id: str, owner: str, payload: ProjectUpdate):
    data = load_data()
    project = get_owned_project(data, project_id, owner)

    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        project[field] = value

    save_data(data)
    return project


@app.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, owner: str):
    data = load_data()
    get_owned_project(data, project_id, owner)
    del data["projects"][project_id]
    save_data(data)

