"""Refresh the local Workshop gallery from the public OpenFPGA catalogue.

Requires Python and authenticated GitHub CLI. Does not publish anything.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
import base64
import html
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = 'bazset/OpenFPGA_BAZSET'


def github_file(path):
    result = subprocess.check_output(['gh', 'api', f'repos/{REPO}/contents/{path}'])
    return base64.b64decode(json.loads(result)['content']).decode('utf-8-sig')


def plain(value):
    return html.unescape(re.sub(r'<[^>]+>', '', value)).strip()


def normalized(value):
    return re.sub(r'[^a-z0-9]+', ' ', value.lower()).strip()


catalogue = github_file('docs/index.html')
news = github_file('docs/WHATS_NEW.md')
dates = []
for heading in re.findall(r'^##\s+(.+)$', news, re.M):
    match = re.match(r'(.+?\d{4})\s+-\s+(.+)', heading.strip())
    if match:
        try:
            dates.append((normalized(match[2]), datetime.strptime(match[1], '%B %d, %Y').date()))
        except ValueError:
            pass

cards = []
for article in re.findall(r'<article class="game-card".*?</article>', catalogue, re.S):
    ident = re.search(r'\bid="([a-z0-9_]+)"', article)
    status = re.search(r'data-status="([^"]+)"', article)
    title = re.search(r'<h3>(.*?)</h3>', article, re.S)
    art = re.search(r'<img[^>]+src="([^"]+)"', article)
    if not all((ident, status, title, art)):
        raise ValueError('Incomplete catalogue card')
    name = plain(title[1])
    desc = re.search(r'<p class="description">(.*?)</p>', article, re.S)
    meta = re.search(r'<div class="meta">(.*?)</div>', article, re.S)
    version = re.findall(r'<span>(.*?)</span>', meta[1], re.S) if meta else []
    date = max((d for heading, d in dates if heading == normalized(name) or heading.startswith(normalized(name) + ' ')), default=None)
    cards.append(dict(id=ident[1], status=status[1], name=name, art=art[1],
                      desc=plain(desc[1]) if desc else '', date=date,
                      version=plain(version[-1]) if version else ''))

art_dir = ROOT / 'assets' / 'workshop-art'
art_dir.mkdir(parents=True, exist_ok=True)


def download(card):
    source = card['art']
    if not source.startswith('assets/') or '..' in source:
        raise ValueError(f'Unexpected artwork path {source}')
    suffix = Path(source).suffix.lower()
    dest = art_dir / (card['id'] + suffix)
    url = f'https://raw.githubusercontent.com/{REPO}/main/docs/{quote(source)}'
    with urlopen(url, timeout=30) as response:
        data = response.read()
    if not data or data.lstrip().startswith(b'<'):
        raise ValueError(f'Invalid image response for {source}')
    dest.write_bytes(data)
    card['local_art'] = 'assets/workshop-art/' + dest.name


with ThreadPoolExecutor(max_workers=8) as pool:
    list(pool.map(download, cards))

cards.sort(key=lambda c: (c['status'] != 'Released', -(c['date'].toordinal() if c['date'] else 0), c['name'].lower()))
escape = html.escape
released = sum(c['status'] == 'Released' for c in cards)
parts = ['<section id="updates" class="gallery" aria-labelledby="gallery-title">',
         '<div class="section-heading"><div><p class="eyebrow muted">OPENFPGA COLLECTION</p>'
         f'<h2 id="gallery-title">Release gallery</h2></div><span id="gallery-count" class="count" role="status">{released} released entries</span></div>',
         '<p class="gallery-note">Sorted by public <a href="https://www.patreon.com/cw/bazset/sitemap">Patreon post dates</a>, which may differ from first release dates. Unconfirmed dates appear last.</p>',
         '<div class="gallery-controls"><div class="filters" aria-label="Filter gallery">'
         '<button type="button" data-filter="released" aria-pressed="true">Released</button>'
         '<button type="button" data-filter="development" aria-pressed="false">In development</button>'
         '<button type="button" data-filter="all" aria-pressed="false">All statuses</button></div>'
         '<label>Platform <select id="platform-filter"><option value="all">All platforms</option>'
         '<option value="pocket">Analogue Pocket</option><option value="mister">MiSTer FPGA</option></select></label>'
         '<label>Order <select id="date-order"><option value="newest">Newest first</option><option value="oldest">Oldest first</option></select></label><label>Search <input id="gallery-search" type="search" placeholder="Game title"></label></div>',
         '<div class="gallery-grid">']
for c in cards:
    kind = 'released' if c['status'] == 'Released' else 'development'
    date = f'<time datetime="{c["date"].isoformat()}">Public update · {c["date"].strftime("%d %b %Y")}</time>' if c['date'] else ''
    parts.append(f'<article class="gallery-card" data-platform="pocket" data-type="{kind}" data-name="{escape(c["name"], quote=True)}">'
                 f'<div class="gallery-art"><img src="{escape(c["local_art"])}" alt="" loading="lazy"></div>'
                 f'<div class="gallery-body"><p class="tag">{escape(c["status"])} · Analogue Pocket</p>'
                 f'<h3>{escape(c["name"])}</h3><p>{escape(c["desc"])}</p>'
                 f'<div class="gallery-meta">{date}<span>{escape(c["version"])}</span></div>'
                 f'<a href="https://bazset.github.io/OpenFPGA_BAZSET/#{c["id"]}">View in Pocket catalogue ↗</a></div></article>')
parts += ['<!-- MISTER START --><!-- MISTER END -->', '</div><p id="empty" hidden>No matching entries.</p></section>']
page = ROOT / 'workshop.html'
content = page.read_text(encoding='utf-8')
content, count = re.subn(r'<!-- GALLERY START -->.*?<!-- GALLERY END -->',
                         '<!-- GALLERY START -->\n    ' + '\n    '.join(parts) + '\n    <!-- GALLERY END -->',
                         content, flags=re.S)
if count != 1:
    raise ValueError('Gallery markers missing')
page.write_text(content, encoding='utf-8')
print(f'Gallery generated: {released} released, {len(cards) - released} other entries; {len(cards)} images.')
subprocess.run(['python', str(ROOT / 'tools' / 'build-mister-gallery.py')], check=True)
