"""Run one example Actor once; transport errors are never retried."""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ACTORS = {
    "cra": ("eu-cra-euvd-compliance-mcp", 0.05),
    "nis2": ("eu-nis2-dora-posture-mcp", 0.01),
    "peppol": ("eu-peppol-einvoice-mcp", 0.01),
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    kind, file = sys.argv[1:]
    actor, cap = ACTORS[kind]
    token = os.environ["APIFY_TOKEN"]
    payload = json.loads(Path(file).read_text(encoding="utf-8"))
    url = f"https://api.apify.com/v2/acts/eurobridge-labs~{actor}/run-sync-get-dataset-items?timeout=120&maxTotalChargeUsd={cap}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=135) as response:
            rows = json.load(response)
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SystemExit("Request failed or outcome is uncertain. Inspect Apify runs and billing before retrying.") from exc
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise SystemExit("Unexpected dataset result; inspect the Actor run before retrying.")
    row = rows[0]
    print(json.dumps(row, indent=2))
    if kind == "cra" and row.get("craComplianceStatus") != "PASS":
        raise SystemExit("CRA audit did not return PASS; review findings and errors.")
    if kind == "nis2" and (row.get("status") != "COMPLETE" or row.get("verdict") != "STRONG_POSTURE"):
        raise SystemExit("Posture audit did not return COMPLETE/STRONG_POSTURE; review the result.")
    if kind == "peppol" and row.get("status") != "VALID":
        raise SystemExit("Invoice did not return VALID; review the result.")


if __name__ == "__main__":
    main()
