import pytest
from fastapi.testclient import TestClient

import fast


@pytest.fixture
def client(db):
    return TestClient(fast.app)


def new_card(client, name="Travel", debt=500, limit=2000):
    r = client.post("/cards", json={"date": "2026-11-01", "card_name": name, "debt": debt, "credit_limit": limit})
    assert r.status_code == 204, r.text


def cards(client):
    return {c["CCard"]: c for c in client.get("/cards").json()}


def test_empty_database(client):
    assert client.get("/cards").json() == []
    assert client.get("/rows").json() == []


def test_new_card_shows_up(client):
    new_card(client)

    assert cards(client)["Travel"] == {"CCard": "Travel", "total": 500, "CLimit": 2000, "utilization": 25.0}


def test_new_card_needs_a_positive_limit(client):
    r = client.post("/cards", json={"date": "2026-11-01", "card_name": "Bad", "debt": 0, "credit_limit": 0})

    assert r.status_code == 400


def test_spending_then_payment_updates_debt(client):
    new_card(client)

    assert client.post("/spending", json={"date": "2026-11-02", "amount": 100, "card_name": "Travel", "desc": "Food"}).status_code == 204
    assert cards(client)["Travel"]["total"] == 600

    assert client.post("/payments", json={"date": "2026-11-03", "payment": 250, "card_name": "Travel"}).status_code == 204
    assert cards(client)["Travel"]["total"] == 350
    assert cards(client)["Travel"]["utilization"] == 17.5


def test_unknown_card_returns_400_with_reason(client):
    r = client.post("/spending", json={"date": "2026-11-02", "amount": 10, "card_name": "Nope"})

    assert r.status_code == 400
    assert "Nope" in r.json()["detail"]


def test_bad_request_body_is_rejected(client):
    r = client.post("/payments", json={"date": "not-a-date", "payment": "lots", "card_name": "Travel"})

    assert r.status_code == 422


def test_patch_row_amount_recalculates(client):
    new_card(client, debt=100, limit=1000)
    client.post("/spending", json={"date": "2026-11-02", "amount": 50, "card_name": "Travel"})
    spend_id = client.get("/rows").json()[0]["id"]

    assert client.patch(f"/rows/{spend_id}", json={"amount": 10}).status_code == 204
    assert cards(client)["Travel"]["total"] == 110


def test_patch_row_date_and_description(client):
    new_card(client)
    row_id = client.get("/rows").json()[0]["id"]

    client.patch(f"/rows/{row_id}", json={"date": "2026-10-15", "desc": "Moved"})
    row = client.get("/rows").json()[0]

    assert (row["date"], row["desc"]) == ("2026-10-15", "Moved")


def test_patch_missing_row_returns_400(client):
    assert client.patch("/rows/999", json={"amount": 5}).status_code == 400


def test_limit_update(client):
    new_card(client)

    assert client.patch("/cards/Travel/limit", json={"credit_limit": 5000}).status_code == 204
    assert cards(client)["Travel"]["utilization"] == 10.0


def test_delete_row_and_delete_all(client):
    new_card(client, debt=100, limit=1000)
    client.post("/spending", json={"date": "2026-11-02", "amount": 50, "card_name": "Travel"})
    newest_id = client.get("/rows").json()[0]["id"]

    assert client.delete(f"/rows/{newest_id}").status_code == 204
    assert cards(client)["Travel"]["total"] == 100

    assert client.delete("/rows").status_code == 204
    assert client.get("/rows").json() == []


def test_spending_range_accepts_dates_in_either_order(client):
    new_card(client, debt=0, limit=1000)
    client.post("/spending", json={"date": "2026-11-02", "amount": 20, "card_name": "Travel"})

    r = client.get("/spending/range", params={"start": "2026-11-03", "end": "2026-11-01"})

    assert r.json() == [
        {"date": "2026-11-01", "amount": 0},
        {"date": "2026-11-02", "amount": 20},
        {"date": "2026-11-03", "amount": 0},
    ]


def test_spending_per_card(client):
    new_card(client, "Travel", debt=0, limit=1000)
    new_card(client, "Cashback", debt=0, limit=1000)
    client.post("/spending", json={"date": "2026-11-02", "amount": 20, "card_name": "Travel"})
    client.post("/spending", json={"date": "2026-11-02", "amount": 5, "card_name": "Cashback"})

    assert client.get("/spending/per-card").json() == [
        {"CCard": "Cashback", "amount": 5},
        {"CCard": "Travel", "amount": 20},
    ]


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:4173", "http://localhost:3000"])
def test_cors_allows_local_frontends(client, origin):
    r = client.get("/cards", headers={"Origin": origin})

    assert r.headers.get("access-control-allow-origin") == origin


def test_cors_blocks_other_sites(client):
    r = client.get("/cards", headers={"Origin": "http://evil.example"})

    assert "access-control-allow-origin" not in r.headers
