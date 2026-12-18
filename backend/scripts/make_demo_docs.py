#!/usr/bin/env python3
"""Generate the curated product demo document set under data/demo/.

Six documents with product-like filenames, derived from the synthetic
generator but tuned so each shows a distinct, intended outcome:
  1. bill_of_lading.pdf                 — clean BOL, valid container numbers
  2. bill_of_lading_scan.png            — noisy scanned BOL (OCR path)
  3. commercial_invoice_matching_po.pdf — totals reconcile with PO-APE-001
  4. commercial_invoice_po_mismatch.pdf — total ~6% above PO-APE-002
  5. packing_list.pdf                   — clean packing list
  6. packing_list_weight_discrepancy.pdf — carton weights don't sum to total

Invoice line items are rescaled so that subtotal + freight equals the target
total (PO amount, or PO + 6%), which keeps invoice math validation clean and
makes the PO cross-check the only difference between docs 3 and 4. Seller
names match the PO supplier so the supplier cross-check passes.
"""
import importlib.util
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GEN_PATH = REPO / "data" / "synthetic" / "generate.py"
OUT = REPO / "data" / "demo"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("synthgen", GEN_PATH)
g = importlib.util.module_from_spec(spec)
sys.modules["synthgen"] = g
spec.loader.exec_module(g)

random.seed(7)  # stable demo content

PO_MATCH = {"number": "PO-APE-001", "total": 15250.0, "supplier": "Shenzhen Electronics Co. Ltd"}
PO_MISMATCH = {"number": "PO-APE-002", "total": 8400.0, "supplier": "Shanghai Textile Exports"}


def valid_container(prefix: str, digits: str) -> str:
    """Append a correct ISO 6346 check digit to prefix + 6 digits."""
    char_values = {}
    v = 10
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        while v % 11 == 0:
            v += 1
        char_values[ch] = v
        v += 1
    body = prefix + digits
    total = 0
    for i, ch in enumerate(body):
        total += (char_values[ch] if ch.isalpha() else int(ch)) * (2 ** i)
    remainder = total % 11
    return body + str(0 if remainder == 10 else remainder)


def scale_invoice_to_total(data: dict, target_total: float) -> None:
    """Rescale line items so subtotal + freight == target_total (2dp)."""
    freight = data.get("tax_or_freight", 0.0)
    items = data["line_items"]
    current_subtotal = sum(it["line_total"] for it in items)
    desired_subtotal = target_total - freight
    factor = desired_subtotal / current_subtotal if current_subtotal else 1.0
    new_subtotal = 0.0
    for it in items:
        it["unit_price"] = round(it["unit_price"] * factor, 2)
        it["line_total"] = round(it["quantity"] * it["unit_price"], 2)
        new_subtotal += it["line_total"]
    data["subtotal"] = round(new_subtotal, 2)
    data["total_amount"] = round(new_subtotal + freight, 2)


# ── 1. Clean Bill of Lading with valid container numbers ────────────────────
data, _ = g.generate_bol(11, "demo")
containers = [valid_container("MSCU", "601815"), valid_container("TEMU", "830166")]
data["container_numbers"] = containers
data["seal_numbers"] = ["SL483920", "SL114775"]
g._make_pdf_bol(OUT / "bill_of_lading.pdf", data)

# ── 2. Scanned Bill of Lading (rotated + noise → OCR path) ──────────────────
data, _ = g.generate_bol(12, "demo")
data["container_numbers"] = [valid_container("CMAU", "224817")]
data["seal_numbers"] = ["SL903118"]
tmp_pdf = OUT / "_tmp_bol.pdf"
g._make_pdf_bol(tmp_pdf, data)
g._add_scan_noise(tmp_pdf, OUT / "bill_of_lading_scan.png", rotate=3)
tmp_pdf.unlink()

# ── 3. Invoice reconciling with PO-APE-001 ────────────────────────────────────
data, _ = g.generate_invoice(101, "demo", po_number=PO_MATCH["number"],
                             po_total=PO_MATCH["total"], currency="USD")
scale_invoice_to_total(data, PO_MATCH["total"])
data["seller_name"] = PO_MATCH["supplier"]
data["po_reference"] = PO_MATCH["number"]
g._make_pdf_invoice(OUT / "commercial_invoice_matching_po.pdf", data)

# ── 4. Invoice ~6% above PO-APE-002 ──────────────────────────────────────────
data, _ = g.generate_invoice(102, "demo", po_number=PO_MISMATCH["number"],
                             po_total=PO_MISMATCH["total"], currency="USD")
scale_invoice_to_total(data, round(PO_MISMATCH["total"] * 1.06, 2))
data["seller_name"] = PO_MISMATCH["supplier"]
data["po_reference"] = PO_MISMATCH["number"]
g._make_pdf_invoice(OUT / "commercial_invoice_po_mismatch.pdf", data)

# ── 5. Clean packing list ────────────────────────────────────────────────────
data, _ = g.generate_packing_list(201, "demo")
g._make_pdf_packing(OUT / "packing_list.pdf", data)

# ── 6. Packing list whose carton weights don't sum to the stated total ───────
data, _ = g.generate_packing_list(202, "demo", introduce_issues=["wrong_weight"])
g._make_pdf_packing(OUT / "packing_list_weight_discrepancy.pdf", data)

print("Generated demo set:")
for f in sorted(OUT.iterdir()):
    print(" -", f.name, f"{f.stat().st_size // 1024} KB")
