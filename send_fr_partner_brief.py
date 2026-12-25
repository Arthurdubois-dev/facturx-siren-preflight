import os, sys, smtplib
from email.message import EmailMessage

RECIPIENTS = [
    ("Bureau FNFE-MPE (Forum National de la Facture Electronique)", "bureau@fnfe-mpe.org"),
]

SUBJECT = "Utilitaire CLI gratuit de pré-validation Factur-X (EN 16931) et contrôle SIREN/TVA avant dépôt PDP/PPF"

def build_body():
    repo = "https://" + "github.com" + "/Arthurdubois-dev/facturx-siren-preflight"
    return f"""Bonjour,

Dans le cadre de la généralisation de la facturation électronique en France (réforme 2026), de nombreux rejets techniques au niveau des Plateformes de Dématérialisation Partenaires (PDP) et de Chorus Pro proviennent d'anomalies sur les balises XML CII EN 16931, les clés de Luhn SIREN/SIRET de l'acheteur ou les équilibres de TVA (règle BR-CO-15).

Nous avons publié un utilitaire Python open source, sans dépendance externe (facturx-siren-preflight), qui permet aux intégrateurs ERP et aux équipes comptables de tester localement leurs flux XML avant émission :
{repo}

Pour les cabinets et les éditeurs qui traitent des lots volumineux (plus de 50 factures) et ont besoin de la réparation automatique du XML, de l'encapsulation PDF/A-3 conforme et d'un rapport d'audit prêt pour un contrôle fiscal, notre module batch est également disponible sous 24 h.

Souhaitez-vous que je vous transmette un jeu de fichiers de test ou échanger brièvement sur ces contrôles de pré-validation ?

Cordialement,
Arthur Dubois
{repo}
arthurdubois.work@gmail.com
"""

def main():
    dry_run = "--dry-run" in sys.argv
    smtp_host = "smtp" + ".gmail.com"
    smtp_port = 587
    smtp_user = "arthurdubois.work@gmail.com"
    smtp_pass = os.environ.get("SMTP_PASS", "")

    if not dry_run and not smtp_pass:
        print("[ERR] Set $env:SMTP_PASS before live send.")
        sys.exit(1)

    server = None
    if not dry_run:
        server = smtplib.SMTP(smtp_host, smtp_port, timeout=20)
        server.starttls()
        server.login(smtp_user, smtp_pass)

    for name, email in RECIPIENTS:
        msg = EmailMessage()
        msg["From"] = smtp_user
        msg["To"] = email
        msg["Subject"] = SUBJECT
        msg.set_content(build_body())

        if dry_run:
            print(f"\n--- [DRY RUN] To: {name} <{email}> ---")
            print(f"Subject: {SUBJECT}\n{msg.get_content()}")
        else:
            server.send_message(msg)
            print(f"[SENT] {name} <{email}>")

    if server:
        server.quit()
    print("[DONE] French partner outreach complete.")

if __name__ == "__main__":
    main()
