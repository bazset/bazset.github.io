"""Find title-matched MiSTer marquee art in public Libretro MAME artwork sets."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
import html
import json
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'workshop.html'
OUT = ROOT / 'assets/workshop-marquees'
REPOS = ['libretro-thumbnails/mame2003-plus-thumbnail-sources',
         'libretro-thumbnails/mame2003-thumbnail-sources']
MAME_XML = ('https://raw.githubusercontent.com/libretro-thumbnails/'
            'mame2003-plus-thumbnail-sources/master/MAME%202003-Plus%20-%202018-12-31.xml')
# Visual review found unrelated or generic cabinet graphics under these names.
REJECTED = {'Video Eight Ball (CVS)', 'Rainbow Islands (World, rev 2, set 1)'}
CURATED = {'Donkey Kong': 'Donkey Kong (US set 1)'}


def normal(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', s.lower())


def base(s):
    return re.sub(r'(\s*\([^()]*\))+$', '', s).strip()


def fetch(url):
    with urlopen(url, timeout=35) as response:
        return response.read()


def main():
    source = PAGE.read_text(encoding='utf-8')
    names = [html.unescape(n) for n in re.findall(
        r'data-platform="mister" data-type="[^"]+" data-name="([^"]+)"', source)]
    indexes = []
    native_paths = {}
    for repo in REPOS:
        tree = json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/git/trees/master?recursive=1']))
        if tree.get('truncated'):
            raise RuntimeError(f'Incomplete source tree: {repo}')
        index = {}
        for item in tree['tree']:
            path = item['path']
            if item['type'] == 'blob' and path.startswith('Named_Boxarts-MARQUEES/') and path.lower().endswith('.png'):
                title = Path(path).stem
                index.setdefault(normal(base(title)), []).append((title, path))
            if repo == REPOS[0] and path.startswith('marquees/') and path.lower().endswith('.png'):
                native_paths[Path(path).stem] = path
        indexes.append((repo, index))

    # Older MAME descriptions omit some hardware qualifiers. Manufacturer and
    # native set names distinguish these from unrelated games with the same name.
    metadata = {}
    for game in ET.fromstring(fetch(MAME_XML)).findall('game'):
        setname = game.get('name')
        title = game.findtext('description') or ''
        if setname in native_paths:
            metadata.setdefault(normal(base(title)), []).append(
                (setname, title, game.findtext('manufacturer') or '', bool(game.get('cloneof'))))

    jobs = {}
    choices = {}
    for name in names:
        if name in REJECTED:
            choices[name] = []
            continue
        picks = []
        for repo, index in indexes:
            ranked = []
            for title, path in index.get(normal(base(name)), []):
                if '(cvs)' in name.lower() and '(cvs)' not in title.lower():
                    continue
                exact = normal(title) == normal(name)
                qualifier = normal(title[len(base(title)):]) == normal(name[len(base(name)):])
                rank = 3 if CURATED.get(name) == title else 2 if exact else 1 if qualifier else 0
                ranked.append((rank, title, path))
            if ranked:
                rank, title, path = sorted(ranked, key=lambda x: (-x[0], x[1]))[0]
                url = f'https://raw.githubusercontent.com/{repo}/master/{quote(path, safe="/")}'
                picks.append((rank, title, url, repo))
                jobs[url] = None
        if not picks or '(cvs)' in name.lower():
            lookup = normal(base(name))
            if lookup == normal('1000 Miglia - Great 1000 Miles Rally'):
                lookup = normal('Great 1000 Miles Rally')
            matches = metadata.get(lookup, [])
            if '(cvs)' in name.lower():
                matches = [m for m in matches if 'century' in m[2].lower()]
            if matches:
                setname, title, _, _ = sorted(matches, key=lambda m: (m[3], m[0]))[0]
                path = native_paths[setname]
                url = f'https://raw.githubusercontent.com/{REPOS[0]}/master/{quote(path, safe="/")}'
                picks.append((1, title, url, REPOS[0]))
                jobs[url] = None
        choices[name] = picks

    def read_image(url):
        raw = fetch(url)
        with Image.open(BytesIO(raw)) as image:
            image.load()
            return image.copy(), len(raw)

    failures = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        pending = {pool.submit(read_image, url): url for url in jobs}
        for future in as_completed(pending):
            url = pending[future]
            try:
                jobs[url] = future.result()
            except Exception as error:
                failures.append(dict(url=url, error=str(error)))

    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, picks in choices.items():
        available = [(rank, title, url, repo, jobs[url][0], jobs[url][1])
                     for rank, title, url, repo in picks if jobs[url]]
        if not available:
            continue
        rank, title, url, repo, image, size = max(
            available, key=lambda p: (p[0], p[4].width * p[4].height, p[5]))
        filename = normal(name) + '.webp'
        image.save(OUT / filename, 'WEBP', lossless=True, method=6)
        manifest[name] = dict(file=f'assets/workshop-marquees/{filename}', title=title,
                              source=url, repository=repo, width=image.width, height=image.height,
                              match='curated title' if rank == 3 else 'exact title' if rank == 2 else 'base title')

    def replace_card(match):
        card = match.group()
        attr = re.search(r'data-name="([^"]+)"', card)
        if 'data-platform="mister"' not in card or not attr:
            return card
        entry = manifest.get(html.unescape(attr[1]))
        image = entry['file'] if entry else 'assets/mister-placeholder.svg'
        return re.sub(r'(<div class="gallery-art"><img src=")[^"]+', lambda m: m[1] + image, card, count=1)

    source = re.sub(r'<article\b.*?</article>', replace_card, source, flags=re.S)
    PAGE.write_text(source, encoding='utf-8')
    report = dict(source_repositories=REPOS, selection='Title match first, then highest pixel count',
                  matches=manifest, missing=[n for n in names if n not in manifest], failures=failures)
    (ROOT / 'tools/mister-marquee-sources.json').write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Marquees: {len(manifest)}/{len(names)} matched; {len(failures)} download errors.')


if __name__ == '__main__':
    main()
