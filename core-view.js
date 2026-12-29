/* In-site pages for every Workshop card.
   Pocket pages are read live from each core's README in bazset/OpenFPGA_BAZSET.
   MiSTer pages are read live from the game's MRA in bazset/MiSTer_BAZSET.
   Routes: #/pocket/<card id> and #/mister/<slug>. Nothing here needs editing for a new core. */
(() => {
  const POCKET = 'https://github.com/bazset/OpenFPGA_BAZSET';
  const POCKET_RAW = 'https://raw.githubusercontent.com/bazset/OpenFPGA_BAZSET/main/';
  const POCKET_SITE = 'https://bazset.github.io/OpenFPGA_BAZSET/';
  const MISTER = 'https://github.com/bazset/MiSTer_BAZSET';
  const MISTER_RAW = 'https://raw.githubusercontent.com/bazset/MiSTer_BAZSET/main/';
  const INSTALL = 'https://www.patreon.com/collection/2562106';
  const MANAGER = POCKET_SITE + 'pocket-manager/';
  const MANAGER_GUIDE = 'https://www.patreon.com/bazset/posts/analogue-pocket-178256047?collection=2562106';
  const main = document.querySelector('main.workshop');
  const pageTitle = document.title;
  const entries = new Map();
  const cache = new Map();
  let listScroll = 0;
  let ticket = 0;

  // ---------- helpers ----------
  const el = (tag, props = {}, ...kids) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? '' : v);
    }
    node.append(...kids.flat().filter(x => x !== null && x !== undefined && x !== false));
    return node;
  };
  const squash = s => (s || '').replace(/\s+/g, ' ').trim();
  const slug = s => s.normalize('NFKD').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const bare = s => slug(s.replace(/\([^)]*\)/g, '')).replace(/-/g, '');
  const grab = (url, type = 'text') => {
    if (!cache.has(url)) {
      const job = fetch(url).then(r => { if (!r.ok) throw new Error(`${r.status} ${url}`); return r[type](); });
      job.catch(() => cache.delete(url));
      cache.set(url, job);
    }
    return cache.get(url);
  };
  const script = src => {
    if (!cache.has(src)) cache.set(src, new Promise((done, fail) => {
      document.head.append(el('script', { src, onload: done, onerror: () => { cache.delete(src); fail(new Error(src)); } }));
    }));
    return cache.get(src);
  };

  // ---------- cards ----------
  for (const card of document.querySelectorAll('.gallery-card')) {
    const link = card.querySelector('.gallery-body > a');
    const title = card.querySelector('h3');
    if (!link || !title) continue;
    const pocket = card.dataset.platform === 'pocket';
    const id = pocket ? link.hash.slice(1) : slug(decodeURIComponent(link.pathname.split('/').pop()).replace(/\.mra$/i, ''));
    const route = `#/${card.dataset.platform}/${id}`;
    entries.set(route, {
      id, route, card, pocket, source: link.href,
      name: squash(title.textContent),
      desc: squash(card.querySelector('.gallery-body > p:not(.tag)')?.textContent),
      status: squash(card.querySelector('.tag')?.textContent),
      art: card.querySelector('.gallery-art img')?.getAttribute('src') || '',
      dates: [...card.querySelectorAll('time')].map(t => squash(t.textContent).split(' · ')),
      version: squash(card.querySelector('.gallery-meta > span')?.textContent)
    });
    title.replaceChildren(el('a', { href: route, class: 'card-open' }, ...title.childNodes));
    if (pocket && card.dataset.type === 'released') card.querySelector('.install-link')?.before(
      el('a', { class: 'install-link manager-link', href: MANAGER }, 'Easy install · Pocket Manager ↗'));
    link.replaceWith(el('span', { class: 'card-more', 'aria-hidden': 'true' }, 'Explore →'));
  }

  // The public catalogue lives on this same site and supplies folder names, genre and studio.
  const catalogue = () => grab(POCKET_SITE).then(text => {
    if (!cache.has('index')) {
      const doc = new DOMParser().parseFromString(text, 'text/html');
      const index = new Map();
      for (const card of doc.querySelectorAll('.game-card')) {
        const file = [...card.querySelectorAll('a[href]')].map(a => a.getAttribute('href').match(/\/main\/([^/]+)\//)).find(Boolean);
        index.set(card.id, {
          folder: file && file[1],
          studio: squash(card.querySelector('.eyebrow')?.textContent),
          genre: squash(card.querySelector('.card-genre')?.textContent),
          sets: squash(card.querySelector('.meta span')?.textContent)
        });
      }
      cache.set('index', index);
    }
    return cache.get('index');
  });

  // ---------- README -> sections ----------
  const GROUPS = [
    ['about', 'About'], ['shots', 'Screenshots'], ['games', 'Games'], ['controls', 'Controls'], ['setup', 'Setup'],
    ['tips', 'Tips'], ['trivia', 'Did you know?'], ['hardware', 'Hardware'], ['status', 'Known limits'],
    ['updates', 'Updates'], ['credits', 'Credits & source']
  ];
  const RULES = [
    ['skip', /^(at a glance|follow bazset)/i],
    ['trivia', /did you know/i],
    ['tips', /\btips\b/i],
    ['shots', /screenshot|gallery|artwork|gameplay (reference|&)|gameplay and/i],
    ['status', /known|limits|what is working|qualification|verification/i],
    ['updates', /^release|^\d|compatib|^(january|february|march|april|may|june|july|august|september|october|november|december)\b|^progress/i],
    ['credits', /developer|development|credits|licen[cs]e|library/i],
    ['controls', /controls|button mapping/i],
    ['hardware', /hardware|arcade board/i],
    ['games', /supported|games?$|\bgames\b|catalogue|rom sets/i],
    ['setup', /install|setup|rom builder|mra recipes|required|\.bin/i]
  ];
  const classify = title => (RULES.find(([, rx]) => rx.test(title)) || ['about'])[0];

  function resolve(folder, path) {
    const url = new URL(path, `https://x.invalid/${folder}/`);
    return url.host === 'x.invalid' ? url.pathname.slice(1) + url.hash : null;
  }

  function fixLinks(root, folder) {
    for (const img of root.querySelectorAll('img')) {
      const local = resolve(folder, img.getAttribute('src') || '');
      if (local) img.src = local.startsWith('docs/') ? POCKET_SITE + local.slice(5) : POCKET_RAW + local;
      img.loading = 'lazy';
      img.decoding = 'async';
      img.removeAttribute('height');
    }
    for (const a of root.querySelectorAll('a[href]')) {
      const href = a.getAttribute('href');
      if (href.startsWith('#')) { a.dataset.jump = href.slice(1); continue; }
      const local = resolve(folder, href);
      if (local !== null) {
        const clean = local.replace(/\/$/, '');
        if (/\.(zip|exe)$/i.test(clean)) a.href = `${POCKET}/raw/refs/heads/main/${clean}`;
        else {
          const other = !clean.includes('/') && entries.get(`#/pocket/${decodeURIComponent(clean).toLowerCase()}`);
          a.href = other ? other.route : `${POCKET}/${/\.[a-z0-9]+(#.*)?$/i.test(clean) ? 'blob' : 'tree'}/main/${clean}`;
        }
      } else {
        const inside = href.startsWith(POCKET_SITE + '#') && entries.get('#/pocket/' + href.split('#')[1]);
        if (inside) a.href = inside.route;
      }
      if (!a.getAttribute('href').startsWith('#')) { a.target = '_blank'; a.rel = 'noopener'; }
    }
  }

  const isAnchor = n => n.nodeType === 1 && !squash(n.textContent) && !n.querySelector('img') &&
    (n.matches('a[name],a[id]') || n.querySelector('a[name],a[id]'));

  function split(root) {
    const intro = [];
    const sections = [];
    let now = null;
    let parent = null;
    for (const node of [...root.childNodes]) {
      const main = node.nodeType === 1 && node.tagName === 'H2';
      // A few guides nest tips, games or setup as smaller headings under artwork or developer notes.
      let group = null;
      if (!main && node.nodeType === 1 && node.tagName === 'H3' && parent) {
        const kind = classify(squash(node.textContent).replace(/^[^\p{L}\p{N}]+/u, ''));
        const moves = parent.group === 'shots' ? !['about', 'shots', 'updates'].includes(kind) : parent.group === 'credits' && kind === 'setup';
        group = moves ? kind : now !== parent ? parent.group : null;
      }
      if (main || group) {
        const title = squash(node.textContent).replace(/^[^\p{L}\p{N}]+/u, '');
        const nodes = [];
        const from = now ? now.nodes : intro;
        while (from.length && (isAnchor(from.at(-1)) || (from.at(-1).nodeType === 3 && !squash(from.at(-1).textContent)))) nodes.unshift(from.pop());
        now = { title, group: group || classify(title), nodes };
        if (main) parent = now;
        sections.push(now);
      } else if (node.nodeType !== 8) (now ? now.nodes : intro).push(node);
    }
    return { intro, sections };
  }

  // Some guides keep whole sections inside a centred block or a fold-out.
  function flatten(root) {
    for (const h of [...root.querySelectorAll('h2')]) {
      if (/^\W*follow bazset/i.test(squash(h.textContent)) && h.parentElement !== root) { h.parentElement.remove(); continue; }
      while (h.isConnected && h.parentElement !== root) {
        const box = h.parentElement;
        if (box.tagName === 'DETAILS') box.querySelector(':scope > summary')?.remove();
        box.replaceWith(...box.childNodes);
      }
    }
  }

  async function guide(folder) {
    const [text] = await Promise.all([
      grab(`${POCKET_RAW}${folder}/README.md`),
      script('assets/vendor/marked.min.js'), script('assets/vendor/purify.min.js')
    ]);
    // Built in a separate document so images do not start loading before their addresses are fixed.
    const root = new DOMParser().parseFromString(DOMPurify.sanitize(marked.parse(text, { gfm: true }), {
      ADD_ATTR: ['name', 'align', 'target'], FORBID_TAGS: ['style', 'form', 'input', 'button', 'iframe'], FORBID_ATTR: ['style', 'class']
    }), 'text/html').body;
    flatten(root);
    fixLinks(root, folder);
    const downloads = {};
    for (const a of root.querySelectorAll('a[href]')) {
      if (/builder[^/]*\.(exe|zip)$/i.test(a.href)) downloads.exe ??= a.href;
      else if (/\.zip$/i.test(a.href)) downloads.zip ??= a.href;
    }
    // Badges and marquee links only make sense on GitHub.
    for (const img of root.querySelectorAll('img[src*="img.shields.io"]')) {
      const a = img.closest('a');
      if (a && a.children.length === 1 && !squash(a.textContent)) a.replaceChildren(img.alt || 'Open link');
      else img.remove();
    }
    return { ...split(root), downloads };
  }

  // ---------- screenshots ----------
  const shotName = s => squash(s).replace(/\s*[—–-]\s*(original )?arcade gameplay screenshot.*$/i, '').replace(/\s+arcade gameplay screenshot$/i, '');

  function takeShots(nodes) {
    const holder = el('div');
    holder.append(...nodes);
    const shots = [];
    for (const img of [...holder.querySelectorAll('img')]) {
      const cell = img.closest('td,th') || img.closest('p,div') || img;
      const alone = cell.querySelectorAll?.('img').length === 1;
      const label = alone && squash(cell.querySelector('b,strong,sub,em')?.textContent);
      const name = shotName(label || img.alt || '');
      const link = img.closest('a')?.href;
      shots.push({ src: img.src, name, link: link && !/\.(png|jpe?g|webp|gif)$/i.test(link) ? link : '' });
      if (alone && cell !== img && cell !== holder) cell.remove(); else (img.closest('a') || img).remove();
    }
    for (const row of holder.querySelectorAll('tr')) if (!squash(row.textContent)) row.remove();
    for (const box of [...holder.querySelectorAll('table,center,p,details')].reverse()) {
      const words = squash(box.tagName === 'DETAILS' ? box.textContent.replace(box.querySelector('summary')?.textContent || '', '') : box.textContent);
      if (!words) box.remove();
      else if (box.tagName === 'DETAILS') { box.querySelector('summary')?.remove(); box.replaceWith(...box.childNodes); }
    }
    return { shots, rest: holder };
  }

  function gallery(shots) {
    const seen = new Set();
    shots = shots.filter(s => !seen.has(s.src) && seen.add(s.src));
    const FIRST = 12;
    let open = shots.length <= FIRST + 3;
    const grid = el('div', { class: 'shot-grid' });
    const more = el('button', { type: 'button', class: 'outline cv-button', onclick: () => { open = true; draw(); } }, `Show all ${shots.length} screenshots`);
    const find = shots.length > FIRST && el('input', { type: 'search', class: 'cv-find', placeholder: `Find a game in ${shots.length} screenshots`, 'aria-label': 'Find a screenshot', oninput: () => draw() });
    const none = el('p', { class: 'cv-note', hidden: true }, 'No matching screenshots.');
    function draw() {
      const q = find ? find.value.trim().toLowerCase() : '';
      const hits = shots.filter(s => s.name.toLowerCase().includes(q));
      const list = q || open ? hits : hits.slice(0, FIRST);
      grid.replaceChildren(...list.map((s, i) => el('button', { type: 'button', class: 'shot', onclick: () => lightbox(list, i) },
        el('span', { class: 'shot-frame' }, el('img', { src: s.src, alt: '', loading: 'lazy', decoding: 'async' })), el('span', { class: 'shot-name' }, s.name || 'Artwork'))));
      more.hidden = open || Boolean(q);
      none.hidden = list.length > 0;
    }
    draw();
    return [find, grid, none, more];
  }

  function lightbox(list, at) {
    const img = el('img', { alt: '' });
    const text = el('p');
    const step = n => { at = (at + n + list.length) % list.length; show(); };
    const box = el('dialog', { class: 'lightbox', 'aria-label': 'Screenshot viewer', onclose: () => box.remove(), onclick: e => { if (e.target === box) box.close(); } },
      el('button', { type: 'button', class: 'lb-close', 'aria-label': 'Close', onclick: () => box.close() }, '×'), img,
      el('div', { class: 'lb-bar' },
        list.length > 1 && el('button', { type: 'button', 'aria-label': 'Previous', onclick: () => step(-1) }, '←'), text,
        list.length > 1 && el('button', { type: 'button', 'aria-label': 'Next', onclick: () => step(1) }, '→')));
    box.addEventListener('keydown', e => { if (list.length > 1 && e.key === 'ArrowLeft') step(-1); if (list.length > 1 && e.key === 'ArrowRight') step(1); });
    function show() {
      const s = list[at];
      img.src = s.src; img.alt = s.name;
      text.replaceChildren(s.name, list.length > 1 ? el('small', {}, ` ${at + 1} / ${list.length}`) : '',
        s.link ? el('a', { href: s.link, target: '_blank', rel: 'noopener' }, ' Source ↗') : '');
    }
    show();
    document.body.append(box);
    box.showModal();
  }

  // ---------- page parts ----------
  const fact = (label, value) => value && el('div', { class: 'cv-fact' }, el('dt', {}, label), el('dd', {}, value));
  const button = (href, text, kind = 'outline', extra = {}) => href && el('a', { class: `${kind} cv-button`, href, target: '_blank', rel: 'noopener', ...extra }, text);
  const panel = (key, title, ...body) => el('section', { class: 'cv-panel', id: `cv-${key}`, 'data-title': title, tabindex: '-1' }, el('h2', {}, title), ...body);

  function polish(root) {
    for (const table of [...root.querySelectorAll('table')]) {
      const pictures = table.querySelector('img');
      if (pictures && !table.querySelector('th')) { table.classList.add('cv-pictures'); continue; }
      const rows = table.querySelectorAll('tbody tr').length;
      const wrap = el('div', { class: 'cv-table', tabindex: '0' });
      table.replaceWith(wrap);
      wrap.append(table);
      if (rows > 15) {
        wrap.classList.add('is-long');
        wrap.before(el('input', { type: 'search', class: 'cv-find', placeholder: `Filter ${rows} rows`, 'aria-label': 'Filter table', oninput: e => {
          const q = e.target.value.trim().toLowerCase();
          for (const row of table.querySelectorAll('tbody tr')) row.hidden = !row.textContent.toLowerCase().includes(q);
        } }));
      }
    }
    for (const img of root.querySelectorAll('.cv-panel :not(.shot-frame) > img')) {
      if (img.closest('a')) continue;
      img.classList.add('cv-zoom');
      img.addEventListener('click', () => lightbox([{ src: img.src, name: img.alt }], 0));
    }
  }

  function groupPanels(sections, only) {
    const out = [];
    for (const [key, title] of GROUPS) {
      const parts = sections.filter(s => s.group === key);
      if (!parts.length || (only && !only.includes(key))) continue;
      const body = [];
      if (key === 'shots') {
        const shots = [];
        const notes = [];
        for (const part of parts) {
          const taken = takeShots(part.nodes);
          shots.push(...taken.shots);
          if (squash(taken.rest.textContent)) notes.push(taken.rest);
        }
        if (shots.length) body.push(...gallery(shots));
        body.push(...notes.map(n => (n.className = 'cv-note', n)));
      } else for (const part of parts) {
        const plain = parts.length === 1 || part === parts[0] && /^(welcome|did you know|(playing|play) tips)/i.test(part.title);
        const block = el('div', { class: 'cv-block' }, !plain && el('h3', {}, part.title), ...part.nodes);
        if (squash(block.textContent) || block.querySelector('img')) body.push(block);
      }
      if (body.length) out.push(panel(key, title, ...body));
    }
    return out;
  }

  // ---------- MiSTer ----------
  // MiSTer games with a single-game Pocket guide under a different name, then games inside a Pocket multicore.
  const SAME = { chasehq: 'chase_hq', asukaandasuka: 'asuka_and_asuka', millemiglia2: 'great_1000_miles_rally_2', galspaniciiquizversion: 'gals_panic_ii', galspaniciispecialedition: 'gals_panic_ii', brapboysspecial: 'b_rap_boys' };
  const WITHIN = [[/_EXPRO02(\/|$)/, 'fantasia'], [/Agress/, 'technos68k'], [/Buccaneers/, 'iremm75'], [/Wonder Boy|Choplifter|Yohko/, 'sega_system_1_2'], [/Galmedes|Earth Joker|Maze of Flott/, 'asuka_and_asuka']];

  function pocketTwin(entry) {
    const key = bare(entry.name);
    const twin = SAME[key] ? entries.get('#/pocket/' + SAME[key]) : [...entries.values()].find(e => e.pocket && bare(e.name) === key);
    if (twin) return { twin, same: true };
    const path = decodeURIComponent(entry.source);
    const inside = WITHIN.find(([rx]) => rx.test(path));
    return inside ? { twin: entries.get('#/pocket/' + inside[1]), same: false } : {};
  }

  function readMra(text) {
    const body = text.match(/<misterromdescription[\s\S]*<\/misterromdescription>/i)?.[0] || text;
    let doc = new DOMParser().parseFromString(body, 'text/xml');
    if (doc.querySelector('parsererror')) doc = new DOMParser().parseFromString(body, 'text/html');
    return doc;
  }

  function dipRows(doc) {
    const rows = [];
    for (const sw of doc.querySelectorAll('switches')) {
      const bytes = (sw.getAttribute('default') || '').split(',').map(b => parseInt(b, 16));
      const known = bytes.length && bytes.every(Number.isInteger);
      for (const dip of sw.querySelectorAll('dip')) {
        const bits = (dip.getAttribute('bits') || '').split(',').map(Number);
        const ids = (dip.getAttribute('ids') || '').split(',').map(squash).filter(Boolean);
        const name = squash(dip.getAttribute('name'));
        if (!name || !ids.length || /^(unused|unknown)$/i.test(name)) continue;
        let pick = -1;
        const lo = bits[0], hi = bits.at(-1);
        if (known && Number.isInteger(lo) && Number.isInteger(hi) && hi >= lo && hi < bytes.length * 8) {
          let value = 0;
          for (let b = lo; b <= hi; b++) value |= ((bytes[b >> 3] >> (b & 7)) & 1) << (b - lo);
          const values = dip.getAttribute('values');
          pick = values ? values.split(',').map(v => parseInt(v)).indexOf(value) : value;
        }
        rows.push(el('tr', {}, el('th', { scope: 'row' }, name), el('td', {}, el('span', { class: 'cv-chips' },
          ids.map((id, i) => el('span', { class: i === pick ? 'is-default' : '' }, id, i === pick && el('span', { class: 'cv-sr' }, ' (default)')))))));
      }
    }
    return rows;
  }

  // A multicore card links to a folder of MRAs instead of a single one.
  async function misterCollection(entry, view) {
    const folder = decodeURIComponent(new URL(entry.source).pathname.split('/tree/main/')[1]) + '/';
    const games = (await grab('tools/mister-game-definitions.json', 'json')).entries.filter(d => d.path.startsWith(folder));
    if (!games.length) throw new Error('No games listed for ' + folder);
    const { twin } = pocketTwin(entry);
    const rbf = games[0].rbf;
    view.facts.append(fact('Core', rbf), fact('Includes', `${games.length} sets`));
    view.actions.prepend(button(entry.source, 'Get the MRAs ↗', 'primary'), button(`${MISTER}/tree/main/_Arcade/cores`, 'Core files (RBF) ↗'));
    return [
      panel('about', 'About', el('p', {}, entry.desc), twin && el('p', {}, 'This multicore is also on Analogue Pocket: ', el('a', { href: twin.route }, twin.name + ' →'))),
      panel('games', 'Games', el('ul', {}, games.map(g => el('li', {}, el('a', { href: `${MISTER}/blob/main/${g.path.split('/').map(encodeURIComponent).join('/')}`, target: '_blank', rel: 'noopener' }, g.name))))),
      panel('setup', 'Setup', el('ol', {},
        el('li', {}, 'Put the MRA files you want in ', el('code', {}, '_Arcade'), ' on your MiSTer SD card.'),
        el('li', {}, 'Put the core file ', el('code', {}, rbf + '.rbf'), ' in ', el('code', {}, '_Arcade/cores'), '. The file name may end with a date.'),
        el('li', {}, 'Put your own ROM sets in ', el('code', {}, 'games/mame'), '.')),
        el('p', { class: 'cv-note' }, 'No game ROMs are provided. ', el('a', { href: INSTALL, target: '_blank', rel: 'noopener' }, 'Full install guides on Patreon ↗')))
    ];
  }

  async function misterPage(entry, view) {
    if (entry.source.includes('/tree/main/')) return misterCollection(entry, view);
    const path = decodeURIComponent(new URL(entry.source).pathname.split('/main/')[1]);
    const file = path.split('/').pop();
    const [text, defs] = await Promise.all([
      grab(MISTER_RAW + path.split('/').map(encodeURIComponent).join('/')),
      grab('tools/mister-game-definitions.json', 'json').catch(() => ({ entries: [] }))
    ]);
    const doc = readMra(text);
    const get = tag => squash(doc.querySelector(tag)?.textContent);
    const rbf = get('rbf');
    const { twin, same } = pocketTwin(entry);
    const zips = [...new Set([...doc.querySelectorAll('rom[zip]')].flatMap(r => r.getAttribute('zip').split('|')).map(squash).filter(Boolean))];

    view.facts.append(...[
      fact('Year', get('year')), fact('Maker', get('manufacturer')), fact('Genre', /^arcade$/i.test(get('category')) ? '' : get('category')),
      fact('Players', get('players')), fact('Screen', get('rotation').replace(/^./, c => c.toUpperCase())), fact('Region', get('region')),
      fact('Core', rbf), fact('MAME set', get('setname'))].filter(Boolean));
    const save = el('button', { type: 'button', class: 'primary cv-button', onclick: () => {
      const url = URL.createObjectURL(new Blob([text], { type: 'application/xml' }));
      el('a', { href: url, download: file }).click();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    } }, 'Download MRA');
    view.actions.prepend(save, button(`${MISTER}/tree/main/_Arcade/cores`, 'Core files (RBF) ↗'));

    const panels = [];
    const about = [];
    const notes = [get('about')].filter(Boolean);
    if (notes.length) about.push(...notes.map(n => el('p', {}, n)));
    if (twin) about.push(el('p', {}, same ? 'This game is also on Analogue Pocket: ' : 'This game is also part of a Pocket multicore: ', el('a', { href: twin.route }, twin.name + ' →')));

    const buttons = doc.querySelector('buttons');
    const names = (buttons?.getAttribute('names') || '').split(',').map(squash);
    const pads = (buttons?.getAttribute('default') || '').split(',').map(squash);
    const map = names.map((n, i) => [n, pads[i]]).filter(([n]) => n && n !== '-');
    if (map.length) panels.push(panel('controls', 'Controls',
      get('joystick') && el('p', {}, `Joystick: ${get('joystick')}`),
      el('table', {}, el('thead', {}, el('tr', {}, el('th', {}, 'Action'), el('th', {}, 'Default pad button'))),
        el('tbody', {}, map.map(([n, p]) => el('tr', {}, el('td', {}, n), el('td', {}, p ? el('kbd', {}, p) : 'Not set'))))),
      el('p', { class: 'cv-note' }, 'You can remap any of these in the MiSTer menu.')));
    const dips = dipRows(doc);
    if (dips.length) panels.push(panel('dips', 'Game settings', el('p', {}, 'DIP switch options from the game definition. Highlighted options are the defaults.'), el('table', { class: 'cv-dips' }, el('tbody', {}, dips))));

    panels.push(panel('setup', 'Setup', el('ol', {},
      el('li', {}, 'Put ', el('code', {}, file), ' in ', el('code', {}, '_Arcade'), ' on your MiSTer SD card.'),
      rbf && el('li', {}, 'Put the core file ', el('code', {}, rbf + '.rbf'), ' in ', el('code', {}, '_Arcade/cores'), '. The file name may end with a date.'),
      zips.length > 0 && el('li', {}, 'Put your own ROM set in ', el('code', {}, 'games/mame'), '. This game looks for: ', zips.flatMap((z, i) => [i ? ', ' : '', el('code', {}, z.split('/').pop())]), '.')),
      el('p', { class: 'cv-note' }, 'No game ROMs are provided. ', get('mameversion') && `Based on MAME ${get('mameversion').replace(/^0(\d{3})$/, '0.$1')}. `, el('a', { href: INSTALL, target: '_blank', rel: 'noopener' }, 'Full install guides on Patreon ↗'))));

    const mates = rbf ? defs.entries.filter(d => (d.rbf || '').toLowerCase() === rbf.toLowerCase()).map(d => entries.get('#/mister/' + slug(d.path.split('/').pop().replace(/\.mra$/i, '')))).filter(e => e && e !== entry) : [];
    if (mates.length) panels.push(panel('related', 'More on this core', el('div', { class: 'cv-related' }, mates.map(m => el('a', { href: m.route }, el('img', { src: m.art, alt: '', loading: 'lazy' }), el('span', {}, m.name))))));

    if (twin && same) {
      try {
        const folder = (await catalogue()).get(twin.id)?.folder;
        const extra = groupPanels((await guide(folder)).sections.filter(s => s.group !== 'about' || /^welcome/i.test(s.title)), ['about', 'shots', 'tips', 'trivia', 'hardware']);
        for (const p of extra) {
          p.querySelector('h2').after(el('p', { class: 'cv-note' }, 'From the Analogue Pocket guide for this game.'));
          if (p.id === 'cv-about') {
            p.querySelectorAll('table').forEach(t => t.remove());
            p.querySelectorAll('p').forEach(t => { if (/^compatibility dashboard/i.test(squash(t.textContent))) t.remove(); });
            about.unshift(...[...p.children].slice(1)); } else panels.splice(p.id === 'cv-shots' ? 0 : panels.length, 0, p);
        }
      } catch { /* the MiSTer details above still stand on their own */ }
    }
    if (about.length) panels.unshift(panel('about', 'About', ...about));
    return panels;
  }

  async function pocketPage(entry, view) {
    const info = (await catalogue()).get(entry.id);
    if (!info?.folder) throw new Error('Core not in catalogue');
    const github = `${POCKET}/tree/main/${info.folder}`;
    view.github.href = github;
    view.facts.append(...[fact('Original', info.studio), fact('Type', info.genre), fact('Includes', info.sets)].filter(Boolean));
    const { sections, downloads } = await guide(info.folder);
    view.actions.prepend(...[button(downloads.zip, 'Download core', 'primary'), button(downloads.exe, 'ROM Builder (Windows)')].filter(Boolean));
    const panels = groupPanels(sections);
    const twins = [...entries.values()].filter(e => !e.pocket && pocketTwin(e).twin === entry);
    if (twins.length) panels.push(panel('related', 'Also on MiSTer', el('div', { class: 'cv-related' }, twins.map(m => el('a', { href: m.route }, el('img', { src: m.art, alt: '', loading: 'lazy' }), el('span', {}, m.name))))));
    return panels;
  }

  // ---------- view ----------
  const host = el('section', { id: 'core-view', class: 'core-view', hidden: true, 'aria-live': 'off' });
  main.prepend(host);
  const listParts = [...main.children].filter(n => n !== host);
  let spy = null;

  function neighbours(entry) {
    const shown = [...document.querySelectorAll('.gallery-card:not([hidden])')].map(c => [...entries.values()].find(e => e.card === c)).filter(Boolean);
    const at = shown.indexOf(entry);
    return at < 0 ? [] : [shown[at - 1], shown[at + 1]];
  }

  // Released Pocket cores can all be installed with BAZSET Pocket Manager.
  const easyInstall = entry => el('section', { class: 'pm-panel', 'aria-labelledby': 'pm-title' },
    el('div', {},
      el('p', { class: 'eyebrow' }, 'THE EASY WAY'),
      el('h2', { id: 'pm-title' }, 'Install it with Pocket Manager'),
      el('p', {}, `The free BAZSET Pocket Manager for Windows puts ${entry.name} on your Pocket's SD card for you. It also converts your own game files and updates your BAZSET cores when new versions come out.`),
      el('ol', {},
        el('li', {}, 'Download Pocket Manager, extract it and run it on your PC.'),
        el('li', {}, 'Choose your Pocket SD card and the folder with your own MAME ROM ZIPs.'),
        el('li', {}, `Select ${entry.name} and click `, el('strong', {}, 'Install / update selected'), '.')),
      el('div', { class: 'cv-actions' }, button(MANAGER, 'Get Pocket Manager (free) ↗', 'primary'), button(MANAGER_GUIDE, 'How it works · Patreon ↗')),
      el('p', { class: 'cv-note' }, 'Game ROMs are not included. Back up your SD card first. Prefer to do it by hand? Use the core download above and the setup guide below.')),
    el('img', { src: 'assets/pocket-manager.webp', width: '1210', height: '790', loading: 'lazy', alt: 'Pocket Manager showing the BAZSET arcade collection and the Install / update selected button' }));

  async function open(entry) {
    const mine = ++ticket;
    spy?.disconnect();
    const [before, after] = neighbours(entry);
    const facts = el('dl', { class: 'cv-facts' }, ...entry.dates.map(([label, value]) => fact(label, value)), fact('Version', entry.version));
    const github = button(entry.source, 'View on GitHub ↗');
    const easy = entry.pocket && entry.card.dataset.type === 'released';
    const actions = el('div', { class: 'cv-actions' }, easy && el('a', { class: 'primary cv-button cv-easy', href: '#pm-title', 'data-jump': 'pm-title' }, 'Easy install with Pocket Manager ↓'), github, button(INSTALL, 'Install guides ↗'));
    const toc = el('nav', { class: 'cv-toc', 'aria-label': 'On this page' });
    const body = el('div', { class: 'cv-body' }, el('p', { class: 'cv-loading', role: 'status' }, 'Loading the full guide from GitHub…'));
    const heading = el('h1', { tabindex: '-1' }, entry.name);
    host.replaceChildren(
      el('div', { class: 'cv-bar' }, el('a', { href: '#updates', class: 'cv-back' }, '← All cores'),
        el('span', {}, before && el('a', { href: before.route, title: before.name }, '← Previous'), after && el('a', { href: after.route, title: after.name }, 'Next →'))),
      el('header', { class: 'cv-hero' },
        entry.art && el('div', { class: `cv-art${entry.pocket ? '' : ' is-mister'}` }, el('img', { src: entry.art, alt: `${entry.name} marquee` })),
        el('div', { class: 'cv-head' }, el('p', { class: 'tag' }, entry.status), heading, entry.desc && el('p', { class: 'cv-desc' }, entry.desc), actions, facts)),
      easy ? easyInstall(entry) : '',
      el('div', { class: 'cv-layout' }, toc, body));
    listParts.forEach(n => { n.hidden = true; });
    host.hidden = false;
    document.title = `${entry.name} — ${pageTitle}`;
    window.scrollTo({ top: 0, behavior: 'instant' });
    heading.focus({ preventScroll: true });

    let panels;
    try {
      panels = await (entry.pocket ? pocketPage : misterPage)(entry, { facts, actions, github });
    } catch (error) {
      console.warn('Core page:', error);
      if (mine !== ticket) return;
      body.replaceChildren(el('div', { class: 'cv-panel' }, el('h2', {}, 'The guide did not load'), el('p', {}, 'GitHub could not be reached just now. '),
        el('div', { class: 'cv-actions' }, el('button', { type: 'button', class: 'outline cv-button', onclick: () => open(entry) }, 'Try again'), button(github.href, 'Read it on GitHub ↗'))));
      return;
    }
    if (mine !== ticket) return;
    body.replaceChildren(...panels, el('div', { class: 'cv-end' }, button(github.href, 'View on GitHub ↗'), el('a', { href: '#updates', class: 'cv-back' }, '← All cores')));
    polish(body);
    const links = panels.map(p => el('a', { href: `#${p.id}`, 'data-jump': p.id }, p.dataset.title));
    toc.replaceChildren(...links);
    const mark = id => links.forEach(a => {
      const on = a.dataset.jump === id;
      a.toggleAttribute('aria-current', on);
      if (on && toc.scrollWidth > toc.clientWidth) toc.scrollTo({ left: a.offsetLeft - toc.offsetLeft - 20 });
    });
    if (panels[0]) mark(panels[0].id);
    spy = new IntersectionObserver(seen => { const hit = seen.find(s => s.isIntersecting); if (hit) mark(hit.target.id); }, { rootMargin: '-15% 0px -75% 0px' });
    panels.forEach(p => spy.observe(p));
  }

  // Links inside a guide scroll within the page and leave the address shareable.
  host.addEventListener('click', e => {
    const a = e.target.closest('a[data-jump]');
    if (!a) return;
    e.preventDefault();
    const id = decodeURIComponent(a.dataset.jump);
    const target = host.querySelector(`#${CSS.escape(id)}, #${CSS.escape('user-content-' + id)}, [name="${CSS.escape(id)}"]`);
    if (!target) return;
    for (let d = target.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
    target.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
    if (target.matches('.cv-panel')) target.focus({ preventScroll: true });
  });

  function route() {
    const entry = entries.get(decodeURIComponent(location.hash));
    if (entry) { open(entry); return; }
    if (location.hash.startsWith('#/')) history.replaceState(null, '', location.pathname + location.search);
    if (host.hidden) return;
    ticket++;
    host.hidden = true;
    host.replaceChildren();
    listParts.forEach(n => { n.hidden = false; });
    document.title = pageTitle;
    window.scrollTo({ top: listScroll, behavior: 'instant' });
    requestAnimationFrame(() => window.scrollTo({ top: listScroll, behavior: 'instant' }));
  }
  // Remember the list position before the browser reacts to the click.
  document.querySelector('.gallery-grid').addEventListener('click', e => { if (e.target.closest('.card-open')) listScroll = window.scrollY; }, true);
  history.scrollRestoration = 'manual';
  window.addEventListener('hashchange', route);
  route();
})();
