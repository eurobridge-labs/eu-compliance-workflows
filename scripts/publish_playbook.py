"""Publish at most one article, with a durable pre-POST reservation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from scripts.publish_devto import request

ROOT = Path('articles')


def article(path):
    body = path.read_text(encoding='utf-8')
    if not body.startswith('# ') or not body.splitlines()[0][2:].strip():
        raise ValueError('Article must start with a title')
    return {'title': body.splitlines()[0][2:].strip(), 'body_markdown': body,
            'published': True, 'tags': ['security', 'compliance', 'automation', 'europe']}


def duplicate(item, existing):
    title = item['title'].strip().casefold()
    canonical = item.get('canonical_url')
    return any(str(row.get('title') or '').strip().casefold() == title or
               (canonical and row.get('canonical_url') == canonical) for row in existing)


def history(headers):
    result = []
    for page in range(1, 101):
        rows = json.loads(request(f'https://dev.to/api/articles/me/all?per_page=100&page={page}', headers))
        if not isinstance(rows, list):
            raise ValueError('Cannot verify article history')
        result.extend(rows)
        if len(rows) < 100:
            return result
    raise ValueError('Article history exceeds safety limit')


def main():
    mode = sys.argv[1]
    if mode == 'launch':
        paths = [ROOT / 'launch-eu-compliance-mcp-suite.md']
    elif mode == 'queue':
        paths = sorted((ROOT / 'queue').glob('*.md'))
    else:
        raise SystemExit('Unsupported article selection')
    headers = {'api-key': os.environ['DEVTO_API_KEY'], 'Content-Type': 'application/json',
               'User-Agent': 'Mozilla/5.0 EuroBridgePublisher/1.0'}
    existing = history(headers)
    for path in paths:
        item = article(path)
        if duplicate(item, existing):
            print('Already published:', item['title'])
            continue
        marker = Path('.devto-reservations') / (hashlib.sha256(item['title'].casefold().encode()).hexdigest() + '.json')
        if marker.exists():
            raise SystemExit('Publication reserved but not found; reconcile manually before retry.')
        marker.parent.mkdir(exist_ok=True)
        marker.write_text(json.dumps({'title': item['title'], 'state': 'reserved; verify Dev.to before retry'}) + '\n', encoding='utf-8')
        subprocess.run(['git', 'add', str(marker)], check=True)
        subprocess.run(['git', 'commit', '-m', 'Reserve Dev.to article publication'], check=True)
        subprocess.run(['git', 'push'], check=True)
        try:
            response = json.loads(request('https://dev.to/api/articles', headers, json.dumps({'article': item}).encode()))
        except Exception as exc:
            raise SystemExit('Publication outcome uncertain; inspect Dev.to before retry.') from exc
        if not response.get('url'):
            raise SystemExit('Publication outcome uncertain; inspect Dev.to before retry.')
        print('Created article:', response['url'])
        return
    print('No unpublished articles in selection.')


if __name__ == '__main__':
    main()
