import urllib.request
import re
import csv
from bs4 import BeautifulSoup

TARGETS = [
    ("FNFE_MPE_FacturX", "https://fnfe-mpe.org"),
    ("Dolibarr_FR_Assoc", "https://dolibarr.fr"),
    ("Akretion_Odoo_FR", "https://akretion.com"),
    ("OCA_France_ERP", "https://odoo-community.org")
]

def scrape_contacts(name, url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        return [(name, url, f"ERR: {e}", "")]

    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    emails = sorted(set(re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)))
    phones = sorted(set(re.findall(r"(?:\+33|0)[1-9](?:[\s.\-]?\d{2}){4}", text)))

    return [(
        name,
        url,
        "; ".join(emails[:6]),
        "; ".join(phones[:5])
    )]

def main():
    rows = []
    for name, url in TARGETS:
        rows.extend(scrape_contacts(name, url))

    out_file = r"C:\scouting\facturx-capture-test\fr_ecosystem_targets.csv"
    with open(out_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["entity", "source_url", "emails", "phones"])
        writer.writerows(rows)

    print(f"[OK] Saved French Factur-X / ERP ecosystem targets -> {out_file}")
    for r in rows:
        print(f" - {r[0]}: Emails=[{r[2]}] | Phones=[{r[3]}]")

if __name__ == "__main__":
    main()
