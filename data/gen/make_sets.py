"""Writes the made-up golden sets and their answer keys.

Every supplier, item, price, tax id, address and person here is invented for testing. Every text document says
SPECIMEN. The answer key is written from the events below (what was ordered, delivered, refused and billed, and
which mismatch each event creates, with its typed values worked out by hand in the event), not from the engine.

  python data/gen/make_sets.py            writes data/sets/{dev,heldout}/ and data/keys/{dev,heldout}.json
"""
import csv
import json
import os
from decimal import ROUND_HALF_UP, Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = Decimal
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
         "November", "December"]
BUYER = "Northfield Assembly Co."  # made-up buying company


def q2(x):
    return D(x).quantize(D("0.01"), rounding=ROUND_HALF_UP)


def us(x, sym="$"):
    return f"{sym}{q2(x):,.2f}"


def eu(x):
    s = f"{q2(x):,.2f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def eu_plain(x):
    return str(x).replace(".", ",")


def grp(x):
    """quantity with thousands separator, keeping its decimals"""
    x = D(x)
    if x == x.to_integral():
        return f"{int(x):,}"
    return f"{x:,}"


# ---------------------------------------------------------------- the two sets, as events

DEV = {
    "settings": {"tax_rates": {"STD": "0.0825", "EXEMPT": "0"}, "price_tolerance": "0.01", "line_tolerance": "0.01",
                 "csv_number_format": "1,234.56", "csv_date_format": "YYYY-MM-DD"},
    "suppliers": [
        ("S01", "Brightwater Lab Supply", "US-41-7730125", "USD"),
        ("S02", "Kestrel Fasteners", "US-36-2210948", "USD"),
        ("S03", "Marlow Medical Disposables", "US-27-5501836", "USD"),
        ("S04", "Ostrander Packaging Co.", "US-52-9084417", "USD"),
    ],
    # sku, supplier, supplier part, description, base unit, tax code, {unit: factor}
    "items": [
        ("LAB-0217", "S01", "BW-7731", "Nitrile exam gloves, medium", "EA", "STD", {"BX": 100, "CS": 1000}),
        ("LAB-0330", "S01", "BW-7810", "Pipette tips 200 uL, racked", "EA", "STD", {"BX": 96}),
        ("LAB-0412", "S01", "BW-8102", "Sodium chloride reagent grade", "KG", "STD", {}),
        ("LAB-0505", "S01", "BW-8340", "Distilled water 4 L", "EA", "EXEMPT", {"CS": 4}),
        ("KF-M6-20", "S02", "K-62000", "Hex bolt M6 x 20 zinc", "EA", "STD", {"BX": 200}),
        ("KF-W6", "S02", "K-60600", "Flat washer M6", "EA", "STD", {"BX": 500}),
        ("KF-N6", "S02", "K-60060", "Hex nut M6", "EA", "STD", {"BX": 500}),
        ("MMD-1101", "S03", "MC-11-50", "Surgical mask, ear loop, level 2, blue", "EA", "EXEMPT", {"BX": 50}),
        ("MMD-2203", "S03", "MG-22-03", "Isolation gown, universal", "EA", "STD", {}),
        ("MMD-3307", "S03", "MP-33-07", "Gauze pad 4x4, sterile", "EA", "EXEMPT", {"PK": 10}),
        ("OP-BX12", "S04", "OPC-1212", "Corrugated box 12x12x12", "EA", "STD", {"BD": 25}),
        ("OP-TAPE", "S04", "OPT-48", "Packing tape 48 mm clear", "EA", "STD", {"CS": 36}),
        ("OP-FILL", "S04", "OPF-K", "Void fill paper", "KG", "STD", {}),
    ],
    # po, supplier, date, [(sku, qty, unit, unit price)]
    "pos": [
        ("PO-4410", "S01", "2026-10-01", [("LAB-0217", "10", "BX", "8.40"), ("LAB-0330", "20", "BX", "11.52"),
                                          ("LAB-0412", "5", "KG", "14.80")]),
        ("PO-4411", "S01", "2026-10-03", [("LAB-0505", "6", "CS", "9.00"), ("LAB-0217", "4", "BX", "8.40")]),
        ("PO-4412", "S01", "2026-10-07", [("LAB-0330", "7", "BX", "11.50")]),
        ("PO-5120", "S02", "2026-10-02", [("KF-M6-20", "10", "BX", "18.00"), ("KF-W6", "4", "BX", "6.25"),
                                          ("KF-N6", "4", "BX", "7.50")]),
        ("PO-5121", "S02", "2026-10-08", [("KF-M6-20", "5", "BX", "18.00")]),
        ("PO-5122", "S02", "2026-10-12", [("KF-W6", "2", "BX", "6.25")]),
        ("PO-6031", "S03", "2026-10-05", [("MMD-1101", "100", "BX", "4.75"), ("MMD-2203", "200", "EA", "1.35"),
                                          ("MMD-3307", "50", "PK", "2.20")]),
        ("PO-6032", "S03", "2026-10-12", [("MMD-2203", "300", "EA", "1.35")]),
        ("PO-7002", "S04", "2026-10-06", [("OP-BX12", "40", "BD", "21.25"), ("OP-TAPE", "2", "CS", "54.00"),
                                          ("OP-FILL", "25", "KG", "3.10")]),
        ("PO-7003", "S04", "2026-10-13", [("OP-TAPE", "1", "CS", "54.00")]),
    ],
    # receipt number, date, po, [(po_line, qty, unit, rejected)], form ("csv" or a text layout)
    "receipts": [
        ("GRN-9001", "2026-10-08", "PO-4410", [(1, "10", "BX", "0"), (2, "20", "BX", "0"), (3, "5", "KG", "0")], "csv"),
        ("GRN-9002", "2026-10-10", "PO-4411", [(1, "6", "CS", "0")], "csv"),
        ("GRN-9003", "2026-10-09", "PO-5120", [(1, "6", "BX", "0"), (2, "4", "BX", "0"), (3, "4", "BX", "0")], "csv"),
        ("GRN-9004", "2026-10-16", "PO-5120", [(1, "4", "BX", "0")], "csv"),
        ("GRN-9005", "2026-10-15", "PO-5121", [(1, "4", "BX", "0")], "csv"),
        ("GRN-9008", "2026-10-14", "PO-4412", [(1, "7", "BX", "0")], "csv"),
        ("GRN-9009", "2026-10-19", "PO-5122", [(1, "2", "BX", "0")], "csv"),
        ("DN-6031", "2026-10-11", "PO-6031", [(1, "100", "BX", "0"), (2, "200", "EA", "20"), (3, "50", "PK", "0")],
         "marlow_dn"),
        ("GRN-9006", "2026-10-15", "PO-6032", [(1, "300", "EA", "0")], "csv"),
        ("GRN-9007", "2026-10-14", "PO-7002", [(1, "40", "BD", "0"), (2, "2", "CS", "0"), (3, "25", "KG", "0")], "csv"),
        ("GRN-9010", "2026-10-20", "PO-7003", [(1, "1", "CS", "0")], "csv"),
    ],
    # Each invoice: layout, number, date, po, lines [(po_line printed or None, sku, qty, unit, unit price,
    # printed amount or None)], tax rounding ("invoice" or "line"), tax rate override, total override,
    # supplier tax id override, currency override, and the mismatches its events create (worked out by hand).
    "invoices": [
        dict(id="A01", layout="brightwater", number="BWL-1043", date="2026-10-09", po="PO-4410", supplier="S01",
             lines=[(1, "LAB-0217", "1000", "EA", "0.0840"), (2, "LAB-0330", "20", "BX", "11.52"),
                    (3, "LAB-0412", "5000", "G", "0.0148")], tax="invoice",
             expect=[]),  # boxes billed as each, kilograms billed as grams; invoice rounding 32.04 (per line 32.05)
        dict(id="A02", layout="brightwater", number="BWL-1051", date="2026-10-11", po="PO-4411", supplier="S01",
             lines=[(1, "LAB-0505", "6", "CS", "9.00"), (2, "LAB-0217", "4", "BX", "8.40")], tax="invoice",
             expect=[("missing_receipt", 2, {"ordered": {"value": "400", "unit": "EA"}})]),
        dict(id="A03", layout="brightwater", number="BWL-1043", date="2026-10-20", po="PO-4410", supplier="S01",
             same_as="A01", expect=[("duplicate_invoice", 0, {"of": "invoices/A01.txt"})]),
        dict(id="E01", layout="edi", number="KF-88120", date="2026-10-10", po="PO-5120", supplier="S02",
             lines=[(1, "KF-M6-20", "6", "BX", "18.00"), (2, "KF-W6", "4", "BX", "6.25"), (3, "KF-N6", "4", "BX", "7.50")],
             tax="line", expect=[]),
        dict(id="E02", layout="edi", number="KF-88174", date="2026-10-17", po="PO-5120", supplier="S02",
             lines=[(1, "KF-M6-20", "4", "BX", "18.90")], tax="line",
             expect=[("price_mismatch", 1, {"difference": "3.60"})]),
        dict(id="E03", layout="edi", number="KF-88190", date="2026-10-20", po="PO-5121", supplier="S02",
             lines=[(1, "KF-M6-20", "5", "BX", "18.00")], tax="line",
             expect=[("quantity_over_received", 1, {"excess": {"value": "200", "unit": "EA"}})]),
        dict(id="A04", layout="marlow", number="MMD-50071", date="2026-10-13", po="PO-6031", supplier="S03",
             lines=[(None, "MMD-1101", "100", "BX", "4.75"), (None, "MMD-2203", "200", "EA", "1.35"),
                    (None, "MMD-3307", "50", "PK", "2.20")], tax="invoice",
             expect=[("quantity_over_received", 2, {"excess": {"value": "20", "unit": "EA"}})]),
        dict(id="A05", layout="marlow", number="MMD-50088", date="2026-10-16", po="PO-6032", supplier="S03",
             lines=[(None, "MMD-2203", "300", "EA", "1.35")], tax="invoice", tax_rate="0.0875",
             expect=[("tax_mismatch", 0, {"expected": "33.41", "printed": "35.44", "difference": "2.03"})]),
        dict(id="A06", layout="marlow", number="MMD50071", date="2026-10-22", po="PO-6031", supplier="S03",
             same_as="A04", expect=[("duplicate_invoice", 0, {"of": "invoices/A04.txt"})]),
        dict(id="A07", layout="ostrander", number="OP-22817", date="2026-10-15", po="PO-7002", supplier="S04",
             lines=[(None, "OP-BX12", "1000", "EA", "0.85"), (None, "OP-TAPE", "72", "EA", "1.50"),
                    (None, "OP-FILL", "25", "KG", "3.10")], tax="line", expect=[]),
        dict(id="A08", layout="ostrander", number="OP-22903", date="2026-10-21", po="PO-7002", supplier="S04",
             same_as="A07", expect=[("possible_duplicate", 0, {"of": "invoices/A07.txt"})]),
        dict(id="A09", layout="brightwater", number="BWL-1060", date="2026-10-18", po="PO-4412", supplier="S01",
             lines=[(1, "LAB-0330", "672", "EA", "0.1198")], tax="invoice",
             expect=[]),  # 672 x 0.1198 = 80.5056 -> 80.51 against 7 x 11.50 = 80.50: within the 0.01 tolerance
        dict(id="A10", layout="ostrander", number="OP-22950", date="2026-10-23", po="PO-9999", supplier="S04",
             lines=[(None, "OP-TAPE", "36", "EA", "1.50")], tax="line", expect=[("no_po", 0, {})]),
        dict(id="E04", layout="edi", number="KF-88201", date="2026-10-24", po="PO-5122", supplier="S02",
             lines=[(1, "KF-W6", "2", "BX", "6.25", "13.50"), (None, "KF-N6", "1", "BX", "7.50")], tax="line",
             expect=[("line_arithmetic", 1, {"difference": "1.00"}), ("unmatched_line", 2, {})]),
        dict(id="A11", layout="ostrander", number="OP-22961", date="2026-10-24", po="PO-7003", supplier="S04",
             lines=[(None, "OP-TAPE", "36", "EA", "1.50")], tax="line", tax_id="US-52-9084471", total="58.64",
             expect=[("supplier_mismatch", 0, {"printed": "US529084471", "on_file": "US529084417"}),
                     ("total_arithmetic", 0, {"which": "total", "difference": "0.18"})]),
    ],
}

HELDOUT = {
    "settings": {"tax_rates": {"STD": "0.0725", "RED": "0.03", "EXEMPT": "0"}, "price_tolerance": "0.01",
                 "line_tolerance": "0.01", "csv_number_format": "1,234.56", "csv_date_format": "YYYY-MM-DD"},
    "suppliers": [
        ("H1", "Calder Valley Instruments, Inc.", "US-63-4418207", "USD"),
        ("H2", "Vossberg Antriebstechnik GmbH", "DE-284711936", "EUR"),
        ("H3", "Pinecrest Hospital Supply", "US-81-3302957", "USD"),
        ("H4", "Harbor Point Electrical", "US-19-6640385", "USD"),
        ("H5", "Tamsin Foods Ingredients", "US-45-1180734", "USD"),
    ],
    "items": [
        ("CVI-PG-100", "H1", "PG100-25G", "Pressure gauge, 0-100 psi, 2.5in dial, glycerin filled", "EA", "STD", {}),
        ("CVI-TC-K", "H1", "TCK-6-SS", "Thermocouple type K, 6in stainless probe", "EA", "STD", {"PK": 5}),
        ("CVI-CAL", "H1", "SVC-CAL1", "On-site calibration, per visit", "EA", "STD", {}),
        ("VB-GM-40", "H2", "4711-040", "Getriebemotor 40 W", "EA", "STD", {}),
        ("VB-BR-6204", "H2", "6204-2RS", "Rillenkugellager 6204 2RS", "EA", "STD", {"BX": 10}),
        ("VB-CPL-12", "H2", "K12-ALU", "Kupplung 12 mm Alu", "EA", "STD", {}),
        ("PHS-SYR-10", "H3", "SY10LL", "Syringe 10 mL luer lock", "EA", "EXEMPT", {"BX": 100, "CS": 1000}),
        ("PHS-GLV-M", "H3", "GLN-M", "Exam glove nitrile, medium", "EA", "EXEMPT", {"BX": 100}),
        ("PHS-WIPE", "H3", "DW-160", "Disinfectant wipes, 160 count canister", "EA", "STD", {"CS": 12}),
        ("HPE-CB-12", "H4", "THHN12-BK", "Copper building wire 12 AWG THHN", "M", "STD", {"RL": 100}),
        ("HPE-BRK-20", "H4", "QO120", "Circuit breaker 1 pole 20 A", "EA", "STD", {"BX": 6}),
        ("HPE-CN-WN", "H4", "WN-YEL", "Twist-on wire nut, yellow", "EA", "STD", {"BX": 100}),
        ("TFI-FLR", "H5", "TF-220", "Bakers flour, 50 lb sacks", "KG", "RED", {}),
        ("TFI-SUG", "H5", "TF-310", "Granulated sugar", "KG", "RED", {}),
        ("TFI-VAN", "H5", "TF-905", "Pure vanilla extract 1 L", "EA", "STD", {"CS": 12}),
    ],
    "pos": [
        ("PO-31001", "H1", "2026-11-02", [("CVI-PG-100", "12", "EA", "86.50"), ("CVI-TC-K", "6", "PK", "42.75"),
                                           ("CVI-CAL", "1", "EA", "350.00")]),
        ("PO-31002", "H1", "2026-11-09", [("CVI-PG-100", "4", "EA", "86.50"), ("CVI-TC-K", "2", "PK", "42.75")]),
        ("PO-32010", "H2", "2026-11-03", [("VB-GM-40", "8", "EA", "212.40"), ("VB-BR-6204", "5", "BX", "38.90"),
                                           ("VB-CPL-12", "16", "EA", "9.85")]),
        ("PO-32011", "H2", "2026-11-10", [("VB-CPL-12", "10", "EA", "9.85")]),
        ("PO-33100", "H3", "2026-11-04", [("PHS-SYR-10", "10", "CS", "96.00"), ("PHS-GLV-M", "40", "BX", "7.15"),
                                           ("PHS-WIPE", "4", "CS", "63.00")]),
        ("PO-33101", "H3", "2026-11-12", [("PHS-GLV-M", "20", "BX", "7.15")]),
        ("PO-34050", "H4", "2026-11-05", [("HPE-CB-12", "5", "RL", "61.00"), ("HPE-BRK-20", "3", "BX", "47.40"),
                                           ("HPE-CN-WN", "2", "BX", "9.60")]),
        ("PO-34051", "H4", "2026-11-10", [("HPE-BRK-20", "2", "BX", "47.40")]),
        ("PO-34052", "H4", "2026-11-14", [("HPE-CN-WN", "1", "BX", "9.60")]),
        ("PO-35200", "H5", "2026-11-06", [("TFI-FLR", "500", "KG", "0.92"), ("TFI-SUG", "200", "KG", "1.18"),
                                           ("TFI-VAN", "2", "CS", "88.80")]),
        ("PO-35201", "H5", "2026-11-13", [("TFI-SUG", "100", "KG", "1.18")]),
        ("PO-35202", "H5", "2026-11-17", [("TFI-VAN", "1", "CS", "88.80")]),
    ],
    "receipts": [
        ("GRN-7101", "2026-11-06", "PO-31001", [(1, "12", "EA", "0"), (2, "6", "PK", "0"), (3, "1", "EA", "0")], "csv"),
        ("RR-31002-A", "2026-11-13", "PO-31002", [(1, "4", "EA", "0"), (2, "2", "PK", "1")], "northfield_rr"),
        ("GRN-7102", "2026-11-07", "PO-32010", [(1, "8", "EA", "0"), (2, "3", "BX", "0"), (3, "16", "EA", "0")], "csv"),
        ("GRN-7103", "2026-11-14", "PO-32010", [(2, "2", "BX", "0")], "csv"),
        ("GRN-7109", "2026-11-19", "PO-32011", [(1, "10", "EA", "0")], "csv"),
        ("PS-33100-1", "2026-11-08", "PO-33100", [(1, "6", "CS", "0"), (2, "40", "BX", "0"), (3, "4", "CS", "0")],
         "pinecrest_ps"),
        ("GRN-7104", "2026-11-15", "PO-33100", [(1, "4", "CS", "0")], "csv"),
        ("GRN-7105", "2026-11-17", "PO-33101", [(1, "20", "BX", "0")], "csv"),
        ("GRN-7106", "2026-11-08", "PO-34050", [(1, "5", "RL", "0"), (2, "3", "BX", "0"), (3, "2", "BX", "0")], "csv"),
        ("GRN-7110", "2026-11-18", "PO-34052", [(1, "1", "BX", "0")], "csv"),
        ("GRN-7107", "2026-11-09", "PO-35200", [(1, "500", "KG", "0"), (2, "200", "KG", "0"), (3, "2", "CS", "0")], "csv"),
        ("GRN-7108", "2026-11-16", "PO-35201", [(1, "100", "KG", "0")], "csv"),
        ("GRN-7111", "2026-11-20", "PO-35202", [(1, "1", "CS", "0")], "csv"),
    ],
    "invoices": [
        dict(id="B01", layout="calder", number="CVI-20931", date="2026-11-07", po="PO-31001", supplier="H1",
             lines=[(1, "CVI-PG-100", "12", "EA", "86.50"), (2, "CVI-TC-K", "30", "EA", "8.55"),
                    (3, "CVI-CAL", "1", "EA", "350.00")], tax="invoice", expect=[]),
        dict(id="B02", layout="calder", number="CVI-20958", date="2026-11-14", po="PO-31002", supplier="H1",
             lines=[(1, "CVI-PG-100", "4", "EA", "86.50"), (2, "CVI-TC-K", "2", "PK", "42.75")], tax="invoice",
             expect=[("quantity_over_received", 2, {"excess": {"value": "5", "unit": "EA"}})]),
        dict(id="B03", layout="calder", number="CVI 20931", date="2026-11-21", po="PO-31001", supplier="H1",
             same_as="B01", expect=[("duplicate_invoice", 0, {"of": "invoices/B01.txt"})]),
        dict(id="B04", layout="vossberg", number="VB-2026-0418", date="2026-11-08", po="PO-32010", supplier="H2",
             lines=[(None, "VB-GM-40", "8", "EA", "212.40"), (None, "VB-BR-6204", "3", "BX", "38.90"),
                    (None, "VB-CPL-12", "16", "EA", "9.85")], tax="invoice", expect=[]),
        dict(id="B05", layout="vossberg", number="VB-2026-0457", date="2026-11-15", po="PO-32010", supplier="H2",
             lines=[(None, "VB-BR-6204", "20", "EA", "3.95")], tax="invoice",
             expect=[("price_mismatch", 1, {"difference": "1.20"})]),
        dict(id="B06", layout="vossberg", number="VB-2026-0466", date="2026-11-20", po="PO-32010", supplier="H2",
             lines=[(None, "VB-CPL-12", "4", "EA", "9.85")], tax="invoice",
             expect=[("quantity_over_received", 1, {"excess": {"value": "4", "unit": "EA"}}),
                     ("quantity_over_ordered", 1, {"excess": {"value": "4", "unit": "EA"}})]),
        dict(id="B07", layout="pinecrest", number="PHS-INV-778104", date="2026-11-09", po="PO-33100", supplier="H3",
             lines=[(1, "PHS-SYR-10", "6000", "EA", "0.0960"), (2, "PHS-GLV-M", "4000", "EA", "0.0715"),
                    (3, "PHS-WIPE", "48", "EA", "5.2500")], tax="line", expect=[]),
        dict(id="B08", layout="pinecrest", number="PHS-INV-778190", date="2026-11-16", po="PO-33100", supplier="H3",
             lines=[(1, "PHS-SYR-10", "4000", "EA", "0.0960")], tax="line", tax_rate="0.0725",
             expect=[("tax_mismatch", 0, {"expected": "0.00", "printed": "27.84", "difference": "27.84"})]),
        dict(id="B09", layout="pinecrest", number="PHS-INV-778215", date="2026-11-18", po="PO-33101", supplier="H3",
             lines=[(1, "PHS-GLV-M", "2000", "EA", "0.0715")], tax="line", expect=[]),
        dict(id="B10", layout="pinecrest", number="PHS-INV-778233", date="2026-11-23", po="PO-33101", supplier="H3",
             same_as="B09", expect=[("possible_duplicate", 0, {"of": "invoices/B09.txt"})]),
        dict(id="E01", layout="edi", number="HPE-55120", date="2026-11-09", po="PO-34050", supplier="H4",
             lines=[(1, "HPE-CB-12", "500", "M", "0.61"), (2, "HPE-BRK-20", "3", "BX", "47.40"),
                    (3, "HPE-CN-WN", "2", "BX", "9.60")], tax="line", expect=[]),
        dict(id="E02", layout="edi", number="HPE-55187", date="2026-11-12", po="PO-34051", supplier="H4",
             lines=[(1, "HPE-BRK-20", "2", "BX", "47.40")], tax="line",
             expect=[("missing_receipt", 1, {"ordered": {"value": "12", "unit": "EA"}})]),
        dict(id="E03", layout="edi", number="HPE-55190", date="2026-11-13", po="PO-34050", supplier="H4",
             lines=[(1, "HPE-CB-12", "1", "SP", "61.00")], tax="line", expect=[("unit_unknown", 1, {})]),
        dict(id="B11", layout="tamsin", number="TFI-3391", date="2026-11-10", po="PO-35200", supplier="H5",
             lines=[(None, "TFI-FLR", "1102.31", "LB", "0.4173"), (None, "TFI-SUG", "200", "KG", "1.18"),
                    (None, "TFI-VAN", "24", "EA", "7.40")], tax="line", expect=[]),
        dict(id="B12", layout="tamsin", number="TFI-3412", date="2026-11-17", po="PO-35201", supplier="H5",
             lines=[(None, "TFI-SUG", "100", "KG", "1.18")], tax="line", tax_rate="0.0725",
             expect=[("tax_mismatch", 0, {"expected": "3.54", "printed": "8.56", "difference": "5.02"})]),
        dict(id="B13", layout="vossberg", number="VB-2026-0471", date="2026-11-22", po="PO-32011", supplier="H2",
             lines=[(None, "VB-CPL-12", "10", "EA", "10.70")], tax="invoice", currency="USD",
             expect=[("currency_mismatch", 0, {"invoice": "USD", "po": "EUR"})]),
        dict(id="E04", layout="edi", number="HPE-55201", date="2026-11-20", po="PO-34052", supplier="H4",
             lines=[(1, "HPE-CN-WN", "1", "BX", "9.60")], tax="line", tax_id="US-19-6640358", total="10.03",
             expect=[("supplier_mismatch", 0, {"printed": "US196640358", "on_file": "US196640385"}),
                     ("total_arithmetic", 0, {"which": "total", "difference": "-0.27"})]),
        dict(id="B14", layout="tamsin", number="TFI-3420", date="2026-11-24", po="PO-35202", supplier="H5",
             lines=[(None, "TFI-VAN", "12", "EA", "7.40", "88.08"), (None, "TFI-FLR", "25", "KG", "0.92")],
             tax="line", expect=[("line_arithmetic", 1, {"difference": "-0.72"}), ("unmatched_line", 2, {})]),
        dict(id="B15", layout="pinecrest", number="PHS-INV-778240", date="2026-11-25", po="PO-33199", supplier="H3",
             lines=[(1, "PHS-GLV-M", "10", "BX", "7.15")], tax="line", expect=[("no_po", 0, {})]),
    ],
}


# ---------------------------------------------------------------- figures for one invoice

def figures(inv, s):
    items = {i[0]: i for i in s["items"]}
    rates = s["settings"]["tax_rates"]
    lines = []
    for n, ln in enumerate(inv["lines"], 1):
        po_line, sku, qty, unit, price = ln[:5]
        computed = q2(D(qty) * D(price))
        printed = q2(ln[5]) if len(ln) > 5 else computed
        rate = D(inv["tax_rate"]) if inv.get("tax_rate") else D(rates[items[sku][5]])
        lines.append(dict(no=n, po_line=po_line, sku=sku, item=items[sku], qty=D(qty), unit=unit, price=D(price),
                          amount=printed, rate=rate))
    sub = sum((l["amount"] for l in lines), D(0))
    if inv["tax"] == "line":
        tax = sum((q2(l["amount"] * l["rate"]) for l in lines), D(0))
    else:
        tax = q2(sum((l["amount"] * l["rate"] for l in lines), D(0)))
    total = q2(inv["total"]) if inv.get("total") else sub + tax
    return lines, q2(sub), q2(tax), total


def fdate_long(iso):
    y, m, d = iso.split("-")
    return f"{MONTH[int(m) - 1]} {int(d)}, {y}"


def fdate_dmy(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MON[int(m) - 1]} {y}"


# ---------------------------------------------------------------- layouts
# Each returns (text, reading) where reading holds the typed values printed and the exact printed line of each.

def _unit_words(unit, item):
    return unit


def lay_brightwater(inv, sup, lines, sub, tax, total, rate_label):
    out = [f"BRIGHTWATER LAB SUPPLY{'':<26}SPECIMEN - made-up test document",
           "1180 Harlan Way, Suite 4, Rivermont, OH 43990",
           f"Tax ID: {sup['tax_id']}", "", "INVOICE",
           f"Invoice No: {inv['number']:<14}Invoice Date: {MON[int(inv['date'][5:7]) - 1]} {int(inv['date'][8:])}, {inv['date'][:4]}",
           f"Customer PO: {inv['po']:<13}Terms: Net 30",
           f"Bill To: {BUYER}, Receiving Dock 2", "",
           f"{'Ln':<4}{'Item':<11}{'Description':<34}{'Qty':>7}  {'UOM':<5}{'Unit Price':>11}{'Amount':>11}"]
    rows = []
    for l in lines:
        r = (f"{l['no']:<4}{l['sku']:<11}{l['item'][3][:33]:<34}{grp(l['qty']):>7}  {l['unit']:<5}"
             f"{'$' + str(l['price']):>11}{us(l['amount']):>11}")
        out.append(r)
        rows.append(dict(quote=r.strip(), po_line=str(l["po_line"]) if l["po_line"] else "", sku=l["sku"],
                         supplier_part="", pack_size=""))
    st = f"{'':<46}Subtotal:{us(sub):>14}"
    tx = f"{'':<46}Sales tax {rate_label}:{us(tax):>9}"
    tt = f"{'':<46}Total due:{us(total):>13}"
    out += ["", st, tx, tt, "", "Remit to: Brightwater Lab Supply, PO Box 22, Rivermont OH. Questions: ar@brightwater.example"]
    hq = {"document_number": out[5].split("Invoice Date")[0].strip(), "document_date": "Invoice Date: " + out[5].split("Invoice Date: ")[1],
          "po_number": out[6].split("Terms")[0].strip(), "supplier_tax_id": out[2], "subtotal": st.strip(),
          "tax_total": tx.strip(), "total": tt.strip()}
    return out, rows, hq


def lay_marlow(inv, sup, lines, sub, tax, total, rate_label):
    m, d, y = inv["date"][5:7], inv["date"][8:], inv["date"][:4]
    out = ["Marlow Medical Disposables  |  SPECIMEN, made-up test document",
           "77 Tidewater Ave, Port Selkirk, NC 27999",
           f"Federal tax id {sup['tax_id']}",
           f"INVOICE #{inv['number']}      Date {m}/{d}/{y}",
           f"Ship to: {BUYER}     Your order: {inv['po']}",
           "-" * 78,
           f"{'#':<3}{'Cat. No.':<11}{'Description':<27}{'Qty':>5}  {'Unit':<8}{'Price':>8}{'Ext.':>12}"]
    rows = []
    for l in lines:
        part = l["item"][2]
        desc = l["item"][3]
        first, rest = (desc[:26], desc[26:].strip()) if len(desc) > 26 else (desc, "")
        cut = first.rfind(" ") if rest else -1
        if rest and cut > 0:
            first, rest = desc[:cut], desc[cut:].strip()
        factor = l["item"][6].get(l["unit"])
        ucell = f"{l['unit']}/{factor}" if factor else l["unit"]
        r = f"{l['no']:<3}{part:<11}{first:<27}{grp(l['qty']):>5}  {ucell:<8}{str(l['price']):>8}{q2(l['amount']):>12,.2f}"
        out.append(r)
        if rest:
            out.append(f"{'':<14}{rest}")
        rows.append(dict(quote=r.strip(), po_line="", sku="", supplier_part=part, pack_size=str(factor) if factor else ""))
    out += ["-" * 78,
            f"{'':<44}Merchandise{q2(sub):>15,.2f}",
            f"{'':<44}Sales tax {rate_label}{q2(tax):>11,.2f}",
            f"{'':<44}AMOUNT DUE USD{q2(total):>12,.2f}",
            "Please reference the invoice number with payment. Thank you for your business."]
    n = len(out)
    hq = {"document_number": f"INVOICE #{inv['number']}", "document_date": f"Date {m}/{d}/{y}",
          "po_number": f"Your order: {inv['po']}", "supplier_tax_id": out[2], "subtotal": out[n - 4].strip(),
          "tax_total": out[n - 3].strip(), "total": out[n - 2].strip()}
    return out, rows, hq


def lay_ostrander(inv, sup, lines, sub, tax, total, rate_label):
    out = ["OSTRANDER PACKAGING CO. - invoice (SPECIMEN, made-up test document)",
           f"VAT/Tax reg: {sup['tax_id']}",
           f"Document: {inv['number']}",
           f"Issued: {inv['date']}",
           f"Purchase order ref.: {inv['po']}",
           "Currency: USD",
           f"Customer: {BUYER}", ""]
    rows = []
    for l in lines:
        r = f"Item {l['sku']} | {l['item'][3]} | qty {grp(l['qty'])} {l['unit']} | @ {l['price']} | {q2(l['amount']):,.2f}"
        out.append(r)
        rows.append(dict(quote=r, po_line="", sku=l["sku"], supplier_part="", pack_size=""))
    out += ["", f"Net amount {q2(sub):,.2f}", f"Tax {q2(tax):,.2f}", f"Amount payable USD {q2(total):,.2f}",
            "Goods remain our property until paid in full."]
    n = len(out)
    hq = {"document_number": out[2], "document_date": out[3], "po_number": out[4], "supplier_tax_id": out[1],
          "subtotal": out[n - 4], "tax_total": out[n - 3], "total": out[n - 2]}
    return out, rows, hq


def lay_calder(inv, sup, lines, sub, tax, total, rate_label):
    left = ["CALDER VALLEY INSTRUMENTS, INC.", "44 Quarry Road, Bldg C", "Ashby Falls, VT 05099",
            f"EIN {sup['tax_id']}", "SPECIMEN, made-up test document"]
    right = ["INVOICE", f"Number:  {inv['number']}", f"Date:    {fdate_long(inv['date'])}", f"Your PO: {inv['po']}",
             "Page 1 of 1"]
    out = [f"{a:<51}{b}" for a, b in zip(left, right)]
    out += [f"Sold to: {BUYER}   Ship via: Ground   Terms: 2% 10 Net 30", "-" * 92,
            f"{'Pos':<4}{'PO Ln':<7}{'Part No.':<13}{'Qty':>4}  {'U/M':<5}{'Unit Price':>10}{'Extended':>11}   Description"]
    rows = []
    for l in lines:
        desc = l["item"][3]
        cut = desc.find(",", 20)
        first, rest = (desc[:cut + 1], desc[cut + 1:].strip()) if cut > 0 else (desc, "")
        r = (f"{l['no']:<4}{str(l['po_line']):<7}{l['sku']:<13}{grp(l['qty']):>4}  {l['unit']:<5}"
             f"{q2(l['price']):>10,.2f}{q2(l['amount']):>11,.2f}   {first}")
        out.append(r)
        if rest:
            out.append(f"{'':<46}{rest}")
        rows.append(dict(quote=r.strip(), po_line=str(l["po_line"]), sku=l["sku"], supplier_part="", pack_size=""))
    out += ["-" * 92,
            f"{'':<48}Merchandise   {q2(sub):>10,.2f}",
            f"{'':<48}Sales tax     {q2(tax):>10,.2f}",
            f"{'':<48}Invoice total {q2(total):>10,.2f}  USD",
            "Late payments accrue 1.5% per month. Wire details on request."]
    n = len(out)
    hq = {"document_number": right[1], "document_date": right[2], "po_number": right[3],
          "supplier_tax_id": left[3], "subtotal": out[n - 4].strip(), "tax_total": out[n - 3].strip(),
          "total": out[n - 2].strip()}
    return out, rows, hq


def lay_vossberg(inv, sup, lines, sub, tax, total, rate_label):
    cur = inv.get("currency") or "EUR"
    y, m, d = inv["date"].split("-")
    out = ["Vossberg Antriebstechnik GmbH - Industriestr. 12 - 70565 Stuttgart - SPECIMEN, made-up test document",
           f"USt-IdNr./VAT No.: {sup['tax_id']}",
           f"RECHNUNG / INVOICE  Nr. {inv['number']}",
           f"Datum / Date: {d}.{m}.{y} (TT.MM.JJJJ)",
           f"Ihre Bestellung / Your order: {inv['po']}",
           f"Kunde / Customer: {BUYER}", "",
           f"Pos. | {'Art.-Nr.':<12} | {'Bezeichnung / Description':<28} | Menge | ME     | Preis/ME | Betrag {cur}"]
    rows = []
    unit_word = {"EA": "ST", "BX": "KT"}
    for l in lines:
        factor = l["item"][6].get(l["unit"])
        ucell = unit_word[l["unit"]] + (f"/{factor}" if factor else "")
        r = (f"{l['no']:<4} | {l['sku']:<12} | {l['item'][3][:28]:<28} | {eu_plain(l['qty']):<5} | {ucell:<6} | "
             f"{eu(l['price']):>8} | {eu(l['amount'])}")
        out.append(r)
        rows.append(dict(quote=r, po_line="", sku=l["sku"], supplier_part="", pack_size=str(factor) if factor else ""))
    out += ["", f"Nettobetrag / Net: {eu(sub)}", f"MwSt / VAT {eu_plain(rate_label.rstrip('%'))} %: {eu(tax)}",
            f"Gesamtbetrag / Total {cur}: {eu(total)}", "ST = Stueck / each, KT = Karton / carton.",
            "Zahlbar innerhalb 30 Tagen ohne Abzug."]
    n = len(out)
    hq = {"document_number": out[2], "document_date": out[3], "po_number": out[4], "supplier_tax_id": out[1],
          "subtotal": out[n - 5], "tax_total": out[n - 4], "total": out[n - 3]}
    return out, rows, hq


def lay_pinecrest(inv, sup, lines, sub, tax, total, rate_label, po_qty=None):
    head = lambda p: [f"PINECREST HOSPITAL SUPPLY{'':<16}SPECIMEN, made-up test document",
                      f"Invoice {inv['number']}{'':<10}Page {p} of 2",
                      f"Invoice date {fdate_dmy(inv['date'])}   Customer PO {inv['po']}   Tax reg {sup['tax_id']}",
                      f"Bill to: {BUYER}, Accounts Payable", ""]
    cols = f"{'Line':<5}{'Item #':<12}{'Description':<30}{'Ordered':>8}{'Shipped':>9}  {'UOM':<4}{'Price':>9}{'Amount':>11}"
    out = head(1) + [cols]
    rows = []
    for i, l in enumerate(lines):
        if i == 2:
            out += ["", "continued on page 2", "\f"] + head(2) + [cols]
        ordered = po_qty.get(l["po_line"], l["qty"]) if po_qty else l["qty"]
        r = (f"{l['no']:<5}{l['sku']:<12}{l['item'][3][:29]:<30}{grp(ordered):>8}{grp(l['qty']):>9}  {l['unit']:<4}"
             f"{l['price']:>9}{q2(l['amount']):>11,.2f}")
        out.append(r)
        rows.append(dict(quote=r.strip(), po_line=str(l["po_line"]), sku=l["sku"], supplier_part="", pack_size=""))
    if len(lines) <= 2:
        out += ["", "continued on page 2", "\f"] + head(2)
    out += ["", f"Subtotal {q2(sub):,.2f}", f"Tax (exempt items 0%, others {rate_label}) {q2(tax):,.2f}",
            f"Balance due USD {q2(total):,.2f}", "Ordered = quantity on your PO in each. Shipped = quantity billed."]
    n = len(out)
    hq = {"document_number": out[1].split("Page")[0].strip(), "document_date": out[2].split("Customer PO")[0].strip(),
          "po_number": f"Customer PO {inv['po']}", "supplier_tax_id": f"Tax reg {sup['tax_id']}",
          "subtotal": out[n - 4], "tax_total": out[n - 3], "total": out[n - 2]}
    return out, rows, hq


def lay_tamsin(inv, sup, lines, sub, tax, total, rate_label):
    out = ["Tamsin Foods Ingredients  * SPECIMEN, made-up test document *",
           f"tax reg {sup['tax_id']}",
           f"Bill  {inv['number']}   dated {fdate_dmy(inv['date'])}   against {inv['po']}",
           f"to {BUYER}", ""]
    rows = []
    for l in lines:
        out.append(f" {l['no']}. {l['item'][3]} (cat {l['item'][2]})")
        r = f"      {l['qty']} {l['unit']} x ${l['price']}/{l['unit']} {'.' * 12} {us(l['amount'])}"
        out.append(r)
        rows.append(dict(quote=r.strip(), po_line="", sku="", supplier_part=l["item"][2], pack_size=""))
    tl = f" Goods {us(sub)}   Tax {us(tax)}   Pay {us(total)}"
    out += ["", tl, " Thank you! Bank details printed on the statement."]
    hq = {"document_number": f"Bill  {inv['number']}", "document_date": f"dated {fdate_dmy(inv['date'])}",
          "po_number": f"against {inv['po']}", "supplier_tax_id": out[1], "subtotal": tl.strip(), "tax_total": tl.strip(),
          "total": tl.strip()}
    return out, rows, hq


LAYOUTS = {"brightwater": lay_brightwater, "marlow": lay_marlow, "ostrander": lay_ostrander, "calder": lay_calder,
           "vossberg": lay_vossberg, "pinecrest": lay_pinecrest, "tamsin": lay_tamsin}


# ---------------------------------------------------------------- receipts as text

def rcv_marlow_dn(r, s, pos):
    po = pos[r[2]]
    items = {i[0]: i for i in s["items"]}
    out = [f"MARLOW MEDICAL DISPOSABLES - DELIVERY NOTE {r[0]}      SPECIMEN, made-up test document",
           f"Delivered: {fdate_dmy(r[1])}     Order: {r[2]}     Consignee: {BUYER}",
           f"{'Line':<6}{'Cat. No.':<11}{'Description':<24}{'Shipped':>8}  {'Unit':<7}{'Received':>9}{'Refused':>9}  Note"]
    rows = []
    for (pl, qty, unit, rej) in r[3]:
        sku = po[3][pl - 1][0]
        it = items[sku]
        f = it[6].get(unit)
        uc = f"{unit}/{f}" if f else unit
        note = "torn packs" if rej != "0" else ""
        row = f"{pl:<6}{it[2]:<11}{it[3][:23]:<24}{qty:>8}  {uc:<7}{qty:>9}{rej:>9}  {note}".rstrip()
        out.append(row)
        rows.append(dict(line_no=pl, quote=row, po_line="", sku="", supplier_part=it[2], quantity=qty, unit_code=unit,
                         pack_size=str(f) if f else "", quantity_rejected=rej))
    out += ["Received by: dock 2, initials R.T."]
    hq = {"document_number": f"DELIVERY NOTE {r[0]}", "document_date": f"Delivered: {fdate_dmy(r[1])}",
          "po_number": f"Order: {r[2]}"}
    return out, rows, hq


def rcv_northfield_rr(r, s, pos):
    po = pos[r[2]]
    items = {i[0]: i for i in s["items"]}
    names = {"CVI-PG-100": "pressure gauges 0-100psi", "CVI-TC-K": "thermocouple type K"}
    out = [f"{BUYER.upper()} - RECEIVING REPORT  (SPECIMEN, made-up test document)",
           f"Report no: {r[0]}     Date received: {fdate_dmy(r[1])}",
           f"Vendor: Calder Valley Instruments    PO: {r[2]}"]
    rows = []
    for (pl, qty, unit, rej) in r[3]:
        sku = po[3][pl - 1][0]
        note = "all OK" if rej == "0" else f"{rej} {unit.lower()} REJECTED (wrong probe length), returned"
        row = f"PO line {pl}  {names[sku]:<26}qty {qty} {unit.lower():<5} {note}"
        out.append(row)
        rows.append(dict(line_no=pl, quote=row, po_line=str(pl), sku="", supplier_part="", quantity=qty, unit_code=unit,
                         pack_size="", quantity_rejected=rej))
    out += ["Checked by: M. Osei"]
    hq = {"document_number": f"Report no: {r[0]}", "document_date": f"Date received: {fdate_dmy(r[1])}",
          "po_number": f"PO: {r[2]}"}
    return out, rows, hq


def rcv_pinecrest_ps(r, s, pos):
    po = pos[r[2]]
    items = {i[0]: i for i in s["items"]}
    ship = {"2026-11-08": "07 Nov 2026"}[r[1]]
    out = [f"PINECREST HOSPITAL SUPPLY  PACKING SLIP {r[0]}   SPECIMEN, made-up test document",
           f"Ship date {ship}   Delivered {fdate_dmy(r[1])}   Customer PO {r[2]}",
           f"{'Item #':<12}{'Description':<28}{'Ordered':>8}{'This shipment':>15}{'Backorder':>11}  UOM"]
    rows = []
    for n, (pl, qty, unit, rej) in enumerate(r[3], 1):
        sku, oq, ou, _ = po[3][pl - 1]
        row = f"{sku:<12}{items[sku][3][:27]:<28}{oq:>8}{qty:>15}{int(oq) - int(qty):>11}  {unit}"
        out.append(row)
        rows.append(dict(line_no=n, quote=row, po_line="", sku=sku, supplier_part="", quantity=qty, unit_code=unit,
                         pack_size="", quantity_rejected="0"))
    out += ["Received in full except backorder. Signed: J. Albright"]
    hq = {"document_number": f"PACKING SLIP {r[0]}", "document_date": f"Delivered {fdate_dmy(r[1])}",
          "po_number": f"Customer PO {r[2]}"}
    return out, rows, hq


RECEIPT_LAYOUTS = {"marlow_dn": rcv_marlow_dn, "northfield_rr": rcv_northfield_rr, "pinecrest_ps": rcv_pinecrest_ps}


# ---------------------------------------------------------------- writer

def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def make(name, s):
    base = os.path.join(ROOT, "data", "sets", name)
    for sub in ("invoices", "receipts"):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    sups = {x[0]: {"id": x[0], "name": x[1], "tax_id": x[2], "currency": x[3]} for x in s["suppliers"]}
    pos = {p[0]: p for p in s["pos"]}
    json.dump(s["settings"], open(os.path.join(base, "settings.json"), "w"), indent=2)
    write_csv(os.path.join(base, "suppliers.csv"), ["supplier_id", "name", "tax_id", "currency"], s["suppliers"])
    write_csv(os.path.join(base, "items.csv"), ["sku", "supplier_id", "supplier_part", "description", "base_unit", "tax_code"],
              [i[:6] for i in s["items"]])
    write_csv(os.path.join(base, "item_units.csv"), ["sku", "unit", "factor_to_base"],
              [(i[0], u, f) for i in s["items"] for u, f in i[6].items()])
    write_csv(os.path.join(base, "pos.csv"),
              ["po_number", "po_date", "supplier_id", "currency", "po_line", "sku", "quantity", "unit", "unit_price"],
              [(p[0], p[2], p[1], sups[p[1]]["currency"], n, *ln) for p in s["pos"] for n, ln in enumerate(p[3], 1)])
    key = {"set": name, "readings": {}, "exceptions": [], "clear": [], "invoices": [], "receipts": []}

    grn_rows = []
    for r in s["receipts"]:
        if r[4] == "csv":
            start = len(grn_rows) + 2
            for (pl, qty, unit, rej) in r[3]:
                grn_rows.append((r[0], r[1], r[2], pl, pos[r[2]][3][pl - 1][0], qty, rej, unit))
            key["receipts"].append(f"receipts.csv@L{start}")
        else:
            text, rows, hq = RECEIPT_LAYOUTS[r[4]](r, s, pos)
            doc = f"receipts/{r[0]}.txt"
            open(os.path.join(ROOT, "data", "sets", name, doc), "w").write("\n".join(text) + "\n")
            key["receipts"].append(doc)
            key["readings"][doc] = {
                "document_type": "receipt", "document_number": r[0], "document_date": r[1], "po_number": r[2],
                "supplier_tax_id": "", "currency": "", "subtotal": "", "tax_total": "", "total": "",
                "header_quotes": hq,
                "lines": [dict(line_no=x["line_no"], po_line=x["po_line"], sku=x["sku"], supplier_part=x["supplier_part"],
                               quantity=x["quantity"], unit_code=x["unit_code"], pack_size=x["pack_size"], unit_price="",
                               line_amount="", quantity_rejected=x["quantity_rejected"], quote=x["quote"]) for x in rows]}
    write_csv(os.path.join(base, "receipts.csv"),
              ["receipt_number", "receipt_date", "po_number", "po_line", "sku", "quantity_received", "quantity_rejected",
               "unit"], grn_rows)

    by_id = {i["id"]: i for i in s["invoices"]}
    edi_rows = []
    for inv in s["invoices"]:
        src = by_id[inv["same_as"]] if inv.get("same_as") else inv
        full = {**src, **{k: inv[k] for k in ("id", "number", "date", "expect")}}
        sup = sups[full["supplier"]]
        sup_print = {**sup, "tax_id": full.get("tax_id") or sup["tax_id"]}
        lines, sub, tax, total = figures(full, s)
        rate_pct = D(full.get("tax_rate") or s["settings"]["tax_rates"]["STD"]) * 100
        rate_label = f"{rate_pct.normalize()}%"
        if full["layout"] == "edi":
            start = len(edi_rows) + 2
            doc = f"invoices_edi.csv@L{start}"
            for l in lines:
                edi_rows.append((full["number"], full["date"], sup_print["tax_id"], full["po"],
                                 full.get("currency") or sup["currency"], l["no"], l["po_line"] or "", l["sku"],
                                 str(l["qty"]), l["unit"], str(l["price"]), f"{l['amount']:.2f}", f"{sub:.2f}",
                                 f"{tax:.2f}", f"{total:.2f}"))
        else:
            doc = f"invoices/{full['id']}.txt"
            if full["layout"] == "pinecrest":
                po_qty = {}
                items = {i[0]: i for i in s["items"]}
                for n, ln in enumerate(pos[full["po"]][3] if full["po"] in pos else [], 1):
                    po_qty[n] = D(ln[1]) * items[ln[0]][6].get(ln[2], 1)
                text, rows, hq = lay_pinecrest(full, sup_print, lines, sub, tax, total, rate_label, po_qty)
            else:
                text, rows, hq = LAYOUTS[full["layout"]](full, sup_print, lines, sub, tax, total, rate_label)
            open(os.path.join(base, doc), "w").write("\n".join(text) + "\n")
            key["readings"][doc] = {
                "document_type": "invoice", "document_number": full["number"], "document_date": full["date"],
                "po_number": full["po"], "supplier_tax_id": sup_print["tax_id"],
                "currency": full.get("currency") or sup["currency"], "subtotal": f"{sub:.2f}", "tax_total": f"{tax:.2f}",
                "total": f"{total:.2f}", "header_quotes": hq,
                "lines": [dict(line_no=l["no"], po_line=r["po_line"], sku=r["sku"], supplier_part=r["supplier_part"],
                               quantity=str(l["qty"]), unit_code=l["unit"], pack_size=r["pack_size"],
                               unit_price=str(l["price"]), line_amount=f"{l['amount']:.2f}", quantity_rejected="",
                               quote=r["quote"]) for l, r in zip(lines, rows)]}
        key["invoices"].append(doc)
        if full["expect"]:
            for kind, line_no, values in full["expect"]:
                key["exceptions"].append({"kind": kind, "doc": doc, "line_no": line_no, "values": values})
        else:
            key["clear"].append(doc)
        inv["_doc"] = doc
    write_csv(os.path.join(base, "invoices_edi.csv"),
              ["invoice_number", "invoice_date", "supplier_tax_id", "po_number", "currency", "line_no", "po_line", "sku",
               "quantity", "unit", "unit_price", "line_amount", "subtotal", "tax_total", "total"], edi_rows)
    # duplicates name the earlier document by its id in this set
    ids = {i["id"]: i["_doc"] for i in s["invoices"]}
    for e in key["exceptions"]:
        if "of" in e["values"]:
            e["values"]["of"] = ids[e["values"]["of"].split("/")[1].split(".")[0]]
    os.makedirs(os.path.join(ROOT, "data", "keys"), exist_ok=True)
    json.dump(key, open(os.path.join(ROOT, "data", "keys", f"{name}.json"), "w"), indent=1)
    return key


if __name__ == "__main__":
    for n, s in (("dev", DEV), ("heldout", HELDOUT)):
        k = make(n, s)
        print(f"{n}: {len(k['invoices'])} invoices ({sum(1 for d in k['invoices'] if d.endswith('.txt'))} text), "
              f"{len(k['receipts'])} receipts ({sum(1 for d in k['receipts'] if d.endswith('.txt'))} text), "
              f"{len(k['exceptions'])} key mismatches, {len(k['clear'])} clear")
