"""The background queue."""

import pytest

from app.jobs import STALE_SECONDS, JobQueue
from app.worker import run_once
from tests.api_helpers import client_for

DOC = {
    "id": "gym-policy",
    "title": "Gym Policy",
    "department": "general",
    "body": "## Gym\nThe gym opens at 6 am.",
}


@pytest.fixture
def queue(services):
    return JobQueue(services.db, services.clock)


@pytest.mark.req("FR-14")
def test_upload_returns_at_once_and_the_worker_finishes_it(services, users, queue):
    client = client_for(services, "admin")
    reply = client.post("/api/admin/ingest-jobs", json=DOC)
    assert reply.status_code == 202
    job = f"/api/admin/jobs/{reply.json()['job_id']}"
    assert client.get(job).json()["status"] == "queued"
    assert run_once(services, queue) and not run_once(services, queue)
    assert client.get(job).json()["status"] == "done"
    assert services.rag.find(users["asha"], "when does the gym open")


@pytest.mark.req("NFR-REL-05")
def test_the_same_job_is_queued_once(queue):
    first, second = queue.enqueue("acme", "ingest", DOC), queue.enqueue("acme", "ingest", DOC)
    assert first[0] == second[0] and first[1] and not second[1]


@pytest.mark.req("NFR-REL-05")
def test_failures_back_off_then_die(services, queue, clock):
    queue.enqueue("acme", "unknown-kind", {})
    for _ in range(3):
        assert run_once(services, queue)
        assert not run_once(services, queue)  # waiting for the retry time
        clock.now += 60
    with services.db.session() as conn:
        row = conn.execute("SELECT status, attempts, last_error FROM jobs").fetchone()
    assert tuple(row) == ("dead", 3, "ValueError")


@pytest.mark.req("NFR-REL-05")
def test_a_crashed_workers_job_is_taken_again(queue, clock):
    queue.enqueue("acme", "ingest", DOC)
    assert queue.claim().attempts == 1 and queue.claim() is None
    clock.now += STALE_SECONDS + 1
    assert queue.claim().attempts == 2


@pytest.mark.req("FR-14")
def test_ingest_jobs_require_admin_and_stay_within_tenant(services):
    from app import repo
    from app.domain import User
    from app.security import hash_password
    from tests.conftest import PASSWORD

    assert (
        client_for(services, "asha").post("/api/admin/ingest-jobs", json=DOC).status_code == 403
    )
    admin = client_for(services, "admin")
    first = admin.post("/api/admin/ingest-jobs", json=DOC)
    second = admin.post("/api/admin/ingest-jobs", json=DOC)
    assert first.status_code == 202 and first.json()["new"] is True
    assert second.status_code == 202 and second.json()["new"] is False

    g_admin = User("u-g-admin", "globex", "gadmin@globex.example", "admin")
    with services.db.session(write=True) as conn:
        repo.add_user(conn, g_admin, hash_password(PASSWORD))
    globex_client = client_for(services)
    assert (
        globex_client.post(
            "/api/login", json={"email": "gadmin@globex.example", "password": PASSWORD}
        ).status_code
        == 200
    )
    assert globex_client.get(f"/api/admin/jobs/{first.json()['job_id']}").status_code == 404
