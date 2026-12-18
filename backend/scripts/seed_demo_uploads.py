#!/usr/bin/env python3
"""Upload the curated demo set sequentially and wait for each to finish.

Run on the host against the local stack:
    python3 backend/scripts/seed_demo_uploads.py

Each document is uploaded via the real API and polled to a terminal status so
the demo database ends with a small, fully processed set of documents.
"""
import json
import pathlib
import sys
import time

import requests

BASE = "http://localhost:8000"
DEMO_DIR = pathlib.Path(__file__).resolve().parents[2] / "data" / "demo"

FILES = [
    ("bill_of_lading.pdf", "application/pdf"),
    ("bill_of_lading_scan.png", "image/png"),
    ("commercial_invoice_matching_po.pdf", "application/pdf"),
    ("commercial_invoice_po_mismatch.pdf", "application/pdf"),
    ("packing_list.pdf", "application/pdf"),
    ("packing_list_weight_discrepancy.pdf", "application/pdf"),
]

TERMINAL = {"approved", "needs_review", "rejected", "failed"}


def login() -> str:
    r = requests.post(
        f"{BASE}/api/v1/auth/login",
        json={"email": "admin@apexfreight.com", "password": "demo_password_1"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def main() -> int:
    token = login()
    headers = {"Authorization": f"Bearer {token}"}
    results = []

    for idx, (name, mime) in enumerate(FILES, 1):
        path = DEMO_DIR / name
        if not path.exists():
            print(f"!! missing demo file: {path}")
            return 1
        print(f"[{idx}/{len(FILES)}] uploading {name} …", flush=True)
        with open(path, "rb") as fh:
            up = requests.post(
                f"{BASE}/api/v1/documents/upload",
                headers=headers,
                files={"file": (name, fh, mime)},
                timeout=120,
            )
        if up.status_code != 202:
            print(f"!! upload failed {up.status_code}: {up.text[:200]}")
            return 1
        doc_id = up.json()["document_id"]

        deadline = time.time() + 900
        status = "queued"
        while time.time() < deadline:
            time.sleep(5)
            st = requests.get(
                f"{BASE}/api/v1/documents/{doc_id}/status",
                headers=headers, timeout=30,
            )
            if st.status_code == 401:
                token = login()
                headers = {"Authorization": f"Bearer {token}"}
                continue
            status = st.json().get("status", status)
            print(f"    {name}: {status}", flush=True)
            if status in TERMINAL:
                break
        results.append((name, doc_id, status))

    print("\n=== demo set results ===")
    for name, doc_id, status in results:
        print(f"{status:14s} {name}  ({doc_id})")

    print("\n=== validation / routing highlights ===")
    for name, doc_id, _ in results:
        v = requests.get(f"{BASE}/api/v1/documents/{doc_id}/validation",
                         headers=headers, timeout=30).json()
        fails = [r for r in v.get("results", []) if r.get("status") == "fail"]
        r_ = requests.get(f"{BASE}/api/v1/documents/{doc_id}/routing",
                          headers=headers, timeout=30).json()
        print(f"\n{name}")
        print(f"  routing: {r_.get('decision')} — {r_.get('reason')}")
        for f in fails:
            print(f"  [{f.get('severity')}] {f.get('message', '')[:110]}")

    m = requests.get(f"{BASE}/api/v1/metrics", headers=headers, timeout=30).json()
    print("\n=== metrics ===")
    print(json.dumps(m, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
