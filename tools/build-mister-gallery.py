"""Add public BAZSET MiSTer game definitions to the Workshop gallery."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
import html
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
page = ROOT / 'workshop.html'
source = page.read_text(encoding='utf-8')


def normalized(name):
    return re.sub(r'[^a-z0-9]+', ' ', name.lower()).strip()


class PocketArt(HTMLParser):
    def __init__(self):
        super().__init__()
        self.name = None
        self.art = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article':
            self.name = attrs.get('data-name') if attrs.get('data-platform') == 'pocket' else None
        if tag == 'img' and self.name and 'workshop-art/' in attrs.get('src', ''):
            self.art[normalized(self.name)] = attrs['src']


manifest_path = ROOT / 'tools' / 'mister-marquee-sources.json'
marquees = json.loads(manifest_path.read_text(encoding='utf-8'))['matches'] if manifest_path.exists() else {}
tree = json.loads(subprocess.check_output(['gh', 'api', 'repos/bazset/MiSTer_BAZSET/git/trees/main?recursive=1']))
if tree.get('truncated'):
    raise ValueError('MiSTer tree is incomplete')
paths = sorted((item['path'] for item in tree['tree'] if item['type'] == 'blob'
                and item['path'].startswith('_Arcade/_BAZSET/') and item['path'].lower().endswith('.mra')), key=str.lower)
# Multicores get one card. Their sub games never get cards of their own.
MULTICORES = {
    '_Arcade/_BAZSET/_EXPRO02/': dict(
        name='EXPRO-02 Arcade Collection',
        desc="Gals Panic, Fantasia, Fantasy '95, Gals Hustler, Hot Night, Miss World, New Fantasia, Pocket Gals V.I.P, Super Model, Zip & Zap and more in one MiSTer multicore. {total} game and revision sets."),
}
# Multicores whose MRAs sit beside the single games, matched by MRA file name.
FLAT_MULTICORES = {
    'Arcade-nihon': dict(
        name='Nihon System Arcade Collection',
        games=('Counter Run (bootleg set 1)', 'Free Kick', 'Gigas', 'Gigas Mark II', 'Perfect Billiard'),
        desc='Counter Run, Free Kick, Gigas, Gigas Mark II and Perfect Billiard: Nihon System brick-breaking, action and billiards games in one MiSTer multicore.'),
}
cards = []
grouped = set()
for path in paths:
    rbf = next((r for r, c in FLAT_MULTICORES.items() if Path(path).stem in c['games']), None)
    if rbf:
        if rbf not in grouped:
            grouped.add(rbf)
            core = FLAT_MULTICORES[rbf]
            url = 'https://github.com/bazset/MiSTer_BAZSET/tree/main/_Arcade/_BAZSET'
            cards.append(f'<article class="gallery-card" data-platform="mister" data-type="released" data-name="{html.escape(core["name"], quote=True)}" data-rbf="{rbf}">'
                         f'<div class="gallery-art"><img src="assets/mister-placeholder.svg" alt="" loading="lazy"></div>'
                         f'<div class="gallery-body"><p class="tag">MiSTer FPGA · Multicore</p>'
                         f'<h3>{html.escape(core["name"])}</h3><p>{html.escape(core["desc"])}</p>'
                         f'<a href="{url}">View MRAs on GitHub ↗</a></div></article>')
        continue
    folder = next((f for f in MULTICORES if path.startswith(f)), None)
    if folder:
        if folder not in grouped:
            grouped.add(folder)
            core = MULTICORES[folder]
            total = sum(p.startswith(folder) for p in paths)
            url = 'https://github.com/bazset/MiSTer_BAZSET/tree/main/' + quote(folder.rstrip('/'))
            cards.append(f'<article class="gallery-card" data-platform="mister" data-type="released" data-name="{html.escape(core["name"], quote=True)}">'
                         f'<div class="gallery-art"><img src="assets/mister-placeholder.svg" alt="" loading="lazy"></div>'
                         f'<div class="gallery-body"><p class="tag">MiSTer FPGA · Multicore</p>'
                         f'<h3>{html.escape(core["name"])}</h3><p>{html.escape(core["desc"].format(total=total))}</p>'
                         f'<a href="{html.escape(url)}">View MRAs on GitHub ↗</a></div></article>')
        continue
    name = Path(path).stem
    base = re.sub(r'(\s*\([^()]*\))+$', '', name)
    image = marquees.get(name, {}).get('file', 'assets/mister-placeholder.svg')
    url = 'https://github.com/bazset/MiSTer_BAZSET/blob/main/' + quote(path)
    cards.append(f'<article class="gallery-card" data-platform="mister" data-type="released" data-name="{html.escape(name, quote=True)}">'
                 f'<div class="gallery-art"><img src="{html.escape(image)}" alt="" loading="lazy"></div>'
                 f'<div class="gallery-body"><p class="tag">MiSTer FPGA · Game definition</p>'
                 f'<h3>{html.escape(name)}</h3><a href="{html.escape(url)}">View MRA on GitHub ↗</a></div></article>')
source, count = re.subn(r'<!-- MISTER START -->.*?<!-- MISTER END -->',
                        '<!-- MISTER START -->\n' + '\n'.join(cards) + '\n<!-- MISTER END -->', source, flags=re.S)
if count != 1:
    raise ValueError('MiSTer gallery markers missing')
page.write_text(source, encoding='utf-8')
print(f'Added {len(cards)} MiSTer cards.')

subprocess.run([sys.executable, str(ROOT / 'tools' / 'apply-patreon-dates.py')], check=True)
subprocess.run([sys.executable, str(ROOT / 'tools' / 'apply-mister-art.py')], check=True)
subprocess.run([sys.executable, str(ROOT / 'tools' / 'apply-release-dates.py')], check=True)
