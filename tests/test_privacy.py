"""Export, erase, retention and audit."""

import json

import pytest

from app.cost import tokens_this_month
from app.retention import ERASED, purge_old_text
from tests.api_helpers import client_for

LEAVE = {"question": "How many days of annual leave do I get?"}


@pytest.fixture
def asha(services):
    client = client_for(services, "asha")
    answer = client.post("/api/ask", json=LEAVE).json()
    client.post("/api/feedback", json={"interaction_id": answer["interaction_id"], "rating": 1})
    client.post(
        "/api/tickets",
        headers={"Idempotency-Key": "key-privacy-1"},
        json={"title": "Broken chair", "body": "My chair at desk 9 is broken"},
    )
    return client


@pytest.mark.req("FR-12")
def test_a_person_can_download_their_data(asha):
    data = asha.get("/api/me/data").json()
    assert data["profile"]["email"] == "asha@acme.example"
    assert len(data["questions"]) == len(data["tickets"]) == len(data["feedback"]) == 1
    assert "password" not in json.dumps(data)


@pytest.mark.req("FR-13")
def test_erase_removes_text_but_keeps_the_token_count(services, asha):
    with services.db.session() as conn:
        before = tokens_this_month(conn, "acme", services.clock())
    assert asha.delete("/api/me/data").json() == {"questions": 1, "feedback": 1, "tickets": 1}
    with services.db.session() as conn:
        assert tokens_this_month(conn, "acme", services.clock()) == before > 0
        left = conn.execute("SELECT question_masked FROM interactions").fetchall()
    assert [r[0] for r in left] == [ERASED]
    after = asha.get("/api/me/data").json()
    assert after["questions"] == [] and after["tickets"][0]["body"] == ERASED


@pytest.mark.req("NFR-PRV-02")
def test_old_questions_are_purged(services, asha, clock):
    assert purge_old_text(services.db, 90, clock()) == 0
    clock.now += 91 * 86_400
    assert purge_old_text(services.db, 90, clock()) == 1


@pytest.mark.req("FR-10")
def test_admin_sees_an_intact_audit_log_for_own_organisation(services, asha):
    body = client_for(services, "admin").get("/api/admin/audit").json()
    actions = {event["action"] for event in body["events"]}
    assert body["chain_intact"] and {"login", "ticket_created"} <= actions
    assert all(event["actor_id"] != "u-gita" for event in body["events"])


@pytest.mark.req("FR-10")
def test_audit_log_hides_other_tenants(services, asha):
    gita = client_for(services, "gita")
    gita.post(
        "/api/tickets",
        headers={"Idempotency-Key": "key-gita-1"},
        json={"title": "Globex issue", "body": "Globex desk chair needs repair"},
    )
    body = client_for(services, "admin").get("/api/admin/audit").json()
    assert body["chain_intact"] is True
    assert all(event["actor_id"] != "u-gita" for event in body["events"])


@pytest.mark.req("FR-12")
def test_data_export_is_isolated_to_signed_in_user(services, asha):
    farid_data = client_for(services, "farid").get("/api/me/data").json()
    assert farid_data["questions"] == []
    assert farid_data["feedback"] == []
    assert farid_data["tickets"] == []


@pytest.mark.req("FR-13")
def test_erase_is_repeatable_and_isolated(services, asha):
    farid = client_for(services, "farid")
    farid.post("/api/ask", json=LEAVE)
    second = asha.delete("/api/me/data")
    assert second.status_code == 200
    assert asha.delete("/api/me/data").json()["questions"] == 0
    farid_data = farid.get("/api/me/data").json()
    assert (
        len(farid_data["questions"]) == 1
        and "annual leave" in farid_data["questions"][0]["question_masked"].lower()
    )
