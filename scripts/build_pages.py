"""Build a dependency-free static Pages site from committed Markdown reports."""
import html
import re
from pathlib import Path


def main():
    destination = Path("_site/radar")
    destination.mkdir(parents=True, exist_ok=True)
    reports = sorted(Path("radar").glob("[0-9][0-9][0-9][0-9]-W[0-9][0-9].md"))
    if not reports:
        raise SystemExit("No dated reports")
    for report in reports:
        source = report.read_text(encoding="utf-8")
        # Preserve the report as accessible, indexed text and link trusted HTTPS targets.
        escaped = html.escape(source)
        escaped = re.sub(r"\[([^\]\n]+)\]\((https://[A-Za-z0-9._~:/?#\[\]@!$&amp;'*+,;=%-]+)\)", r'<a href="\2">\1</a>', escaped)
        title = html.escape(source.splitlines()[0].removeprefix("# "))
        page = f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title></head><body><main><pre style="white-space: pre-wrap; overflow-wrap: anywhere">{escaped}</pre></main></body></html>\n'
        (destination / (report.stem + ".html")).write_text(page, encoding="utf-8", newline="\n")
    links = "\n".join(f'<li><a href="radar/{r.stem}.html">{r.stem}</a></li>' for r in reversed(reports))
    Path("_site/index.html").write_text(f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>EU compliance radar</title></head><body><h1>EU compliance radar</h1><ul>{links}</ul></body></html>\n', encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
