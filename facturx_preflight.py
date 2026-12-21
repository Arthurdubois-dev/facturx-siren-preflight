import sys
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

CHECKOUT_URL = "https://github.com/Arthurdubois-dev/facturx-siren-preflight"
PARTNER_CONTACT = "arthurdubois.work@gmail.com"

def luhn_check(number_str):
    digits = [int(d) for d in number_str]
    checksum = 0
    reverse_digits = digits[::-1]
    for i, d in enumerate(reverse_digits):
        if i % 2 == 1:
            doubled = d * 2
            checksum += doubled - 9 if doubled > 9 else doubled
        else:
            checksum += d
    return checksum % 10 == 0

def validate_siren_siret(code):
    clean = re.sub(r"\s+", "", str(code or ""))
    if not clean.isdigit() or len(clean) not in (9, 14):
        return False, "Must be 9 digits (SIREN) or 14 digits (SIRET)"
    if clean.startswith("356000000") and len(clean) == 14:
        return sum(int(d) for d in clean) % 5 == 0, "La Poste special SIRET rule"
    if len(clean) == 14 and not luhn_check(clean[:9]):
        return False, "Parent 9-digit SIREN fails Luhn checksum"
    if not luhn_check(clean):
        return False, "Fails French INSEE Luhn checksum"
    return True, "Valid"

def validate_fr_tva(tva, siren):
    clean = re.sub(r"\s+", "", str(tva or "")).upper()
    if not re.match(r"^FR[0-9A-Z]{2}[0-9]{9}$", clean):
        return False, "Invalid format (expected FR + 2 key chars + 9-digit SIREN)"
    embedded_siren = clean[4:]
    if siren and len(siren) >= 9 and embedded_siren != siren[:9]:
        return False, f"Embedded SIREN ({embedded_siren}) mismatches seller/buyer SIREN ({siren[:9]})"
    if clean[2:4].isdigit():
        expected_key = (12 + 3 * (int(embedded_siren) % 97)) % 97
        if int(clean[2:4]) != expected_key:
            return False, f"Invalid FR VAT key '{clean[2:4]}' (expected '{expected_key:02d}')"
    return True, "Valid"

def local_name(tag):
    return tag.split("}", 1)[1] if "}" in tag else tag

def find_first_text(root, target_local):
    for elem in root.iter():
        if local_name(elem.tag) == target_local and elem.text and elem.text.strip():
            return elem.text.strip()
    return ""

def audit_facturx_xml(filepath):
    with open(filepath, "r", encoding="utf-8-sig") as f:
        raw_xml = f.read()

    blockers = []
    warnings = []

    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError as e:
        print(f"[FATAL] Malformed XML syntax: {e}")
        sys.exit(1)

    root_tag = local_name(root.tag)
    if root_tag != "CrossIndustryInvoice":
        blockers.append(f"Root element is '{root_tag}'; Factur-X / EN 16931 CII requires 'CrossIndustryInvoice'.")

    guideline = find_first_text(root, "ID")
    if "en16931" not in raw_xml.lower() and "factur-x" not in raw_xml.lower():
        blockers.append("Missing BT-24 SpecificationIdentifier (urn:cen.eu:en16931:2017 / Factur-X profile URI) -> PPF/PDP rejection.")

    inv_id = ""
    type_code = ""
    currency = ""
    seller_siren = ""
    seller_tva = ""
    buyer_siren = ""
    tax_basis = None
    tax_total = None
    grand_total = None

    for elem in root.iter():
        lname = local_name(elem.tag)
        if lname == "ExchangedDocument":
            for child in elem:
                if local_name(child.tag) == "ID":
                    inv_id = (child.text or "").strip()
                elif local_name(child.tag) == "TypeCode":
                    type_code = (child.text or "").strip()
        elif lname == "SellerTradeParty":
            for sub in elem.iter():
                sl = local_name(sub.tag)
                if sl == "SpecifiedLegalOrganization":
                    for id_el in sub.iter():
                        if local_name(id_el.tag) == "ID":
                            seller_siren = (id_el.text or "").strip()
                elif sl == "SpecifiedTaxRegistration":
                    for id_el in sub.iter():
                        if local_name(id_el.tag) == "ID":
                            seller_tva = (id_el.text or "").strip()
        elif lname == "BuyerTradeParty":
            for sub in elem.iter():
                if local_name(sub.tag) == "SpecifiedLegalOrganization":
                    for id_el in sub.iter():
                        if local_name(id_el.tag) == "ID":
                            buyer_siren = (id_el.text or "").strip()
        elif lname == "InvoiceCurrencyCode":
            currency = (elem.text or "").strip()
        elif lname == "TaxBasisTotalAmount":
            tax_basis = float((elem.text or "0").strip())
        elif lname == "TaxTotalAmount":
            tax_total = float((elem.text or "0").strip())
        elif lname == "GrandTotalAmount":
            grand_total = float((elem.text or "0").strip())

    if not inv_id:
        blockers.append("Missing BT-1 Invoice Number (ExchangedDocument/ID).")
    if type_code not in ("380", "381", "384", "389"):
        blockers.append(f"Invalid BT-3 TypeCode '{type_code}' (expected UNTDID 1001 code: 380=Invoice, 381=Credit Note).")
    if not currency:
        blockers.append("Missing BT-5 InvoiceCurrencyCode (e.g., EUR).")

    ok_s, msg_s = validate_siren_siret(seller_siren)
    if not ok_s:
        blockers.append(f"Seller SIREN/SIRET '{seller_siren}' rejected (Mandatory French B2B Reform rule): {msg_s}.")

    ok_b, msg_b = validate_siren_siret(buyer_siren)
    if not ok_b:
        blockers.append(f"Buyer SIREN/SIRET '{buyer_siren}' rejected (Mandatory 2026 French B2B routing rule): {msg_b}.")

    ok_t, msg_t = validate_fr_tva(seller_tva, seller_siren)
    if not ok_t:
        blockers.append(f"Seller TVA Intracommunautaire '{seller_tva}' rejected: {msg_t}.")

    if tax_basis is not None and tax_total is not None and grand_total is not None:
        if round(tax_basis + tax_total, 2) != round(grand_total, 2):
            blockers.append(
                f"EN 16931 Arithmetic Failure (BR-CO-15): TaxBasis ({tax_basis:.2f}) + TaxTotal ({tax_total:.2f}) != GrandTotal ({grand_total:.2f})."
            )
    else:
        warnings.append("Incomplete MonetarySummation totals (BT-109 / BT-110 / BT-112) — cannot verify BR-CO-15 balance.")

    print("=" * 72)
    print(f"FRENCH E-INVOICING (FACTUR-X / EN 16931 CII) PRE-VALIDATOR | {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print(f"File: {os.path.basename(filepath)} | Invoice ID: {inv_id or 'N/A'}")
    print("=" * 72)

    if not blockers and not warnings:
        print("[PASS] Zero EN 16931 / PDP / Chorus Pro schema or SIREN blockers detected.")
    else:
        for b in blockers:
            print(f"[BLOCKER] {b}")
        for w in warnings:
            print(f"[NOTICE]  {w}")

    print("-" * 72)
    if blockers:
        print("AUTOMATED FACTUR-X PDF/A-3 + EN 16931 XML REPAIR & BATCH VALIDATOR:")
        print(f"-> Auto-repair CII XML, embed PDF/A-3 & generate PDP/PPF compliance report:")
        print(f"   {CHECKOUT_URL}")
        print(f"-> Cabinets Comptables / ERP Integrators Batch API (>50 invoices): {PARTNER_CONTACT}")
    print("=" * 72)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python facturx_preflight.py <invoice_cii.xml>")
        sys.exit(1)
    audit_facturx_xml(sys.argv[1])

