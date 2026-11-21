# Ideas:
- Allow connecting to github which allows them to see the project created there too in the project structure
- CI/CD with Docker
- Automatic TypeChecking and indexing
- Automatic language identification
- Automatically Generate Documentation from docstrings

Comments
- use APIRouter which allows defining endpoints in different folder
- use Annotated for limiting with query or other parameters
- Literal can be used in place of Enum as it just forces a check without requireing a new class and using . operator by storing actual value.

# Project Structure
```
PyProjectManager/
├── pyproject.toml
├── alembic.ini
├── manager.db
├── storage/
│   └── projects/
        └──project1.git
│   └── users/
        └──userID1
            └──folders.json
└── app/
    ├── main.py (Brindavan)
        -app, middleware, health, status endpoint
    ├── api/
    │   ├── dependencies.py (Pradhyumna) - Done
                -Functions:  *getCurrentUser, *getCurrentActiveUser,*getUserProjectAccess,
                *getGitUser
    │   ├── auth.py (Pradhyumna) - Done
                -Endpoints : login(users/login), SignUp(users/signup), Token Generator,
    │   ├── users.py (Pradhyumna) - Done
                -Endpoints: *getUserId(users/id/{userId}), *getUserName(users/{username}),
                *deleteUser(users/{userId}), *patchUser(users/{userId}), 
                    *getFolderStructure(users/{userId}/folders), *pathFolderStructure(users/{userId}/folders)
    │   ├── teams.py (Brindavan) - Done
                -Endpoints: createTeam(users/{userId}/createTeam),postTeam("/teams/"),getTeam(teams/{teamId}), deleteTeam(teams/{teamId}), patchTeam(teams/{teamId}), 
                getTeamMembers(teams/{teamId}/members), modifyTeamMembers(teams/{teamId}/members/modify), addTeamMembers(teams/{teamId}/members/add)
    │   ├── projects.py (Prajrumba)
                -Endpoints: createProject(projects/createProject), getProject(projects/{projectSlug})
                    deleteProject(projects/{projectSlug}), patchProject(projects/{projectSlug})
                    projectTree(project/{projectSlug}/project-tree)
    │   ├── tasks.py (Shivansh)
                -Endpoints: createTask(projects/{projectSlug}/tasks/createTask), getTasks(projects/{projectSlug}/tasks) 
                deleteTask(projects/{projectSlug}/tasks), patchTask(projects/{projectSlug}/tasks), 
    │   └── git_http.py (Pradhyumna) - Done
                -Git endpoints: repos/{projectSlug}.git/info/refs, repos/{projectSlug}.git/info/git-upload-pack, repos/{projectSlug}.git/info/git-receive-pack
    ├── core/
    │   ├── config.py
            Globals : SECRET_KEY, ALGORITHM, ACCESS_TOKEN_LIMIT, DATABASE_URL
    │   └── security.py
            Passwords : verifyPassword, getPasswordHash, createAccessToken
    ├── database/
    │   ├── database.py ()
            - engine,  getDb, 
            - getUserById, getUserByName, createUser, disableUser, modifyUser (Pradhyumna)
            - createTeam, getTeamById, deleteTeam, modifyTeam, getTeamMembers, addTeamMember, modifyTeamMember, removeTeamMember (Brindavan)
            - getProjectById, getProjectBySlug, getProjectMembers( add filters with Enum for access), getProjectAccess (return with Enum), createProject, deleteProject, modifyProject, (Prajrumba)
            - createTask, getTaskById, deleteTask, patchTask (Shivansh)
    │   ├── migrations/
    │   └── dataschema/ (as given below)
    │       ├── user.py (Pradhyumna)
    │       ├── team.py (Brindavan)
    │       ├── project.py (Prajrumba)
    │       └── task.py (Shivansh)
    ├── datamodels/ (as given below)
    │   ├── user.py (Pradhyumna)
    │   ├── team.py (Brindavan)
    │   ├── project.py (Prajrumba)
    │   └── task.py (Shivansh)
    └── services/
        └── git_service.py (Pradhyumna)
            - init_bare_repo, get_file_blob, get_commit_history, get_tree_entries

<!-- 
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_projects.py
│   └── test_tasks.py 
-->

```

# DataModels

## Fastapi models
```
UserBase:
    username
    email
    user_id
    fullname
    disabled
    description
    created_at
UserLogin(UserBase):
    password

Team:
    name
    id
    slug
    description
    created_at
    created_by
    team_lead_id

```


## DB Models / DB Columns
```
users:
    username
    email
    user_id (unique primary)
    fullname 
    disabled
    hashed_password
    created_at
    description

teams:
    team_id (primary key)#auto generated
    team_name
    slug
    description 
    created_at
    created_by # auto
    team_lead_id #

team_members:
    id 
    team_id (foreign key)
    user_id (foreign key)
    role
    joined_at

projects:
    project_id
    project_name
    slug
    description
    is_private
    owner_user_id
    owner_team_id
    default_branch
    created_at
    updated_at

tasks:
    task_id
    project_id (foreign key)
    title
    description
    status
    priority
    created_by (foreign key)
    assigned_to (foreign key)
    created_at
    updated_at

```

# Folders
- For Folder structure viewing use json structure

## Folder structure representation

```
{
    "root" : {
        "id" : "root",
        "name" : "Workspace",
        "items" : [
            {
                "project_id": "",
                "type": "internal",
                "project_slug": "",
                "project_name" : ""
            },
            {
                "id": "",
                "type": "external",
                "project_name": "",
                "url": ""
            }
        ],
        "folders" : [
            {
                "id" : "",
                "name" : "folder_name",
                "items" : [],
                "folders" : [],
            }
        ]

    }
}
```
