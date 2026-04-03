import pytest
import app as app_module


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr(app_module, "DB_NAME", db_path)
    app_module.init_db()
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c


# ---------- HEALTH ----------

def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


# ---------- CLIENTS ----------

def test_get_clients_empty(client):
    res = client.get("/clients")
    assert res.status_code == 200
    assert res.get_json() == []


def test_add_client(client):
    res = client.post("/clients", json={"name": "Alice", "age": 25, "weight": 60.0})
    assert res.status_code == 201
    assert "Alice" in res.get_json()["message"]


def test_add_client_missing_name(client):
    res = client.post("/clients", json={"age": 25})
    assert res.status_code == 400
    assert "name" in res.get_json()["error"]


def test_add_duplicate_client(client):
    client.post("/clients", json={"name": "Bob"})
    res = client.post("/clients", json={"name": "Bob"})
    assert res.status_code == 409


def test_get_client(client):
    client.post("/clients", json={"name": "Carol", "age": 30})
    res = client.get("/clients/Carol")
    assert res.status_code == 200
    data = res.get_json()
    assert data["name"] == "Carol"
    assert data["age"] == 30


def test_get_client_not_found(client):
    res = client.get("/clients/Ghost")
    assert res.status_code == 404


def test_get_clients_list(client):
    client.post("/clients", json={"name": "Dave"})
    client.post("/clients", json={"name": "Eve"})
    res = client.get("/clients")
    names = [c["name"] for c in res.get_json()]
    assert "Dave" in names
    assert "Eve" in names


# ---------- PROGRAM ----------

def test_generate_program(client):
    client.post("/clients", json={"name": "Frank"})
    res = client.post("/clients/Frank/program")
    assert res.status_code == 200
    data = res.get_json()
    assert data["client"] == "Frank"
    assert "program" in data
    assert "type" in data


def test_generate_program_not_found(client):
    res = client.post("/clients/Nobody/program")
    assert res.status_code == 404


# ---------- WORKOUTS ----------

def test_add_workout(client):
    client.post("/clients", json={"name": "Grace"})
    res = client.post("/clients/Grace/workouts", json={
        "date": "2026-04-01",
        "workout_type": "Strength",
        "duration_min": 60,
        "notes": "Good session"
    })
    assert res.status_code == 201


def test_get_workouts(client):
    client.post("/clients", json={"name": "Hank"})
    client.post("/clients/Hank/workouts", json={
        "date": "2026-04-01", "workout_type": "Cardio", "duration_min": 45
    })
    res = client.get("/clients/Hank/workouts")
    assert res.status_code == 200
    workouts = res.get_json()
    assert len(workouts) == 1
    assert workouts[0]["workout_type"] == "Cardio"


def test_add_workout_client_not_found(client):
    res = client.post("/clients/Ghost/workouts", json={"date": "2026-04-01"})
    assert res.status_code == 404


# ---------- MEMBERSHIP ----------

def test_get_membership(client):
    client.post("/clients", json={"name": "Iris", "membership_status": "Active", "membership_end": "2026-12-31"})
    res = client.get("/clients/Iris/membership")
    assert res.status_code == 200
    data = res.get_json()
    assert data["membership_status"] == "Active"
    assert data["membership_end"] == "2026-12-31"


def test_get_membership_not_found(client):
    res = client.get("/clients/Ghost/membership")
    assert res.status_code == 404


# ---------- PROGRESS ----------

def test_add_and_get_progress(client):
    client.post("/clients", json={"name": "Jake"})
    client.post("/clients/Jake/progress", json={"week": "Week 1", "adherence": 85})
    client.post("/clients/Jake/progress", json={"week": "Week 2", "adherence": 90})
    res = client.get("/clients/Jake/progress")
    assert res.status_code == 200
    records = res.get_json()
    assert len(records) == 2
    assert records[0]["adherence"] == 85


def test_add_progress_missing_fields(client):
    client.post("/clients", json={"name": "Kim"})
    res = client.post("/clients/Kim/progress", json={"week": "Week 1"})
    assert res.status_code == 400


def test_add_progress_client_not_found(client):
    res = client.post("/clients/Ghost/progress", json={"week": "Week 1", "adherence": 70})
    assert res.status_code == 404


# ---------- UPDATE CLIENT ----------

def test_update_client(client):
    client.post("/clients", json={"name": "Leo", "age": 22, "weight": 70.0})
    res = client.patch("/clients/Leo", json={"age": 23, "weight": 72.0})
    assert res.status_code == 200
    assert "updated" in res.get_json()["message"]


def test_update_client_not_found(client):
    res = client.patch("/clients/Ghost", json={"age": 30})
    assert res.status_code == 404


def test_update_client_no_valid_fields(client):
    client.post("/clients", json={"name": "Mia"})
    res = client.patch("/clients/Mia", json={"invalid_field": "value"})
    assert res.status_code == 400


def test_update_reflects_in_get(client):
    client.post("/clients", json={"name": "Nina", "age": 28})
    client.patch("/clients/Nina", json={"age": 29, "membership_status": "Expired"})
    res = client.get("/clients/Nina")
    data = res.get_json()
    assert data["age"] == 29
    assert data["membership_status"] == "Expired"


# ---------- DELETE CLIENT ----------

def test_delete_client(client):
    client.post("/clients", json={"name": "Oscar"})
    res = client.delete("/clients/Oscar")
    assert res.status_code == 200
    assert "deleted" in res.get_json()["message"]


def test_delete_client_removes_from_list(client):
    client.post("/clients", json={"name": "Paula"})
    client.delete("/clients/Paula")
    res = client.get("/clients/Paula")
    assert res.status_code == 404


def test_delete_client_not_found(client):
    res = client.delete("/clients/Ghost")
    assert res.status_code == 404


def test_delete_removes_workouts(client):
    client.post("/clients", json={"name": "Quinn"})
    client.post("/clients/Quinn/workouts", json={"date": "2026-04-03", "workout_type": "Cardio"})
    client.delete("/clients/Quinn")
    res = client.get("/clients/Quinn/workouts")
    assert res.status_code == 404
