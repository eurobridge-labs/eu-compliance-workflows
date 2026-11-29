"""Generate a bounded, source-attributed snapshot from public EUVD and CISA feeds."""
import datetime as dt
import html
import json
import re
import os
import tempfile
import urllib.request
from pathlib import Path

EUVD = "https://euvdservices.enisa.europa.eu/api/lastvulnerabilities"
KEV = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
MAX_BYTES = 20_000_000


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "eu-compliance-radar/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Feed exceeds size limit")
    return json.loads(data)


def render(euvd, kev, today):
    if not isinstance(euvd, list) or not isinstance(kev, dict) or not isinstance(kev.get("vulnerabilities"), list):
        raise ValueError("Unexpected feed structure")
    if not euvd or not kev["vulnerabilities"]:
        raise ValueError("Empty feed; refusing to publish an incomplete report")
    cutoff = today - dt.timedelta(days=7)
    recent = []
    for row in kev["vulnerabilities"]:
        date = dt.date.fromisoformat(row["dateAdded"])
        if cutoff <= date <= today:
            recent.append(row)
    def safe(value):
        value = html.escape(str(value or "")[:300]).replace("\n", " ").replace("\r", " ")
        return re.sub(r"([\\`*{}\[\]()#+.!_|>-])", r"\\\1", value)
    lines = [f"# EU compliance radar — {today.isoformat()}", "", "A snapshot of the latest EUVD entries and CISA KEV additions in the preceding seven days. EUVD's latest endpoint is a limited snapshot, not a complete weekly feed. Review source records and applicability before acting.", "", f"Sources: [ENISA EUVD]({EUVD}) · [CISA KEV]({KEV})", "", "## Latest EUVD snapshot", "", "| EUVD | CVE aliases | Score | Published |", "| --- | --- | --- | --- |"]
    for row in euvd:
        ident = row.get("id", "")
        if not re.fullmatch(r"EUVD-\d{4}-\d+", ident):
            raise ValueError("Invalid EUVD identifier")
        aliases = ", ".join(re.findall(r"CVE-\d{4}-\d{4,}", row.get("aliases") or "")) or "—"
        lines.append(f"| [{ident}](https://euvd.enisa.europa.eu/enisa/{ident}) | {safe(aliases)} | {safe(row.get('baseScore'))} | {safe(row.get('datePublished'))} |")
    lines += ["", "## CISA KEV additions", "", "| CVE | Product | Added | Due |", "| --- | --- | --- | --- |"]
    for row in sorted(recent, key=lambda r: r["dateAdded"], reverse=True):
        cve = row.get("cveID", "")
        if not re.fullmatch(r"CVE-\d{4}-\d{4,}", cve):
            raise ValueError("Invalid CVE identifier")
        lines.append(f"| [{cve}](https://www.cve.org/CVERecord?id={cve}) | {safe(row.get('vendorProject'))} {safe(row.get('product'))} | {safe(row['dateAdded'])} | {safe(row.get('dueDate'))} |")
    if not recent:
        lines.append("| No additions in this window | — | — | — |")
    lines += ["", f"CISA catalog release: {safe(kev.get('dateReleased'))}. Generated {today.isoformat()} UTC.", "", "## Take action", "", "Review affected dependencies with the [CRA / EUVD Actor](https://github.com/eurobridge-labs/eu-cra-euvd-compliance-mcp) and the [CRA release template](https://github.com/eurobridge-labs/eu-compliance-workflows/tree/main/templates/github-actions/cra.yml). Review external posture with the [NIS2 / DORA Actor](https://github.com/eurobridge-labs/eu-nis2-dora-posture-mcp) and [weekly template](https://github.com/eurobridge-labs/eu-compliance-workflows/tree/main/templates/github-actions/nis2.yml). See the [Peppol Actor](https://github.com/eurobridge-labs/eu-peppol-einvoice-mcp), [invoice template](https://github.com/eurobridge-labs/eu-compliance-workflows/tree/main/templates/github-actions/peppol.yml), [KYB Actor](https://github.com/eurobridge-labs/eu-vies-sanctions-lei-mcp) and [n8n examples](https://github.com/eurobridge-labs/eu-compliance-workflows/tree/main/templates/n8n/).", "", "This is technical triage, not legal advice or a determination of compliance.", ""]
    return "\n".join(lines)


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    report = render(fetch(EUVD), fetch(KEV), today)
    iso = today.isocalendar()
    filename = f"{iso.year}-W{iso.week:02d}.md"
    Path("radar").mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir="radar", delete=False, newline="\n") as temp:
        temporary = Path(temp.name)
        try:
            temp.write(report)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, Path("radar") / filename)
    finally:
        temporary.unlink(missing_ok=True)
    readme = Path("README.md")
    content = readme.read_text(encoding="utf-8")
    content = re.sub(r"<!-- radar:latest -->.*?<!-- /radar:latest -->", f"<!-- radar:latest -->Latest digest: [Week {iso.week}, {iso.year}](radar/{filename})<!-- /radar:latest -->", content, flags=re.S)
    readme.write_text(content, encoding="utf-8")
    print(filename)


if __name__ == "__main__":
    main()

