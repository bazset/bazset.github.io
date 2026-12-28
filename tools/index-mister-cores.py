"""Index public MiSTer MRA core references for Workshop date matching."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
import html
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = 'bazset/MiSTer_BAZSET'


def api(path):
    return subprocess.check_output(['gh', 'api', path])


def main():
    revision = api(f'repos/{REPO}/commits/main').decode()
    revision = json.loads(revision)['sha']
    tree = json.loads(api(f'repos/{REPO}/git/trees/{revision}?recursive=1'))
    if tree.get('truncated'):
        raise RuntimeError('Incomplete MiSTer repository tree')
    paths = [x['path'] for x in tree['tree'] if x['type'] == 'blob'
             and x['path'].startswith('_Arcade/_BAZSET/') and x['path'].endswith('.mra')]

    def read(path):
        url = f'https://raw.githubusercontent.com/{REPO}/{revision}/{quote(path, safe="/")}'
        with urlopen(url, timeout=35) as response:
            text = response.read().decode('utf-8-sig')
        def tag(name):
            match = re.search(rf'<{name}>([^<]+)</{name}>', text, re.I)
            return html.unescape(match[1].strip()) if match else ''
        return dict(name=Path(path).stem, path=path, rbf=tag('rbf'), setname=tag('setname'), source=url)

    with ThreadPoolExecutor(max_workers=12) as pool:
        entries = list(pool.map(read, sorted(paths)))
    result = dict(repository=REPO, revision=revision, entries=entries)
    (ROOT / 'tools/mister-game-definitions.json').write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Indexed {len(entries)} public MRA definitions.')


if __name__ == '__main__':
    main()
