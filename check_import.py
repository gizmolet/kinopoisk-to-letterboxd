"""Finds films that Letterboxd matched wrongly, before you press Import Titles.

Usage: python3 check_import.py SAVED_PAGE.html letterboxd-films.csv
       python3 check_import.py SAVED_PAGE.html letterboxd-series.csv --series [--keep tt123,tt456]

When Letterboxd does not know an IMDb ID it takes a film with a similar title and still marks it as matched.
Title and year can both agree by accident, so the director decides.
With --series it also writes letterboxd-series-checked.csv: only the sure rows and those named in --keep.
"""
import argparse
import csv
import html
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path


def norm(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))
    return re.sub(r'[\W_]', '', s)


def same_person(a, b):
    last = [norm(x.split()[-1]) if x.split() else '' for x in (a, b)]
    return bool(all(last)) and SequenceMatcher(None, *last).ratio() >= 0.8      # Ursuliak / Ursulyak


def read_page(path):
    page = path.read_text(encoding='utf-8', errors='replace')
    for part in re.split(r'(?=<li class="import-film)', page)[1:]:
        data = re.search(r'data-json="([^"]*)"', part)
        if not data:
            continue
        name = re.search(r'data-item-name="([^"]*)"', part)
        name = html.unescape(name[1]) if name else ''
        found = re.match(r'(.*) \((\d{4})\)$', name)
        yield {'sent': json.loads(html.unescape(data[1])), 'found': name, 'title': found[1] if found else name,
               'year': int(found[2]) if found else None,
               'directors': [html.unescape(x) for x in re.findall(r'href="[^"]*/director/[^"]*"[^>]*>([^<]*)<', part)]}


def judge(row, mine, is_series):
    if not row['found']:
        return 'none'
    ours = [x for x in mine['Directors'].split(', ') if x]
    title = norm(row['title']) == norm(mine['Title'])
    gap = abs(row['year'] - int(mine['Year'])) if row['year'] and mine['Year'] else None
    if ours and row['directors']:
        if any(same_person(a, b) for a in ours for b in row['directors']):
            return 'ok' if gap == 0 or (gap == 1 and not is_series) else 'look'
        if not re.search('[а-яё]', mine['Directors'].lower()):
            return 'look' if title and gap == 0 and not is_series else 'wrong'
    if title and gap is not None and gap <= 1:
        return 'look' if is_series or not mine['imdbID'] else 'ok'
    return 'look' if gap is not None and gap <= 1 else 'wrong'


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('page', type=Path)
    cli.add_argument('csv', type=Path)
    cli.add_argument('--series', action='store_true')
    cli.add_argument('--keep', default='')
    args = cli.parse_args()
    with open(args.csv, encoding='utf-8') as f:
        mine = list(csv.DictReader(f))
    by_id = {r['imdbID']: r for r in mine if r['imdbID']}
    by_name = {(norm(r['Title']), r['Year']): r for r in mine}
    groups, unknown = {'ok': [], 'look': [], 'wrong': [], 'none': []}, 0
    for row in read_page(args.page):
        sent = row['sent']
        my = by_id.get(sent.get('imdbId') or '') or by_name.get((norm(sent.get('title') or ''), str(sent.get('year') or '')))
        if my:
            groups[judge(row, my, args.series)].append((row, my))
        else:
            unknown += 1
    done = sum(map(len, groups.values()))
    if not done:
        raise SystemExit('На странице нет строк из этого CSV. Сохрани страницу целиком, когда появится Matching complete.')
    for key, text in (('wrong', 'ЧУЖИЕ: замени через лупу или убери крестиком'), ('look', 'ПРОВЕРЬ ГЛАЗАМИ'), ('none', 'НЕ НАШЛИСЬ')):
        print(f'\n{text}: {len(groups[key])}')
        for row, my in groups[key]:
            got = f' -> {row["found"]}, {", ".join(row["directors"][:2]) or "режиссёр не указан"}' if row['found'] else ''
            print(f'  {my["imdbID"] or "без номера":11} {my["Title"]} ({my["Year"]}), {my["Directors"] or "режиссёр неизвестен"}{got}')
    print(f'\nПроверено строк: {done} из {len(mine)}, верных: {len(groups["ok"])}')
    if unknown or done != len(mine):
        print(f'ВНИМАНИЕ: страница и CSV не совпадают, лишних строк на странице: {unknown}')
    if args.series:
        keep = {x.strip() for x in args.keep.split(',') if x.strip()}
        good = [my for _, my in groups['ok']] + [my for k in ('look', 'wrong') for _, my in groups[k] if my['imdbID'] in keep]
        path = args.csv.with_name('letterboxd-series-checked.csv')
        with open(path, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, mine[0].keys())
            w.writeheader()
            w.writerows(good)
        print(f'Сохранено {len(good)} сериалов: {path}')


main()
