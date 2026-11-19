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