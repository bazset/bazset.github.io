"""Rebuild locally reviewed MiSTer artwork from its recorded source URLs."""
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
entries = json.loads((ROOT / 'tools/mister-reviewed-art.json').read_text(encoding='utf-8'))
for entry in {e['file']: e for e in entries.values()}.values():
    request = Request(entry['source'], headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(request, timeout=30) as response:
        image = Image.open(BytesIO(response.read())).convert('RGB')
    image.thumbnail((1600, 1000), Image.Resampling.LANCZOS)
    path = ROOT / entry['file']
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, 'WEBP', quality=91, method=6)
print(f'Imported {len({e["file"] for e in entries.values()})} reviewed marquees')
