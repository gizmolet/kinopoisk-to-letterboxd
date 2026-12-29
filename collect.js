/* Saves your Kinopoisk ratings to kinopoisk-ratings.json.
   Run it in the browser console on www.kinopoisk.ru while you are logged in.
   It only reads the list of ratings, 200 films per page, with random pauses. Nothing is sent anywhere.
   If it stops, run it again in the same browser: it goes on from the last saved page. */
(async () => {
  const say = (...a) => console.log('%c[Kinopoisk]', 'color:#f60;font-weight:bold', ...a);
  const state = window.__kpExport = { done: false, error: null, rows: 0, total: null };
  const fail = text => { state.error = text; say(text); };
  const sleep = (from, to) => new Promise(r => setTimeout(r, (from + Math.random() * (to - from)) * 1000));
  const clean = s => (s || '').replace(/\u00a0/g, ' ').replace(/\s+/g, ' ').trim().normalize('NFC');

  if (location.hostname !== 'www.kinopoisk.ru') return fail('Open www.kinopoisk.ru and paste the script there.');
  const idOf = path => (path.match(/^\/user\/(\d+)(\/|$)/) || [])[1];
  const links = new Set([...document.querySelectorAll('a[href]')].map(a => idOf(a.pathname)).filter(Boolean));
  const user = idOf(location.pathname) || (location.pathname === '/' && links.size === 1 ? [...links][0] : null);
  if (!user) return fail('I cannot see a profile. Log in, open the home page www.kinopoisk.ru and paste the script again.');

  const parse = doc => {
    const items = [...doc.querySelectorAll('.profileFilmsList .item')];
    const text = (item, css) => {
      const el = item.querySelector(css);
      if (!el) return '';
      const copy = el.cloneNode(true);
      copy.querySelectorAll('script').forEach(s => s.remove());
      return clean(copy.textContent);
    };
    // Your own page keeps the ratings in inline scripts. On another profile those scripts hold the ratings
    // of whoever is logged in, so they are used only when the page shows no ratings as text.
    const shown = items.some(i => /^\d+$/.test(text(i, '.vote')));
    const inline = {};
    for (const s of doc.querySelectorAll('.profileFilmsList .item script'))
      for (const m of s.textContent.matchAll(/film:\s*(\d+),\s*rating:\s*'(\d+)'/g)) inline[m[1]] = m[2];
    const rows = items.map(i => {
      const href = i.querySelector('.nameRus a')?.getAttribute('href') || '';
      const id = (href.match(/\/(?:film|series)\/(\d+)/) || [])[1] || '';
      return { id, name: text(i, '.nameRus'), original: text(i, '.nameEng'), date: text(i, '.date'),
               vote: Number(shown ? text(i, '.vote') : inline[id]) || null };
    });
    const range = (doc.body?.textContent || '').match(/\d+—\d+ из (\d+)/);
    return { rows, total: range ? Number(range[1]) : rows.length, title: doc.title };
  };

  const key = 'kp-export-' + user;
  let saved = JSON.parse(localStorage.getItem(key) || 'null') || { page: 0, total: null, rows: [] };
  if (saved.page) say(`Going on: ${saved.rows.length} of ${saved.total} are already saved.`);
  else say('Starting. Keep the tab open, there are pauses between pages.');

  while (saved.total === null || saved.rows.length < saved.total) {
    let got = null;
    for (let attempt = 0; attempt < 8 && !got; attempt++) {
      if (saved.page || attempt) await sleep(attempt ? 30 : 10, attempt ? 60 : 30);
      try {
        const r = await fetch(`/user/${user}/votes/list/vs/vote/perpage/200/page/${saved.page + 1}/`, { credentials: 'include' });
        if (r.status === 403 || r.status === 429 || /captcha/i.test(r.url))
          return fail('Kinopoisk asks for a check. Reload the page, pass it yourself and paste the script again: it goes on from here.');
        if (r.ok) got = parse(new DOMParser().parseFromString(await r.text(), 'text/html'));
        else say(`Page ${saved.page + 1}: error ${r.status}, trying again. This happens often.`);
      } catch (e) { say(`Page ${saved.page + 1}: ${e.message}, trying again.`); }
    }
    if (!got) return fail('The page did not open eight times. Wait half an hour and paste the script again.');
    if (!got.rows.length) return fail(`Page ${saved.page + 1} has no ratings ("${got.title}"). Check that you are in your own account.`);
    if (saved.total !== null && saved.total !== got.total) {
      say('The number of ratings has changed, starting over.');
      saved = { page: 0, total: null, rows: [] };
      continue;
    }
    saved = { page: saved.page + 1, total: got.total, rows: saved.rows.concat(got.rows) };
    localStorage.setItem(key, JSON.stringify(saved));
    state.rows = saved.rows.length; state.total = saved.total;
    say(`${saved.rows.length} of ${saved.total}`);
  }

  const unique = new Set(saved.rows.map(r => r.id)).size;
  const broken = saved.rows.filter(r => !r.id || !r.vote).length;
  if (unique !== saved.total || broken) {
    localStorage.removeItem(key);
    return fail(`The numbers do not add up: ${unique} different films of ${saved.total}, ${broken} without a number or a rating. No file saved, run it again.`);
  }
  const file = { source: 'kinopoisk.ru', collected_at: new Date().toISOString(), total: saved.total, rows: saved.rows };
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(file, null, 1)], { type: 'application/json' }));
  a.download = 'kinopoisk-ratings.json';
  a.click();
  localStorage.removeItem(key);
  state.done = true;
  say(`Done: ${saved.total} ratings in kinopoisk-ratings.json, see your downloads.`);
})();
