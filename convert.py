"""kinopoisk-ratings.json -> readable tables and import files for Letterboxd.

Usage: python3 convert.py kinopoisk-ratings.json [--rated ratings.csv]
  --rated  ratings.csv from your Letterboxd export: films already rated there are left out of the import.

The source file is only read. Results go to the folder kinopoisk-export next to it.
English titles, directors, genres and IMDb IDs come from Wikidata; only film numbers are sent there.
"""
import argparse
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

QUERY = '''SELECT ?kp ?f ?en ?mul ?title
 (GROUP_CONCAT(DISTINCT ?den; separator="; ") AS ?dir_en) (GROUP_CONCAT(DISTINCT ?dru; separator="; ") AS ?dir_ru)
 (GROUP_CONCAT(DISTINCT ?g; separator="; ") AS ?genres) (SAMPLE(?i) AS ?imdb)
 (GROUP_CONCAT(DISTINCT ?t; separator="; ") AS ?types) WHERE {
 VALUES ?kp { %s } ?f wdt:P2603 ?kp .
 OPTIONAL { ?f rdfs:label ?en FILTER(LANG(?en)="en") }
 OPTIONAL { ?f rdfs:label ?mul FILTER(LANG(?mul)="mul") }
 OPTIONAL { ?f wdt:P1476 ?title FILTER(LANG(?title)="en") }
 OPTIONAL { ?f wdt:P57 ?d . OPTIONAL { ?d rdfs:label ?l1 FILTER(LANG(?l1)="en") } OPTIONAL { ?d rdfs:label ?l2 FILTER(LANG(?l2)="mul") }
   OPTIONAL { ?d rdfs:label ?dru FILTER(LANG(?dru)="ru") } BIND(COALESCE(?l1,?l2) AS ?den) }
 OPTIONAL { ?f wdt:P136 ?gg . ?gg rdfs:label ?g FILTER(LANG(?g)="ru") }
 OPTIONAL { ?f wdt:P31 ?tt . ?tt rdfs:label ?t FILTER(LANG(?t)="ru") }
 OPTIONAL { ?f wdt:P345 ?i } } GROUP BY ?kp ?f ?en ?mul ?title'''
GENRES = [('мультфильм', r'мульт|анимац|аниме|манга'), ('документальный', r'документ'), ('драма', r'(?<!мело)драм|трагед'),
 ('комедия', r'комед|комич|пародия|ситком|мокьюмент|сатир|чёрный юмор|юморист'), ('триллер', r'триллер|саспенс'),
 ('боевик', r'боевик|экшен|экшн|боевых искусств|кунгфу|боевая|супергеро'), ('криминал', r'кримин|гангстер|ограблен|преступлен'),
 ('фантастика', r'научно-фантаст|научная фант|кинофантастика|фантастика|киберпанк|антиутоп|апокалип|космическ|путешествиях во времени'),
 ('фэнтези', r'фэнтези|сказка'), ('приключения', r'приключ|пират|сокровищ'), ('детектив', r'детектив|фильм-тайна|о загадке'),
 ('ужасы', r'ужас|хоррор|слэшер|сплэттер|зомби|вампир|привидени'), ('мелодрама', r'романтич|мелодрам'), ('биография', r'биограф'),
 ('история', r'историч|пеплум|костюмир'), ('военный', r'военн'), ('вестерн', r'вестерн'), ('мюзикл', r'мюзикл|музыкальн'),
 ('семейный', r'семейн|детск'), ('спорт', r'спорт|боксе|футбол'), ('нуар', r'нуар'), ('короткометражка', r'короткометраж')]
HEAD = {'title_ru': 'Название (рус)', 'title_en': 'Название (англ)', 'title_original': 'Оригинальное название', 'year': 'Год',
 'type': 'Тип', 'director_ru': 'Режиссёр (рус)', 'director_en': 'Режиссёр (англ)', 'genre': 'Жанр', 'rating_10': 'Оценка из 10',
 'rating_5': 'Оценка из 5', 'rated_at': 'Дата оценки', 'kinopoisk_id': 'ID Кинопоиска', 'imdb_id': 'ID IMDb'}
LETTERBOXD = ['imdbID', 'Title', 'Year', 'Directors', 'Rating', 'WatchedDate']


def ask_wikidata(ids):
    data = urllib.parse.urlencode({'query': QUERY % ' '.join(f'"{i}"' for i in ids)}).encode()
    req = urllib.request.Request('https://query.wikidata.org/sparql', data=data, headers={
        'Accept': 'application/sparql-results+json', 'User-Agent': 'kinopoisk-to-letterboxd/1.0'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)['results']['bindings']
        except Exception as e:
            print(f'  Wikidata: {e}, пробую ещё раз')
            time.sleep(5 * (attempt + 1))
    sys.exit('Wikidata не отвечает. Запусти ещё раз позже: уже полученное сохранено.')


def look_up(ids, cache_path):
    cache = json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    todo = [i for i in ids if i not in cache]
    for n in range(0, len(todo), 100):
        part = todo[n:n + 100]
        answer = ask_wikidata(part)
        cache.update({i: [] for i in part})
        for r in answer:
            cache[r['kp']['value']].append({k: v['value'] for k, v in r.items() if k != 'kp'})
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding='utf-8')
        print(f'  Wikidata: {n + len(part)} из {len(todo)}')
        time.sleep(1)
    return cache


def genres(e):
    count = Counter(name for g in e.get('genres', '').split('; ') for name, rx in GENRES if re.search(rx, g.lower()))
    first = [name for name, rx in GENRES if name in ('мультфильм', 'документальный', 'короткометражка')
             and re.search(rx, e.get('types', '').lower())]
    return ', '.join((first + [g for g, _ in count.most_common() if g not in first])[:4])


def people(names):
    return ', '.join([x for x in names.split('; ') if x][:5])


def record(r, wiki):
    m = re.match(r'(.*) \(([^()]*?)((?:18|19|20)\d\d)([^()]*)\)$', r['name'])
    title, kind, year = (m[1], m[2], int(m[3])) if m else (r['name'], '', None)
    d = re.match(r'(\d\d)\.(\d\d)\.(\d{4})', r['date'])
    e = (wiki.get(r['id']) or [{}])[0]
    latin = '' if re.search('[а-яё]', title.lower()) else title
    return {'title_ru': title, 'title_en': e.get('en') or e.get('mul') or e.get('title') or r['original'] or latin,
            'title_original': r['original'] or title, 'year': year, 'type': 'сериал' if 'сериал' in kind else 'фильм',
            'director_ru': people(e.get('dir_ru', '')), 'director_en': people(e.get('dir_en', '')), 'genre': genres(e),
            'rating_10': r['vote'], 'rating_5': r['vote'] / 2, 'rated_at': f'{d[3]}-{d[2]}-{d[1]}' if d else '',
            'kinopoisk_id': int(r['id']), 'imdb_id': e.get('imdb', '')}


def norm(s):
    return re.sub(r'[\W_]', '', s.lower())


def write_letterboxd(path, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:      # no BOM: it would spoil the first column name
        w = csv.DictWriter(f, LETTERBOXD)
        w.writeheader()
        for r in rows:
            w.writerow({'imdbID': r['imdb_id'], 'Title': r['title_en'] or r['title_original'], 'Year': r['year'],
                        'Directors': r['director_en'] or r['director_ru'], 'Rating': f'{r["rating_5"]:g}', 'WatchedDate': r['rated_at']})
    size = path.stat().st_size
    print(f'  {path.name}: {len(rows)}' + ('  ВНИМАНИЕ: больше 1 МБ, Letterboxd не примет, раздели файл' if size > 1_000_000 else ''))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('source', type=Path)
    cli.add_argument('--rated', type=Path)
    args = cli.parse_args()
    raw = json.loads(args.source.read_text(encoding='utf-8'))['rows']
    out = args.source.resolve().parent / 'kinopoisk-export'
    out.mkdir(exist_ok=True)
    print(f'Оценок в файле: {len(raw)}')
    wiki = look_up(list(dict.fromkeys(r['id'] for r in raw)), out / 'wikidata.json')
    rows = [record(r, wiki) for r in raw]
    films, series = [r for r in rows if r['type'] == 'фильм'], [r for r in rows if r['type'] == 'сериал']

    print('Таблицы:')
    for name, part in (('all', rows), ('films', films), ('series', series)):
        with open(out / f'ratings-{name}.csv', 'w', encoding='utf-8-sig', newline='') as f:      # BOM: Excel needs it for Cyrillic
            w = csv.DictWriter(f, HEAD)
            w.writerow(HEAD)
            w.writerows(part)
        (out / f'ratings-{name}.json').write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f'  ratings-{name}: {len(part)}')

    rated = set()
    if args.rated:
        with open(args.rated, encoding='utf-8') as f:
            rated = {(norm(r['Name']), int(r['Year'])) for r in csv.DictReader(f) if r['Year']}
    fresh = lambda r: not any((norm(t), (r['year'] or 0) + d) in rated for t in (r['title_en'], r['title_original']) if t for d in (-1, 0, 1))
    oldest_first = lambda r: (r['rated_at'], r['kinopoisk_id'])
    first = {}                                                    # later seasons can share the ID of the first one
    for r in sorted(series, key=lambda r: r['year'] or 0):
        if r['imdb_id']:
            first.setdefault(r['imdb_id'], r)
    print('Для Letterboxd:')
    write_letterboxd(out / 'letterboxd-films.csv', sorted(filter(fresh, films), key=oldest_first))
    write_letterboxd(out / 'letterboxd-series.csv', sorted(filter(fresh, first.values()), key=oldest_first))
    if args.rated:
        print(f'  уже оценены на Letterboxd, пропущены: {sum(not fresh(r) for r in rows)}')

    lost = [r for r in films if not r['imdb_id']]
    print(f'Фильмы без номера IMDb: {len(lost)}. Letterboxd ищет их по названию, проверь руками:')
    for r in lost:
        print(f'  {r["title_en"] or r["title_ru"]} ({r["year"]}), {r["director_en"] or r["director_ru"] or "режиссёр неизвестен"}')
    print(f'Папка: {out}')


main()
