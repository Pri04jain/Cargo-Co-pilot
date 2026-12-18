#!/usr/bin/env python3
"""Re-upload a single demo document and report routing/validation/metrics."""
import pathlib
import time

import requests

BASE = "http://localhost:8000"
DEMO = pathlib.Path(__file__).resolve().parents[2] / "data" / "demo"
NAME = "commercial_invoice_po_mismatch.pdf"

t = requests.post(
    f"{BASE}/api/v1/auth/login",
    json={"email": "admin@apexfreight.com", "password": "demo_password_1"},
    timeout=30,
).json()["access_token"]
h = {"Authorization": f"Bearer {t}"}

with open(DEMO / NAME, "rb") as fh:
    up = requests.post(
        f"{BASE}/api/v1/documents/upload",
        headers=h,
        files={"file": (NAME, fh, "application/pdf")},
        timeout=120,
    )
doc = up.json()["document_id"]
print("uploaded", doc, flush=True)

status = "queued"
for _ in range(180):
    time.sleep(5)
    status = requests.get(
        f"{BASE}/api/v1/documents/{doc}/status", headers=h, timeout=30
    ).json()["status"]
    print(status, flush=True)
    if status in {"approved", "needs_review", "rejected", "failed"}:
        break

r = requests.get(f"{BASE}/api/v1/documents/{doc}/routing", headers=h, timeout=30).json()
print("routing:", r.get("decision"), "—", r.get("reason"))
v = requests.get(f"{BASE}/api/v1/documents/{doc}/validation", headers=h, timeout=30).json()
print("errors:", v.get("error_count"), "warnings:", v.get("warning_count"))
m = requests.get(f"{BASE}/api/v1/metrics", headers=h, timeout=30).json()
print("metrics:", m["total_documents"], m["by_status"])
