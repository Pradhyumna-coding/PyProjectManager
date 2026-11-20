# PyProjectManager

Team name : PyFlock

Team members : Pradhyumna K M, Shivansh, Brindavan, Prajrumba

---
<br>

# About

PyProjectManager is a Project Manager to manage code and task in a team and organising code.

# How to run
You need to use uv for using pyproject.toml else install all libraries in it using preferred installers

```
> uv sync
> uvicorn app/main:app --reload
```


# Libraries and packages used
- uv : To manages all packages and libraries
- fastapi : To create API for interaction
- pwdlib[argon2] : For password hashing
- sqlalchemy : For SQL Object Relation Mapping
- alembic : Database migration and incremental Schema Versioning
- pygit2 : To manage Pull requests and access file content in Python
- python-dotenv : To read .env and access variables in it

# Folder Structure
```text
PyProjectManager/
├── pyproject.toml
├── alembic.ini
├── manager.db
├── storage/
│   ├── projects/
|   |   └──project1.git
│   └── users/
|       └──userID1
|           └──folders.json
└── app/
    ├── main.py
    ├── api/
    │   ├── dependencies.py
    │   ├── auth.py
    │   ├── users.py
    │   ├── teams.py
    │   ├── projects.py
    │   ├── tasks.py
    │   └── git_http.py
    ├── core/
    │   ├── config.py
    │   └── security.py
    ├── database/
    │   ├── database.py
    │   ├── migrations/
    │   └── models/     
    │       ├── user.py
    │       ├── team.py
    │       ├── project.py
    │       └── task.py
    ├── datamodels/
    │   ├── user.py
    │   ├── team_schem.py
    │   ├── project_schema.py
    │   └── task_schema.py
    └── services/
        └── git_service.py  
```

---


