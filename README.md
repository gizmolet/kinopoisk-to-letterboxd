<p><img src="docs/banner.webp" alt="A dark film strip with two tiles: the Kinopoisk logo, an arrow and the Letterboxd logo" width="100%"></p>

<div align="center">

# Kinopoisk to Letterboxd

**Moves your film ratings from Kinopoisk to Letterboxd, with the dates.**

🇬🇧 **English** · 🇷🇺 [Русский](README.ru.md)

![Python 3.9 or later, no dependencies](https://img.shields.io/badge/Python%203.9%2B-no%20dependencies-ff5500?logo=python&logoColor=white)
![No password needed](https://img.shields.io/badge/password-not%20needed-1c2021)
![Your ratings stay on your computer](https://img.shields.io/badge/ratings-stay%20with%20you-ff5500)
[![MIT licence](https://img.shields.io/badge/licence-MIT-1c2021)](LICENSE)

</div>

## What it does

- **Saves everything.** All your ratings with titles and dates, in one file on your computer.
- **Makes tables.** Films and series in CSV and JSON, with directors, genres and IMDb IDs.
- **Prepares the import.** A file that Letterboxd reads. 7 out of 10 becomes 3.5 stars.
- **Checks the matches.** Letterboxd sometimes picks the wrong film and still marks it as found. The checker compares the title, the year and the director before you press the button.
- **Not only for Letterboxd.** The tables are yours: take them to any other service, a spreadsheet or your own project. Most films have an IMDb ID, which many services understand.
- **Asks for no password.** The collector works in your own browser, where you are already logged in. Only film numbers go out, to Wikidata, to look up English titles, directors and IMDb IDs.

## Install

You need a computer with Chrome or a similar browser, Python 3.9 or newer and a Letterboxd account.

**With Claude Code.** Add it once as a skill:

```sh
git clone https://github.com/gizmolet/kinopoisk-to-letterboxd \
  ~/.claude/skills/kinopoisk-to-letterboxd
```

Then open Claude Code in any folder and write: "move my Kinopoisk ratings to Letterboxd". It leads you step by step and checks the import itself.

**By hand.** Press the green **Code** button, then **Download ZIP**, and follow the steps below.

<details>
<summary><b>For the lazy</b>: a prompt for any other AI agent</summary>

```text
Move my film ratings from Kinopoisk to Letterboxd with
https://github.com/gizmolet/kinopoisk-to-letterboxd

1. Clone the repository. Read SKILL.md and README.md first.
   Tell me in two sentences what the scripts do.
2. Follow SKILL.md, one step at a time.
3. I log in to both sites myself. Do not ask me for passwords.
4. Check the matches before the import and show me the doubtful ones.
5. I press Import Titles myself: the import has no undo.
```

</details>

## Step by step

### 1. Save your ratings

1. Log in to [www.kinopoisk.ru](https://www.kinopoisk.ru) and open the home page.
2. Open the console: `Cmd+Option+J` on a Mac, `Ctrl+Shift+J` on Windows. Chrome may ask you to type `allow pasting` first.
3. Paste the whole text of [collect.js](collect.js) and press Enter.
4. Keep the tab open. The script reads 200 ratings at a time and pauses in between, so a thousand takes about five minutes. A few "error 400" messages on the way are normal.

`kinopoisk-ratings.json` appears in your downloads. This is the original, nothing changes it later.

If Kinopoisk asks for a check, reload the page, pass it and paste the script again. It goes on from the same place.

**Lost your account?** If the profile is public, open its page, `kinopoisk.ru/user/NUMBER/`, and run the script there.

### 2. Make the files

```sh
python3 convert.py ~/Downloads/kinopoisk-ratings.json
```

A folder called `kinopoisk-export` appears next to the original:

- **`ratings-all`, `ratings-films`, `ratings-series`**: All ratings in CSV and JSON, a copy to keep.
- **`letterboxd-films.csv`**: Films, ready for the import.
- **`letterboxd-series.csv`**: Series, which need a check first.

**Going somewhere else?** Stop here and take `ratings-all`. The column names are the same in CSV and JSON. Another service may want its own, so rename them to match.

Already have ratings on Letterboxd? Export them there in Settings → Data and add `--rated ratings.csv`. Those films stay out of the import.

### 3. Import the films

**The import has no undo**, so check first and press the button after.

1. Open [letterboxd.com/import](https://letterboxd.com/import/) and upload `letterboxd-films.csv`.
2. Wait for **Matching complete**. Do not press **Import Titles** yet.
3. Save the page from the browser menu as a complete web page.
4. Check it:

   ```sh
   python3 check_import.py "saved page.html" letterboxd-films.csv
   ```

5. Replace the wrong films on the page with the magnifier, or remove them with the cross. To see them, switch off **Hide successful matches**.
6. Press **Import Titles**. Import each file only once.

### 4. Import the series

Letterboxd is mostly about films and has only some series, mainly mini-series. For the others it picks random films with a similar title.

1. Upload `letterboxd-series.csv`, wait for **Matching complete** and save the page. **Do not press Import Titles.**
2. Make a clean file:

   ```sh
   python3 check_import.py "saved page.html" letterboxd-series.csv --series
   ```

3. Look through the list **CHECK BY EYE**. To add the right ones, run the same command with `--keep tt1234567,tt7654321`.
4. Upload `letterboxd-series-checked.csv` and press **Import Titles**.

## Good to know

- **Free import**: Letterboxd says that the import is usually for paid accounts. In December 2026 it is open to everyone.
- **Dates**: The diary shows the day you rated a film on Kinopoisk, not the day you watched it.
- **If it breaks**: The scripts read the pages of both sites. When a site changes its pages, they can stop working. [Tell me](https://github.com/gizmolet/kinopoisk-to-letterboxd/issues) if you see it.

## Thanks and licence

Titles, directors and IMDb IDs come from [Wikidata](https://www.wikidata.org). And thank you to Claude Opus 5.6, who wrote the code with me.

[MIT](LICENSE). A fan project, not an official product of Kinopoisk or Letterboxd; the names and logos belong to their owners.
