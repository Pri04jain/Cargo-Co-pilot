"""
Integration tests for auth endpoints.
Uses FastAPI's TestClient with a real (test) database or mocked DB.

Phase 1: We test against the running Docker DB.
In CI you'd spin up a separate test database via pytest fixtures.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_wrong_credentials():
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@nowhere.com", "password": "wrong"},
    )
    assert response.status_code == 401


def test_upload_requires_auth():
    """Uploading without a token should return 403 (no credentials)."""
    response = client.post("/api/v1/documents/upload")
    assert response.status_code in (401, 403, 422)


def test_list_documents_requires_auth():
    response = client.get("/api/v1/documents")
    assert response.status_code in (401, 403)


def _login(email: str, password: str) -> str:
    """Helper: log in and return the access token."""
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, f"Login failed for {email}: {resp.text}"
    return resp.json()["access_token"]


def test_tenant_isolation_documents():
    """
    Tenant A uploads a document. Tenant B must not see it in their document list,
    and must get 403/404 when fetching it directly.

    Requires the demo seed to have been run (make seed) so both tenants exist.
    Skip gracefully if the seed users are not present.
    """
    # Log in as tenant A
    resp_a = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@apexfreight.com", "password": "demo_password_1"},
    )
    resp_b = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@blueocean.com", "password": "demo_password_2"},
    )

    if resp_a.status_code != 200 or resp_b.status_code != 200:
        pytest.skip("Demo seed users not present — run `make seed` first")

    token_a = resp_a.json()["access_token"]
    token_b = resp_b.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Tenant A lists their documents and grabs the first ID
    list_resp = client.get("/api/v1/documents", headers=headers_a)
    assert list_resp.status_code == 200
    items = list_resp.json().get("items", [])

    if not items:
        pytest.skip("Tenant A has no documents — upload one first")

    doc_id = items[0]["id"]

    # Tenant B must not be able to fetch tenant A's document
    fetch_resp = client.get(f"/api/v1/documents/{doc_id}", headers=headers_b)
    assert fetch_resp.status_code in (403, 404), (
        f"Tenant B accessed tenant A's document {doc_id} — isolation broken! "
        f"Status: {fetch_resp.status_code}"
    )

    # Tenant B's own list must not contain tenant A's document
    list_b_resp = client.get("/api/v1/documents", headers=headers_b)
    assert list_b_resp.status_code == 200
    b_ids = {d["id"] for d in list_b_resp.json().get("items", [])}
    assert doc_id not in b_ids, (
        f"Tenant A's document {doc_id} appeared in tenant B's list — isolation broken!"
    )
