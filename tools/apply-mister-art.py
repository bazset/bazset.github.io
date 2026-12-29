"""Reuse BAZSET Pocket title artwork and the owner's COMAD marquee on MiSTer cards."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen
import html
import json
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'workshop.html'
COMAD_URL = 'https://raw.githubusercontent.com/bazset/OpenFPGA_BAZSET/main/docs/assets/marquees/expro02-colour.webp'
COMAD_FILE = 'assets/workshop-marquees/comad-expro02.webp'
POCKET_BASE = 'https://github.com/bazset/OpenFPGA_BAZSET/blob/main/Pocket_Manager_Public/theme/marquees/'
ALIASES = {
    'Mille Miglia 2': 'Great 1000 Miles Rally 2',
    'Asuka & Asuka': 'Asuka Shoot ’em Up Collection',
    'Gals Panic II - Quiz Version': 'Gals Panic II',
    'Gals Panic II - Special Edition': 'Gals Panic II',
}


def key(name):
    name = re.sub(r'(\s*\([^()]*\))+$', '', name).strip()
    name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', name.lower())


class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article' and 'gallery-card' in attrs.get('class', ''):
            self.current = attrs
            self.cards.append(attrs)
        if tag == 'img' and self.current is not None:
            self.current['image'] = attrs.get('src', '')

    def handle_endtag(self, tag):
        if tag == 'article':
            self.current = None


def main():
    source = PAGE.read_text(encoding='utf-8')
    parser = Cards()
    parser.feed(source)
    pocket = {key(c['data-name']): c for c in parser.cards if c.get('data-platform') == 'pocket'}
    primary = json.loads((ROOT / 'tools/mister-marquee-sources.json').read_text(encoding='utf-8'))['matches']
    reviewed_path = ROOT / 'tools/mister-reviewed-art.json'
    reviewed = json.loads(reviewed_path.read_text(encoding='utf-8')) if reviewed_path.exists() else {}
    definitions = json.loads((ROOT / 'tools/mister-game-definitions.json').read_text(encoding='utf-8'))['entries']
    cores = {e['name']: e['rbf'] for e in definitions}
    aliases = {key(k): key(v) for k, v in ALIASES.items()}
    manifest = {}
    missing = []
    for card in parser.cards:
        if card.get('data-platform') != 'mister':
            continue
        name = card['data-name']
        if name in primary and key(name) != key('Space Gun'):
            manifest[name] = dict(file=primary[name]['file'], kind='marquee', source=primary[name]['source'])
            continue
        if cores.get(name, '').upper().startswith('EXPRO02') or 'comad' in name.lower() or name == 'EXPRO-02 Arcade Collection':
            manifest[name] = dict(file=COMAD_FILE, kind='comad', source=COMAD_URL)
            continue
        k = key(name)
        match = pocket.get(aliases.get(k, k))
        if match and (ROOT / match['image']).is_file():
            filename = Path(match['image']).name
            manifest[name] = dict(file=match['image'], kind='pocket', source=POCKET_BASE + filename)
        elif name in reviewed and (ROOT / reviewed[name]['file']).is_file():
            manifest[name] = dict(reviewed[name], kind='searched')
        else:
            missing.append(name)

    dest = ROOT / COMAD_FILE
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(COMAD_URL, timeout=30) as response:
            dest.write_bytes(response.read())

    def update(match):
        card = match.group()
        name = re.search(r'data-name="([^"]+)"', card)
        if 'data-platform="mister"' not in card or not name:
            return card
        entry = manifest.get(html.unescape(name[1]))
        kind = entry['kind'] if entry else 'missing'
        image = entry['file'] if entry else 'assets/mister-placeholder.svg'
        card = re.sub(r' data-art-kind="[^"]*"', '', card)
        card = card.replace('<article ', f'<article data-art-kind="{kind}" ', 1)
        return re.sub(r'(<div class="gallery-art"><img src=")[^"]+', lambda m: m[1] + image, card, count=1)

    source = re.sub(r'<article\b.*?</article>', update, source, flags=re.S)
    PAGE.write_text(source, encoding='utf-8')
    result = dict(matches=manifest, missing=missing)
    (ROOT / 'tools/mister-art-fallbacks.json').write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    from collections import Counter
    print('MiSTer artwork:', dict(Counter(e['kind'] for e in manifest.values())), 'missing:', len(missing))


if __name__ == '__main__':
    main()
