import sys
import time
import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"

passed = 0
failed = 0


def check(name, response, expected_status, test=None):
    global passed, failed
    ok = response.status_code == expected_status
    if ok and test is not None:
        try:
            ok = test(response.json())
        except Exception:
            ok = False
    if ok:
        passed = passed + 1
        print("PASS  " + name)
    else:
        failed = failed + 1
        print("FAIL  " + name + "   (got " + str(response.status_code) +
              ", expected " + str(expected_status) + ")   " + response.text[:150])


def get(path, headers=None):
    return requests.get(BASE + path, headers=headers)


def post(path, body=None, headers=None):
    return requests.post(BASE + path, json=body, headers=headers)


def post_form(path, data, headers=None):
    return requests.post(BASE + path, data=data, headers=headers)


def patch(path, body, headers=None):
    return requests.patch(BASE + path, json=body, headers=headers)


def put(path, body, headers=None):
    return requests.put(BASE + path, json=body, headers=headers)


def delete(path, headers=None):
    return requests.delete(BASE + path, headers=headers)


try:
    r = get("/health")
except requests.exceptions.ConnectionError:
    print("Cannot reach the server at " + BASE + ". Is it running?")
    sys.exit(1)

tag = str(int(time.time()))[-6:]

print("\n--- 1. Health ---")
check("GET /health", r, 200, lambda d: d["status"] == "ok")

print("\n--- 2. Auth and Users ---")
u1_data = {
    "username": "alice_" + tag,
    "fullname": "Alice User",
    "email": "alice_" + tag + "@example.com",
    "description": "Lead developer",
    "password": "password123",
}
u2_data = {
    "username": "bob_" + tag,
    "fullname": "Bob User",
    "email": "bob_" + tag + "@example.com",
    "description": "Team contributor",
    "password": "password456",
}

r_u1 = post("/users/signup", u1_data)
check("POST /users/signup user 1 -> 201", r_u1, 201, lambda d: "access_token" in d)
check("POST /users/signup duplicate username -> 409", post("/users/signup", u1_data), 409)
check("POST /users/signup bad email -> 422",
      post("/users/signup", {**u1_data, "username": "bad_" + tag, "email": "notanemail"}), 422)

r_u2 = post("/users/signup", u2_data)
check("POST /users/signup user 2 -> 201", r_u2, 201, lambda d: "access_token" in d)

check("POST /token wrong password -> 401",
      post_form("/token", {"username": u1_data["username"], "password": "wrong"}), 401)
r_tok1 = post_form("/token", {"username": u1_data["username"], "password": u1_data["password"]})
check("POST /token valid login -> 200", r_tok1, 200, lambda d: d["token_type"] == "bearer")

H1 = {"Authorization": "Bearer " + r_tok1.json()["access_token"]}
H2 = {"Authorization": "Bearer " + r_u2.json()["access_token"]}

check("GET /users/me without token -> 401", get("/users/me"), 401)
r_me1 = get("/users/me", H1)
check("GET /users/me -> 200", r_me1, 200, lambda d: d["username"] == u1_data["username"])
u1_id = r_me1.json()["user_id"]
u2_id = get("/users/me", H2).json()["user_id"]

check("GET /users/id/{user_id}", get("/users/id/" + u1_id, H1), 200, lambda d: d["user_id"] == u1_id)
check("GET /users/id/unknown -> 404", get("/users/id/00000000-0000-0000-0000-000000000000", H1), 404)
check("GET /users/{username}", get("/users/" + u1_data["username"], H2), 200,
      lambda d: d["username"] == u1_data["username"])
check("GET /users filter by username", get("/users?username=" + u1_data["username"], H1), 200,
      lambda d: len(d) >= 1)

check("PATCH /users/{user_id} own -> 200",
      patch("/users/" + u1_id, {"description": "Updated bio"}, H1), 200,
      lambda d: d["description"] == "Updated bio")
check("PATCH /users/{user_id} other user -> 403",
      patch("/users/" + u1_id, {"description": "Hacked"}, H2), 403)

check("PATCH /users/me/password wrong current -> 401",
      patch("/users/me/password", {"current_password": "wrong", "new_password": "newpass123"}, H1), 401)
check("PATCH /users/me/password valid -> 204",
      patch("/users/me/password", {"current_password": "password123", "new_password": "newpass123"}, H1), 204)
check("POST /token with new password -> 200",
      post_form("/token", {"username": u1_data["username"], "password": "newpass123"}), 200)

check("GET /users/{user_id}/folders own -> 200",
      get("/users/" + u1_id + "/folders", H1), 200, lambda d: "root" in d)
check("GET /users/{user_id}/folders other -> 403",
      get("/users/" + u1_id + "/folders", H2), 403)
check("PUT /users/{user_id}/folders own -> 200",
      put("/users/" + u1_id + "/folders", {"root": {"id": "root", "name": "Workspace", "items": [], "folders": []}}, H1), 200)

print("\n--- 3. Teams ---")
team_data = {
    "team_name": "Core Team " + tag,
    "slug": "core-team-" + tag,
    "description": "Backend team",
}
r_team = post("/teams/", team_data, H1)
check("POST /teams/ -> 201", r_team, 201, lambda d: d["slug"] == team_data["slug"])
team_id = r_team.json()["team_id"]

check("GET /teams/{team_id} -> 200", get("/teams/" + team_id, H1), 200, lambda d: d["team_id"] == team_id)
check("GET /teams/unknown -> 404", get("/teams/unknown-team-id", H1), 404)

check("POST /teams/{team_id}/members/add as non-lead -> 403",
      post("/teams/" + team_id + "/members/add", {"user_id": u2_id, "role": "contributor"}, H2), 403)
check("POST /teams/{team_id}/members/add as lead -> 201",
      post("/teams/" + team_id + "/members/add", {"user_id": u2_id, "role": "contributor"}, H1), 201,
      lambda d: d["user_id"] == u2_id and d["role"] == "contributor")
check("POST /teams/{team_id}/members/add duplicate -> 409",
      post("/teams/" + team_id + "/members/add", {"user_id": u2_id, "role": "reader"}, H1), 409)
check("POST /teams/{team_id}/members/add unknown user -> 404",
      post("/teams/" + team_id + "/members/add", {"user_id": "missing-user", "role": "reader"}, H1), 404)

check("GET /teams/{team_id}/members -> 200",
      get("/teams/" + team_id + "/members", H1), 200, lambda d: len(d) >= 1)
check("GET /teams/{team_id}/members/{user_id} -> 200",
      get("/teams/" + team_id + "/members/" + u2_id, H1), 200, lambda d: d["user_id"] == u2_id)
check("GET /teams/{team_id}/members/unknown -> 404",
      get("/teams/" + team_id + "/members/missing-user", H1), 404)

check("PATCH /teams/{team_id} without token -> 401",
      patch("/teams/" + team_id, {"description": "No auth"}), 401)
check("PATCH /teams/{team_id} -> 200",
      patch("/teams/" + team_id, {"description": "Updated team"}, H1), 200,
      lambda d: d["description"] == "Updated team")
check("PATCH /teams/unknown -> 404",
      patch("/teams/unknown-team-id", {"description": "Missing"}, H1), 404)

check("PATCH /teams/{team_id}/members/{user_id} as non-lead -> 403",
      patch("/teams/" + team_id + "/members/" + u2_id, {"role": "reader"}, H2), 403)
check("PATCH /teams/{team_id}/members/{user_id} as lead -> 200",
      patch("/teams/" + team_id + "/members/" + u2_id, {"role": "reader"}, H1), 200,
      lambda d: d["role"] == "reader")
check("PATCH /teams/{team_id}/members/unknown -> 404",
      patch("/teams/" + team_id + "/members/missing-user", {"role": "reader"}, H1), 404)

print("\n--- 4. Projects and Git ---")
proj_slug = "proj-" + tag
pub_slug = "pub-" + tag

r_proj = post("/projects/createProject", {
    "project_name": "Private App " + tag,
    "description": "Private test project",
    "is_private": True,
    "owner_user_id": u1_id,
    "slug": proj_slug,
}, H1)
check("POST /projects/createProject private -> 201", r_proj, 201, lambda d: d["slug"] == proj_slug)
proj_id = r_proj.json()["project_id"]

check("POST /projects/createProject duplicate slug -> 409",
      post("/projects/createProject", {
          "project_name": "Dup App",
          "description": "Dup",
          "is_private": True,
          "owner_user_id": u1_id,
          "slug": proj_slug,
      }, H1), 409)
check("POST /projects/createProject no owner -> 422",
      post("/projects/createProject", {
          "project_name": "No Owner",
          "description": "Invalid",
          "is_private": True,
          "slug": "no-owner-" + tag,
      }, H1), 422)
check("POST /projects/createProject unauthenticated -> 401",
      post("/projects/createProject", {
          "project_name": "Unauth",
          "description": "Invalid",
          "is_private": True,
          "owner_user_id": u1_id,
          "slug": "unauth-" + tag,
      }), 401)

check("POST /projects/createProject public -> 201",
      post("/projects/createProject", {
          "project_name": "Public App " + tag,
          "description": "Public test project",
          "is_private": False,
          "owner_user_id": u1_id,
          "slug": pub_slug,
      }, H1), 201)

check("GET /projects/{slug} owner -> 200", get("/projects/" + proj_slug, H1), 200)
check("GET /projects/{slug} private as other -> 403", get("/projects/" + proj_slug, H2), 403)
check("GET /projects/{slug} public as other -> 200", get("/projects/" + pub_slug, H2), 200)
check("GET /projects/unknown -> 404", get("/projects/no-such-slug-" + tag, H1), 404)

check("PATCH /projects/{slug} as owner -> 200",
      patch("/projects/" + proj_slug, {"description": "Updated project", "owner_user_id": u1_id}, H1), 200,
      lambda d: d["description"] == "Updated project")
check("PATCH /projects/{slug} as other -> 403",
      patch("/projects/" + proj_slug, {"description": "Nope", "owner_user_id": u1_id}, H2), 403)

check("GET /projects/{slug}/branches -> 200",
      get("/projects/" + proj_slug + "/branches", H1), 200, lambda d: isinstance(d, list))
check("GET /projects/{slug}/tree/README.md on empty repo -> 404",
      get("/projects/" + proj_slug + "/tree/README.md", H1), 404)

print("\n--- 5. Tasks ---")
r_task = post("/projects/" + proj_slug + "/tasks/createTask", {
    "project_id": proj_id,
    "title": "Setup CI",
    "description": "Add test runner",
    "assigned_to": u1_id,
    "priority": "high",
    "status": "not_started",
}, H1)
check("POST /projects/{slug}/tasks/createTask -> 201", r_task, 201,
      lambda d: d["title"] == "Setup CI" and d["priority"] == "high")
task_id = r_task.json()["task_id"]

check("POST /projects/{slug}/tasks/createTask wrong project_id -> 422",
      post("/projects/" + proj_slug + "/tasks/createTask", {
          "project_id": "wrong-id",
          "title": "Bad",
          "description": "Bad",
          "priority": "low",
          "status": "not_started",
      }, H1), 422)
check("POST /projects/{slug}/tasks/createTask as non-member -> 403",
      post("/projects/" + pub_slug + "/tasks/createTask", {
          "project_id": proj_id,
          "title": "Blocked",
          "description": "Blocked",
          "priority": "low",
          "status": "not_started",
      }, H2), 403)

check("GET /projects/{slug}/tasks -> 200",
      get("/projects/" + proj_slug + "/tasks", H1), 200, lambda d: len(d) == 1)
check("GET /projects/{slug}/tasks?status=not_started -> 200",
      get("/projects/" + proj_slug + "/tasks?status=not_started", H1), 200, lambda d: len(d) == 1)
check("GET /projects/{slug}/tasks/{taskId} -> 200",
      get("/projects/" + proj_slug + "/tasks/" + task_id, H1), 200, lambda d: d["task_id"] == task_id)
check("GET /projects/{slug}/tasks/unknown -> 404",
      get("/projects/" + proj_slug + "/tasks/missing-task", H1), 404)

check("GET /stats without token -> 401", get("/stats"), 401)
check("GET /stats with token -> 200", get("/stats", H1), 200,
      lambda d: d["users"] == 2 and d["teams"] == 1
      and d["projects"] == 2 and d["tasks"] == 1
      and d["tasks_not_started"] == 1
      and d["tasks_in_progress"] == 0
      and d["tasks_completed"] == 0)

check("PATCH /projects/{slug}/tasks/{taskId} -> 200",
      patch("/projects/" + proj_slug + "/tasks/" + task_id, {"status": "in_progress"}, H1), 200,
      lambda d: d["status"] == "in_progress")
check("DELETE /projects/{slug}/tasks/{taskId} -> 204",
      delete("/projects/" + proj_slug + "/tasks/" + task_id, H1), 204)
check("GET deleted task -> 404",
      get("/projects/" + proj_slug + "/tasks/" + task_id, H1), 404)

print("\n--- 6. Cleanup and Deletes ---")

# Pause for tester adn then clear
# input("\nPress Enter to clear")

check("DELETE /projects/{slug} as other -> 403", delete("/projects/" + pub_slug, H2), 403)
check("DELETE /projects/{slug} private as owner -> 204", delete("/projects/" + proj_slug, H1), 204)
check("DELETE /projects/{slug} public as owner -> 204", delete("/projects/" + pub_slug, H1), 204)
check("GET deleted project -> 404", get("/projects/" + proj_slug, H1), 404)

check("DELETE /teams/{team_id}/members/{user_id} as non-lead -> 403",
      delete("/teams/" + team_id + "/members/" + u2_id, H2), 403)
check("DELETE /teams/{team_id}/members/{user_id} as lead -> 200",
      delete("/teams/" + team_id + "/members/" + u2_id, H1), 200)
check("DELETE /teams/{team_id} as non-lead -> 403",
      delete("/teams/" + team_id, H2), 403)
check("DELETE /teams/{team_id} as lead -> 200",
      delete("/teams/" + team_id, H1), 200)

check("DELETE /users/{user_id} other -> 403", delete("/users/" + u1_id, H2), 403)
check("DELETE /users/{user_id} own -> 204", delete("/users/" + u1_id, H1), 204)
check("DELETE /users/{user_id} user 2 own -> 204", delete("/users/" + u2_id, H2), 204)
check("GET /users/me after disable -> 401", get("/users/me", H1), 401)

print("\nPassed: " + str(passed) + "   Failed: " + str(failed))
sys.exit(1 if failed > 0 else 0)