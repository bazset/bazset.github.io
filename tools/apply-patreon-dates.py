"""Annotate cards with matching public post dates, keeping uncertain matches explicit."""
from pathlib import Path
from datetime import date
import html
import json
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'workshop.html'
DATA = ROOT / 'tools/patreon-post-dates.json'
INSTALL = 'https://www.patreon.com/collection/2562106'

# Names used by the catalogue and by the public post titles.
ALIASES = [
    ['Irem M72', 'Irem M72 Arcade Collection'],
    ['Sega System 16', 'Sega System 16 Arcade Collection'],
    ['Namco System 1 Multicore', 'Namco System 1 (plus System 86) Arcade Collection'],
    ['Nintendo VS. System', 'NintendoVS Arcade Collection'],
    ['Toaplan 68k Multicore', 'Toaplan68K Arcade Collection'],
    ['Technos 6809', 'Technos6809 Arcade Collection'],
    ['Capcom CPS III', 'BAZSET Presents: Capcom Play System III'],
    ['Mach Breakers', 'Mach Breakers: Numan Athletics 2'],
    ['Puckman Multi', 'Puckman Multi Arcade Collection'],
    ['Taito F2 Arcade Collection', 'Taito F2'],
    ['Bonze Adventure / Jigoku Meguri', 'Bonze Adventure'],
    ['Universal Do! Castle Family', "Mr. Do’s Castle Family"],
    ['Mysterious Stones', "Mysterious Stones: Dr. John's Adventure"],
    ['Sega System 1 / System 2', 'Sega System 1/2'],
]


def key(value):
    value = re.sub(r'\s*[-–—]\s*(?:Analogue Pocket|Mi\s*STer|OpenFPGA).*$', '', value, flags=re.I)
    value = re.sub(r'\s*\([^()]*\)', '', value)
    value = re.sub(r'\s*\[[^\]]*\]', '', value)
    value = re.sub(r'\s+(?:beta\s*)?b\d\d\b.*$', '', value, flags=re.I)
    value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', value.lower())


def main():
    alias = {}
    for group in ALIASES:
        for title in group:
            alias[key(title)] = key(group[0])
    def canonical(title):
        k = key(title)
        return alias.get(k, k)

    entries = json.loads(DATA.read_text(encoding='utf-8'))['entries']
    core_path = ROOT / 'tools/mister-game-definitions.json'
    cores = {}
    if core_path.exists():
        cores = {e['name']: e['rbf'] for e in json.loads(core_path.read_text(encoding='utf-8'))['entries']}
    # A core update is useful context, but it does not date each game in the core.
    collection_posts = {'EXPRO02B96': 'EXPRO-02 Arcade Collection'}
    index = {}
    for entry in entries:
        index.setdefault(canonical(entry['title']), []).append(entry)
    counts = dict(platform=0, title_only=0, beta=0, unknown=0)
    unmatched = []

    def annotate(match):
        card = match.group()
        attrs = re.search(r'data-platform="([^"]+)" data-type="([^"]+)" data-name="([^"]+)"', card)
        if not attrs:
            return card
        platform, kind, raw_name = attrs.groups()
        name = html.unescape(raw_name)
        candidates = [e for e in index.get(canonical(name), [])
                      if not e['platforms'] or platform in e['platforms']]
        if kind == 'released':
            candidates = [e for e in candidates if e['kind'] == 'post']
        else:
            candidates = [e for e in candidates if e['kind'] == 'beta']
        candidates.sort(key=lambda e: (not bool(e['platforms']), e['date']))
        entry = candidates[0] if candidates else None
        card = re.sub(r' data-post-date="[^"]*"', '', card)
        card = re.sub(r'<time\b[^>]*>.*?</time>', '', card, flags=re.S)
        card = re.sub(r'<span class="date-unknown">.*?</span>', '', card, flags=re.S)
        card = re.sub(r'<span class="collection-date">.*?</span>', '', card, flags=re.S)
        card = re.sub(r'<a class="install-link"[^>]*>.*?</a>', '', card, flags=re.S)
        if entry:
            posted = date.fromisoformat(entry['date'])
            status = 'beta' if entry['kind'] == 'beta' else 'platform' if entry['platforms'] else 'title_only'
            counts[status] += 1
            suffix = ' · platform unlisted' if status == 'title_only' else ''
            label = 'Beta post' if status == 'beta' else 'Patreon post'
            card = card.replace('<article ', f'<article data-post-date="{posted.isoformat()}" ', 1)
            label = f'<time datetime="{posted.isoformat()}">{label} · {posted:%d %b %Y}{suffix}</time>'
        else:
            counts['unknown'] += 1
            unmatched.append(dict(platform=platform, name=name))
            label = '<span class="date-unknown">Patreon date unconfirmed</span>'
            collection = collection_posts.get(cores.get(name, '')) if platform == 'mister' else None
            if collection:
                related = [e for e in entries if 'mister' in e['platforms']
                           and e['kind'] == 'update' and e['title'].startswith(collection)]
                if related:
                    posted = date.fromisoformat(related[0]['date'])
                    label += f'<span class="collection-date">Core update · {posted:%d %b %Y}</span>'
        if '<div class="gallery-meta">' in card:
            card = card.replace('<div class="gallery-meta">', '<div class="gallery-meta">' + label, 1)
        else:
            card = card.replace('<a href=', '<div class="gallery-meta">' + label + '</div><a href=', 1)
        card = card.replace('</article>', f'<a class="install-link" href="{INSTALL}">How to install · Patreon ↗</a></article>')
        return card

    source = PAGE.read_text(encoding='utf-8')
    source = re.sub(r'<article\b.*?</article>', annotate, source, flags=re.S)
    PAGE.write_text(source, encoding='utf-8')
    report = dict(counts=counts, unconfirmed=unmatched)
    (ROOT / 'tools/patreon-match-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('Patreon date matches:', counts)


if __name__ == '__main__':
    main()
