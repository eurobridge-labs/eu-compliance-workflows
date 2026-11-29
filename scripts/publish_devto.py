"""Publish once, after confirming the rendered public canonical digest exists."""
import json
import hashlib
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(url, headers, data=None):
    req = urllib.request.Request(url, headers=headers, data=data, method="POST" if data else "GET")
    with urllib.request.build_opener(NoRedirect).open(req, timeout=30) as response:
        return response.read(5_000_001)


def main():
    path, canonical, rendered_path = sys.argv[1:]
    url = urllib.parse.urlparse(canonical)
    if url.scheme != "https" or not url.hostname or not url.hostname.endswith(".github.io") or url.username or url.password or url.query or url.fragment:
        raise SystemExit("Canonical URL must be an HTTPS GitHub Pages URL without query or fragment.")
    report = Path(path).read_bytes()
    if not report or len(report) > 5_000_000:
        raise SystemExit("Invalid report size")
    rendered = Path(rendered_path).read_bytes()
    if not rendered or request(canonical, {"User-Agent": "eu-compliance-radar/1.0"}) != rendered:
        raise SystemExit("Public canonical digest is missing or differs from the local file")
    marker = Path(".devto-reservations") / (hashlib.sha256(canonical.encode()).hexdigest() + ".json")
    if marker.exists():
        print("Publication already reserved; inspect Dev.to before any manual reconciliation.")
        return
    headers = {"api-key": os.environ["DEVTO_API_KEY"], "Content-Type": "application/json", "User-Agent": "eu-compliance-radar/1.0"}
    for page in range(1, 101):
        items = json.loads(request(f"https://dev.to/api/articles/me/all?per_page=100&page={page}", headers))
        if not isinstance(items, list):
            raise SystemExit("Cannot verify existing articles")
        if any(item.get("canonical_url") == canonical for item in items):
            print("An article with this canonical URL already exists; skipping.")
            return
        if len(items) < 100:
            break
    else:
        raise SystemExit("Article history exceeds safety limit")
    # A durable reservation prevents any automatic replay after an uncertain POST.
    marker.parent.mkdir(exist_ok=True)
    marker.write_text(json.dumps({"canonical_url": canonical, "state": "reserved; verify Dev.to before retry"}) + "\n", encoding="utf-8")
    subprocess.run(["git", "add", str(marker)], check=True)
    subprocess.run(["git", "commit", "-m", "Reserve Dev.to publication"], check=True)
    subprocess.run(["git", "push"], check=True)
    body = report.decode("utf-8")
    title = body.splitlines()[0].removeprefix("# ").strip()
    payload = {"article": {"title": title, "body_markdown": body, "published": True, "canonical_url": canonical, "tags": ["security", "compliance", "vulnerability", "europe"]}}
    try:
        result = json.loads(request("https://dev.to/api/articles", headers, json.dumps(payload).encode()))
    except Exception as exc:
        raise SystemExit("Draft creation outcome uncertain. Check Dev.to before retrying.") from exc
    print("Created article:", result.get("url", "check Dev.to dashboard"))


if __name__ == "__main__":
    main()
