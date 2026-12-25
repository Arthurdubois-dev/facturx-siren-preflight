> **Enterprise & CI/CD Batch Workflow ($29):** Upgrade to the Factur-X SIREN/SIRET Pro Pack ($29) for multi-file batch auditing, PDP/PPF CSV error summaries, and automated GitHub Actions CI gates. [**Get Pro Batch & CI Pack ($29) &rarr;**](https://gumroad.com/l/mzgxi)

# facturx-siren-preflight

Zero-dependency Python CLI to pre-validate French Mandatory E-Invoicing (Factur-X / EN 16931 CII XML) files, INSEE SIREN/SIRET Luhn checksums, and French TVA Intracommunautaire keys prior to PDP / PPF / Chorus Pro submission.

## What It Catches Locally
- Invalid or missing BT-24 EN 16931 / Factur-X profile URIs
- Invalid UNTDID 1001 invoice TypeCodes (380, 381, 384, 389)
- Corrupted Seller/Buyer SIREN or SIRET numbers (9/14-digit INSEE Luhn check)
- Mismatched French TVA Intracommunautaire keys (FR + 2-char modulo-97 key + SIREN)
- EN 16931 BR-CO-15 arithmetic mismatches (TaxBasis + TaxTotal != GrandTotal)

## Quick Start
Run in terminal: python facturx_preflight.py samples/broken_facturx_cii.xml

## Automated Factur-X PDF/A-3 Embedding & Batch Audit Dossier
Repair legacy ERP XML exports, embed compliant PDF/A-3 attachments, and generate audit-ready PDP/PPF validation reports (-) or contact arthurdubois.work@gmail.com for cabinet comptable / ERP integrator batch API access.


