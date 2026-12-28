"""Import the public Patreon sitemap text supplied by the owner."""
import argparse
from datetime import datetime
from pathlib import Path
import json
import re
import html

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://www.patreon.com/cw/bazset/sitemap'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('sitemap', type=Path)
    args = parser.parse_args()
    lines = [line.strip() for line in args.sitemap.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    year = None
    entries = []
    i = 0
    while i < len(lines):
        heading = re.fullmatch(r'Posts from (\d{4})', lines[i])
        if heading:
            year = int(heading[1])
            i += 1
            continue
        if not year or not re.fullmatch(r'[A-Z][a-z]{2} \d{1,2}', lines[i]) or i + 1 >= len(lines):
            raise ValueError(f'Unexpected sitemap line {i + 1}: {lines[i]}')
        posted = datetime.strptime(f'{lines[i]} {year}', '%b %d %Y').date().isoformat()
        title = lines[i + 1]
        platforms = []
        if re.search(r'analogue\s*pocket|openfpga', title, re.I):
            platforms.append('pocket')
        if re.search(r'mi\s*ster(?:\s*fpga)?', title, re.I):
            platforms.append('mister')
        kind = 'beta' if re.search(r'\bbeta\b|\bb\d\d\b', title, re.I) else 'update' if re.search(r'\bupdate\b|\bfix\b', title, re.I) else 'post'
        entries.append(dict(date=posted, title=title, platforms=platforms, kind=kind))
        i += 2
    data = dict(source=SOURCE, description='Owner-provided public Patreon sitemap. Dates are post dates.', entries=entries)
    (ROOT / 'tools/patreon-post-dates.json').write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    history = ['# Patreon post history', '', f'Source: [BAZSET Patreon sitemap]({SOURCE}). Dates are post dates.', '']
    for entry in entries:
        history.append(f"- **{entry['date']}** — {entry['title']}")
    (ROOT / 'PATREON_POST_HISTORY.md').write_text('\n'.join(history) + '\n', encoding='utf-8')
    rows = '\n'.join(
        f"<tr><td><time datetime=\"{e['date']}\">{e['date']}</time></td>"
        f"<td>{html.escape(e['title'])}</td><td>{e['kind']}</td></tr>" for e in entries)
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Patreon post history · BAZSET</title><link rel="stylesheet" href="workshop.css">
<style>
body{{margin:0}} .history{{max-width:1000px;margin:48px auto;padding:0 20px}}
.history table{{width:100%;border-collapse:collapse;text-align:left}}
.history td,.history th{{padding:12px 8px;border-bottom:1px solid var(--line)}}
.history input{{width:100%;box-sizing:border-box;padding:12px;margin:12px 0 24px}}
.history nav{{display:flex;gap:20px;flex-wrap:wrap}} .history td:first-child{{white-space:nowrap}}
</style></head><body><main class="history">
<nav><a href="index.html">BAZSET Home</a><a href="workshop.html">Core Workshop</a></nav>
<h1>Patreon post history</h1><p>{len(entries)} posts from the owner-provided
<a href="{SOURCE}">public sitemap</a>. Dates refer to posts and include updates and beta posts.</p>
<label for="history-search">Search posts</label><input id="history-search" type="search" placeholder="Game or date">
<table><thead><tr><th>Date</th><th>Post</th><th>Type</th></tr></thead><tbody>{rows}</tbody></table>
<script>document.querySelector('#history-search').addEventListener('input',e=>{{
document.querySelectorAll('tbody tr').forEach(row=>row.hidden=!row.textContent.toLowerCase().includes(e.target.value.toLowerCase()));
}});</script></main></body></html>'''
    (ROOT / 'patreon-history.html').write_text(page, encoding='utf-8')
    print(f'Imported {len(entries)} posts.')


if __name__ == '__main__':
    main()
