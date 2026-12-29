---
name: kinopoisk-to-letterboxd
description: Moves film ratings from Kinopoisk to Letterboxd. Saves the ratings from the user's browser, makes CSV and JSON tables for any other service, prepares the import files and checks that Letterboxd has not picked the wrong films. Use when someone asks to export Kinopoisk ratings, back them up, or move them to Letterboxd or elsewhere. Переносит оценки с Кинопоиска на Letterboxd.
---

# Kinopoisk to Letterboxd

Lead the person through the steps, one at a time. The details of each step are in `README.md` (in Russian: `README.ru.md`), the scripts are next to this file. Answer in the person's language.

## Rules

- Do not ask for passwords or codes and do not type them. The person logs in to both sites and passes the "are you a robot" checks.
- Only read `kinopoisk-ratings.json`. Everything new goes to the folder `kinopoisk-export` next to it.
- Do not shorten the pauses in `collect.js` and do not run it in several tabs.
- Do not send the ratings anywhere and do not put them into the folder of this repository.
- The person presses Import Titles, after the check. The import has no undo.

## Steps

1. **Collect.** The person logs in to www.kinopoisk.ru and opens the home page. If you have access to their browser, run `collect.js` on that page and watch `window.__kpExport` (`done`, `error`, `rows`, `total`). If not, ask them to paste `collect.js` into the console. Error 400 is common, the script tries again itself. If the site asks for a check, the person passes it and the script is started again: it goes on from the same place.
2. **Tables.** `python3 convert.py PATH/kinopoisk-ratings.json`. If there are ratings on Letterboxd already, ask for the export from there (Settings → Data) and add `--rated ratings.csv`. Compare the number of ratings with the profile and tell it to the person. If they need the data for something other than Letterboxd, stop here: give them `ratings-all`.
3. **Films.** The person uploads `letterboxd-films.csv` to letterboxd.com/import, waits for Matching complete and saves the complete page. Run `python3 check_import.py PAGE letterboxd-films.csv`. List the wrong and the doubtful ones: what was sent, what the site picked, why it does not fit. The person corrects them on the page and presses Import Titles.
4. **Series.** The same with `letterboxd-series.csv`, but this file is not imported, it is only for the check. Run `check_import.py PAGE letterboxd-series.csv --series`. Go through the list CHECK BY EYE: the match must be the series itself, not a film with the same title, a special, a pilot or a documentary about it. Add the right ones with `--keep`. Only `letterboxd-series-checked.csv` is imported.
5. **Result.** Say how many films and series have been moved, what was not found and where the copy of all ratings is.

If a script no longer finds ratings or import rows, the site has changed its page. Say so plainly and look at the markup before you change the script.
