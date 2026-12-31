"""Show first-release and last-updated dates on every Workshop card and sort by first release.

tools/release-dates.json is the record. A card's "released" date is locked: once
stored it is never changed here, so updating a core cannot move its card.

  python tools/apply-release-dates.py                               apply dates and order
  python tools/apply-release-dates.py --updated ID [YYYY-MM-DD]     core updated (default: today)
  python tools/apply-release-dates.py --check                       verify only, exit 1 if out of step

ID is the catalogue id for a Pocket core (e.g. iremm72) or mister:<card title>.
A new card is added to the record from its data-release-date (or data-post-date).
"""
from datetime import date
from pathlib import Path
import html
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'workshop.html'
DATA = ROOT / 'tools/release-dates.json'
CARD = re.compile(r'<article\b[^>]*class="gallery-card".*?</article>', re.S)


def show(iso):
    d = date.fromisoformat(iso)
    return f'{d.day} {d:%b %Y}'


def card_id(card):
    if 'data-platform="pocket"' in card:
        return re.search(r'OpenFPGA_BAZSET/#([a-z0-9_]+)"', card)[1]
    platform = re.search(r'data-platform="([a-z]+)"', card)[1]
    return platform + ':' + html.unescape(re.search(r'data-name="([^"]*)"', card)[1])


def dated(card, entry):
    card = re.sub(r' data-(?:release|post)-date="[^"]*"', '', card)
    card = re.sub(r'<time\b[^>]*>.*?</time>', '', card, flags=re.S)
    card = re.sub(r'<span class="(?:date-unknown|collection-date)">.*?</span>', '', card, flags=re.S)
    card = card.replace('<article ', f'<article data-release-date="{entry["released"]}" ', 1)
    label = 'First released' if 'data-type="released"' in card else 'First preview'
    times = (f'<time datetime="{entry["released"]}">{label} · {show(entry["released"])}</time>'
             f'<time datetime="{entry["updated"]}">Last updated · {show(entry["updated"])}</time>')
    if '<div class="gallery-meta">' in card:
        return card.replace('<div class="gallery-meta">', '<div class="gallery-meta">' + times, 1)
    return card.replace('</h3>', f'</h3><div class="gallery-meta">{times}</div>', 1)


def main():
    args = sys.argv[1:]
    record = json.loads(DATA.read_text(encoding='utf-8'))
    dates = record['cards']
    if args[:1] == ['--updated']:
        when = args[2] if len(args) > 2 else date.today().isoformat()
        date.fromisoformat(when)
        if args[1] not in dates:
            raise SystemExit(f'No card recorded as {args[1]}')
        dates[args[1]]['updated'] = max(when, dates[args[1]]['updated'])
    raw = PAGE.read_bytes().decode('utf-8')
    cards = CARD.findall(raw)
    result = []
    for card in cards:
        ident = card_id(card)
        if ident not in dates:
            found = re.search(r'data-(?:release|post)-date="(\d{4}-\d\d-\d\d)"', card)
            if not found:
                raise SystemExit(f'New card {ident} needs data-release-date="YYYY-MM-DD"')
            dates[ident] = dict(released=found[1], updated=found[1])
        if dates[ident]['updated'] < dates[ident]['released']:
            raise SystemExit(f'{ident}: updated before released')
        name = html.unescape(re.search(r'data-name="([^"]*)"', card)[1]).lower()
        result.append((dates[ident]['released'], name, dated(card, dates[ident])))
    result.sort(key=lambda c: c[1])
    result.sort(key=lambda c: c[0], reverse=True)
    ordered = iter(c[2] for c in result)
    page = CARD.sub(lambda _: next(ordered), raw)
    text = json.dumps(record, ensure_ascii=False, indent=1) + '\n'
    if args[:1] == ['--check']:
        ok = page == raw and json.loads(text) == json.loads(DATA.read_text(encoding='utf-8'))
        print('Release dates OK' if ok else 'Out of step: run tools/apply-release-dates.py')
        raise SystemExit(0 if ok else 1)
    PAGE.write_bytes(page.encode('utf-8'))
    DATA.write_bytes(text.encode('utf-8'))
    print(f'{len(result)} cards dated and sorted by first release.')


if __name__ == '__main__':
    main()
