'use strict';

/* ==================================================================
   Viva — topic list, algorithms and spoken-exam answers

   Uses the Markdown, table and flowchart code in summaries.js.
   Content and its format: backend/app/viva, docs/VIVA_GUIDE.md.
   ================================================================== */
const VV_KNOWN = 'viva-known';
// Set to true to let a tap on a citation open that page of the book.
const VV_OPEN_PAGES = false;

const vv = {
  list: null,
  loading: false,
  error: '',
  search: '',
  openId: null,
  cache: {},
  shown: new Set(), // question numbers open on this page
  only: 'all', // all | star | left
  target: 0, // question to scroll to once the page is drawn
};

/* ------------------------------------------------------------------
   Data
   ------------------------------------------------------------------ */
async function vvLoadList() {
  if (vv.list || vv.loading) return;
  vv.loading = true;
  vv.error = '';
  try {
    vv.list = await api('/api/viva');
  } catch (err) {
    vv.error = err.message;
  }
  vv.loading = false;
  if (state.view === 'viva') renderView();
}

async function vvLoadTopic(id) {
  if (vv.cache[id]) return;
  try {
    vv.cache[id] = await api(`/api/viva/${encodeURIComponent(id)}`);
  } catch (err) {
    vv.cache[id] = { error: err.message };
  }
  if (state.view === 'viva' && vv.openId === id) renderView();
}

const vvKnown = () => new Set(smStore(VV_KNOWN) || []);
const vvTopic = (id) => (vv.list || []).find((t) => t.id === id) || null;
const vvTotal = () => (vv.list || []).reduce((n, t) => n + t.questions.length, 0);

/* ------------------------------------------------------------------
   Navigation: #viva/<topic> and #viva/<topic>/<question>
   ------------------------------------------------------------------ */
const VV_HASH = /^#viva\/([a-z-]+)(?:\/(\d+))?$/;

function vvOpen(id, opts = {}) {
  if (vv.list && !vvTopic(id)) return;
  const wasOpen = vv.openId;
  if (!wasOpen && state.view === 'viva') vv.listTop = $('#viewRoot').scrollTop;
  if (wasOpen !== id) { vv.shown.clear(); vv.only = 'all'; }
  vv.openId = id;
  vv.target = opts.question || 0;
  if (vv.target) { vv.shown.add(vv.target); vv.only = 'all'; }
  if (!opts.fromHistory) {
    const url = `#viva/${id}${vv.target ? `/${vv.target}` : ''}`;
    try {
      if (wasOpen) window.history.replaceState({ viva: id }, '', url);
      else window.history.pushState({ viva: id }, '', url);
    } catch (_) { /* file:// or sandboxed */ }
  }
  if (state.view !== 'viva') setView('viva');
  else renderView();
  if (!vv.target) $('#viewRoot').scrollTop = 0;
  vvLoadTopic(id);
}

function vvClearHash() {
  if (!/^#viva\//.test(location.hash)) return;
  try { window.history.replaceState(null, '', location.pathname + location.search); } catch (_) {}
}

function vvClose(fromHistory = false) {
  if (!vv.openId) return;
  if (!fromHistory && window.history.state && window.history.state.viva) {
    window.history.back(); // popstate brings us back here
    return;
  }
  vv.openId = null;
  vvClearHash();
  if (state.view === 'viva') {
    renderView();
    $('#viewRoot').scrollTop = vv.listTop || 0; // back to the same place in the list
  }
}

/* Returns true when the back button was used up by this section. */
function vvHandlePop() {
  const m = location.hash.match(VV_HASH);
  if (m) {
    if (vv.openId !== m[1] || state.view !== 'viva') vvOpen(m[1], { fromHistory: true, question: Number(m[2] || 0) });
    return true;
  }
  if (vv.openId) { vvClose(true); return state.view === 'viva'; }
  return false;
}

function vvBoot() {
  const m = location.hash.match(VV_HASH);
  if (!m) return;
  vv.openId = m[1];
  vv.target = Number(m[2] || 0);
  if (vv.target) vv.shown.add(vv.target);
  state.view = 'viva';
}

function vvLeave() {
  vv.openId = null;
  vvClearHash();
}

/* ------------------------------------------------------------------
   Citations: {R 1031}  {R 1036, 1037}  {R 855-867}  {R 330; T 344}
   ------------------------------------------------------------------ */
function vvPdfPage(topic, book, page) {
  if (book === 'T') return page + topic.tintinalli_offset;
  const ch = topic.rosen.find((c) => page >= c.first && page <= c.last);
  return ch ? ch.pdf + page - ch.first : null;
}

function vvCiteParts(ref) {
  let book = '';
  return ref.split(/[,;]/).map((part) => {
    const m = part.trim().match(/^(?:([RT]) )?(\d+)(?:[-–](\d+))?$/);
    if (!m) return null;
    if (m[1]) book = m[1];
    return { book, from: Number(m[2]), to: Number(m[3] || m[2]) };
  }).filter(Boolean);
}

/* Called by smInline for every {R …} or {T …}. */
function vvCite(ref) {
  const topic = vv.cache[vv.openId];
  if (!topic || topic.error) return '';
  return vvCiteParts(ref).map((c) => {
    const name = c.book === 'R' ? 'Rosen' : 'Tintinalli';
    const label = `${c.book} ${c.from}${c.to !== c.from ? `–${c.to}` : ''}`;
    const pdf = vvPdfPage(topic, c.book, c.from);
    const bookId = topic.books[c.book];
    return VV_OPEN_PAGES && bookId && pdf
      ? `<button class="vv-cite ${c.book}" data-action="sm-page" data-book="${bookId}" data-page="${pdf}" title="Open ${name}, page ${c.from}" aria-label="Open ${name}, page ${c.from}">${label}</button>`
      : `<span class="vv-cite ${c.book}" title="${name}, page ${c.from}">${label}</span>`;
  }).join('');
}

/* The chapters and pages behind one answer, worked out from its citations. */
function vvSourcesHTML(topic, text) {
  const pages = { R: new Set(), T: new Set() };
  [...text.matchAll(/\{([RT] [^}]+)\}/g)].forEach((m) => vvCiteParts(m[1]).forEach((c) => {
    for (let p = c.from; p <= c.to; p += 1) pages[c.book].add(p);
  }));
  const ranges = (set) => {
    const out = [];
    [...set].sort((a, b) => a - b).forEach((p) => {
      const last = out[out.length - 1];
      if (last && p === last[1] + 1) last[1] = p;
      else out.push([p, p]);
    });
    return out.map(([a, b]) => (a === b ? `${a}` : `${a}–${b}`)).join(', ');
  };
  const rows = topic.rosen.map((c) => {
    const own = [...pages.R].filter((p) => p >= c.first && p <= c.last);
    return own.length ? `<li><b>Rosen</b>, chapter ${esc(c.id)}, ${esc(c.title)}: p. ${ranges(own)}</li>` : '';
  }).filter(Boolean);
  if (pages.T.size) rows.push(`<li><b>Tintinalli</b>: p. ${ranges(pages.T)}</li>`);
  const other = [];
  const updates = [...new Set([...text.matchAll(/\[U: ([^\]]+)\]/g)].map((m) => m[1]))];
  if (updates.length) other.push(`<li><b>Newer than the books</b>: ${updates.map(esc).join('; ')}</li>`);
  if (/\[Std\]/.test(text)) other.push('<li><b>Standard teaching</b>, not found in the two books: the points tagged Standard</li>');
  if (!rows.length && !other.length) return '';
  return `<footer class="vv-src">${icon('book')}<ul>${rows.join('')}${other.join('')}</ul></footer>`;
}

/* ------------------------------------------------------------------
   Topic list
   ------------------------------------------------------------------ */
function vvTopbarCopy() {
  const t = vv.openId && vvTopic(vv.openId);
  if (t) return { title: t.title, sub: t.questions.length ? `Viva · ${t.questions.length} question${t.questions.length === 1 ? '' : 's'}` : 'Viva · ED algorithm', back: { action: 'vv-back', label: 'All topics' } };
  return { title: 'Viva', sub: 'ED algorithms and spoken answers, each fact with its book page' };
}

const vvStar = (n) => (n ? `<span class="vv-star">${icon('flame')}${n > 1 ? 'Very important' : 'Important'}</span>` : '');

function vvListHTML() {
  const words = vv.search.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const known = vvKnown();
  if (words.length) {
    const has = (s) => words.every((w) => s.includes(w));
    const hits = vv.list.map((t) => {
      const whole = has(`${t.title} ${t.keywords}`.toLowerCase());
      const qs = t.questions.filter((q) => has(`${t.title} ${q.q} ${q.sheet.join(' ')} ${q.group}`.toLowerCase()));
      return { t, qs, whole };
    }).filter((h) => h.whole || h.qs.length);
    if (!hits.length) return `<div class="empty-list">${icon('search')}<div>No viva question matches “${esc(vv.search)}”.</div></div>`;
    return hits.map(({ t, qs }) => `<section class="vv-hits">
      <button class="vv-hit-topic" data-action="vv-open" data-id="${t.id}">${icon(t.icon)}<b>${esc(t.title)}</b><span>Open topic</span></button>
      ${qs.length ? `<ul>${qs.map((q) => `<li><button data-action="vv-open" data-id="${t.id}" data-q="${q.n}"><span>${esc(q.q)}</span>${vvStar(q.star)}${icon('right')}</button></li>`).join('')}</ul>` : ''}
    </section>`).join('');
  }
  const lead = vv.list.filter((t) => !t.questions.length);
  const rest = vv.list.filter((t) => t.questions.length);
  return `${lead.map((t) => `<button class="vv-lead" data-action="vv-open" data-id="${t.id}">
      <span class="vv-ic">${icon('diagram')}</span>
      <span class="vv-lead-copy"><em>Start here</em><b>${esc(t.title)}</b><span>${esc(t.blurb)}</span></span>${icon('right')}
    </button>`).join('')}
    <div class="vv-grid">${rest.map((t) => {
      const done = t.questions.filter((q) => known.has(`${t.id}/${q.n}`)).length;
      const stars = t.questions.filter((q) => q.star).length;
      return `<button class="vv-card" data-action="vv-open" data-id="${t.id}">
        <span class="vv-ic">${icon(t.icon)}</span>
        <span class="vv-card-copy">
          <b>${esc(t.title)}</b>
          <span>${esc(t.blurb)}</span>
          <span class="vv-card-meta">
            <span>${icon('diagram')}Algorithm</span>
            <span>${icon('stethoscope')}${t.questions.length} question${t.questions.length === 1 ? '' : 's'}</span>
            ${stars ? `<span class="hot">${icon('flame')}${stars} important</span>` : ''}
            ${done ? `<span class="ok">${icon('check')}${done} known</span>` : ''}
          </span>
        </span>
      </button>`;
    }).join('')}</div>`;
}

function vvHubHTML() {
  if (vv.error) {
    return `<section class="view sm-hub"><div class="empty-list">${icon('alert')}<div>Could not load the viva topics: ${esc(vv.error)}</div><button class="btn btn-sm" data-action="vv-retry">Try again</button></div></section>`;
  }
  if (!vv.list) {
    return `<section class="view sm-hub"><div class="sm-grid">${'<div class="sk-card"><div class="sk sk-line w45"></div><div class="sk sk-line w80"></div><div class="sk sk-line w60"></div></div>'.repeat(6)}</div></section>`;
  }
  return `<section class="view sm-hub">
    <div class="clean-bar">
      <label class="search clean-search">${icon('search')}<input id="vvSearch" type="search" placeholder="Search ${vvTotal()} viva questions…" value="${esc(vv.search)}" aria-label="Search viva questions"></label>
    </div>
    <div id="vvList">${vvListHTML()}</div>
  </section>`;
}

/* ------------------------------------------------------------------
   Topic page
   ------------------------------------------------------------------ */
function vvQuestionHTML(t, q, known) {
  const open = vv.shown.has(q.n);
  const isKnown = known.has(`${t.id}/${q.n}`);
  return `<article class="vv-q${open ? ' open' : ''}${isKnown ? ' known' : ''}" id="vv-q${q.n}" data-n="${q.n}">
    <h3 class="vv-q-head"><button data-action="vv-toggle" data-n="${q.n}" aria-expanded="${open}" aria-controls="vv-a${q.n}">
      <i>${isKnown ? icon('check') : q.n}</i><span>${smInline(q.q)}${vvStar(q.star)}</span>${icon('chevron')}
    </button></h3>
    <div class="vv-a" id="vv-a${q.n}">
      ${q.say ? `<div class="vv-say"><b>Say this first</b><p>${smInline(q.say)}</p></div>` : ''}
      ${smBodyHTML(q.body.split('\n'), t)}
      ${vvSourcesHTML(t, q.body)}
      <div class="vv-q-foot"><button class="btn btn-sm ${isKnown ? 'btn-soft' : ''}" data-action="vv-known" data-n="${q.n}" aria-pressed="${isKnown}">${icon('check')}${isKnown ? 'I know this' : 'Mark as known'}</button></div>
    </div>
  </article>`;
}

function vvTopicHTML(id) {
  const t = vv.cache[id];
  if (!t) {
    return `<section class="view sm-reader"><div class="sm-main"><div class="sk-card"><div class="sk sk-line w30"></div><div class="sk sk-line w80"></div></div><div class="sk-card"><div class="sk sk-block"></div><div class="sk sk-line w80"></div></div></div></section>`;
  }
  if (t.error) {
    return `<section class="view sm-reader"><div class="empty-list">${icon('alert')}<div>${esc(t.error)}</div><button class="btn btn-sm" data-action="vv-back">All topics</button></div></section>`;
  }
  sm.flows.clear();
  const known = vvKnown();
  const stars = t.questions.filter((q) => q.star).length;
  const knownHere = t.questions.filter((q) => known.has(`${t.id}/${q.n}`)).length;
  const show = t.questions.filter((q) => (vv.only === 'star' ? q.star : vv.only === 'left' ? !known.has(`${t.id}/${q.n}`) : true));
  const groups = [];
  show.forEach((q) => {
    if (!groups.length || groups[groups.length - 1].name !== q.group) groups.push({ name: q.group, qs: [] });
    groups[groups.length - 1].qs.push(q);
  });
  const secs = t.sections.map((s, i) => `<section class="sm-sheet" id="vv-s${i + 1}">
      <h2><i>${t.questions.length ? icon('diagram') : i + 1}</i><span>${smInline(s.title)}</span></h2>
      ${smBodyHTML(s.body.split('\n'), t)}
      ${vvSourcesHTML(t, s.body)}
    </section>`).join('');
  const tab = (key, label, n) => `<button data-action="vv-only" data-only="${key}" aria-pressed="${vv.only === key}" class="${vv.only === key ? 'on' : ''}">${label} <span>${n}</span></button>`;
  const allOpen = show.length && show.every((q) => vv.shown.has(q.n));
  const toc = `${t.sections.map((s, i) => `<button data-action="vv-jump" data-to="vv-s${i + 1}">${smInline(s.title)}</button>`).join('')}
    ${groups.map((g) => `${g.name ? `<strong>${esc(g.name)}</strong>` : ''}${g.qs.map((q) => `<button data-action="vv-goto" data-n="${q.n}" data-to="vv-q${q.n}">${q.n}. ${smInline(q.q)}</button>`).join('')}`).join('')}`;

  return `<section class="view sm-reader vv-page">
    <div class="sm-main">
      <header class="sm-head">
        <h1>${esc(t.title)}</h1>
        <p>${smInline(t.blurb)}</p>
        <p class="sm-legend">${VV_OPEN_PAGES ? 'Tap a page tag to open the book:' : 'Page tags show the source:'} <span class="vv-cite R">R</span> Rosen, <span class="vv-cite T">T</span> Tintinalli. <span class="sm-tag upd">Guideline, year</span> is newer than the books. <span class="sm-tag std">Standard</span> is common teaching that is not in them.</p>
      </header>
      <div class="sm-toc-mobile"><button class="sm-toc-toggle" data-action="sm-toc" aria-expanded="false">${icon('layers')}<span id="vvTocNow">On this page</span>${icon('chevron')}</button>
        <nav class="sm-toc-drop">${toc}</nav></div>
      ${secs}
      ${t.questions.length ? `<div class="vv-bar" id="vv-questions">
        <div class="vv-tabs" role="group" aria-label="Show questions">${tab('all', 'All', t.questions.length)}${stars ? tab('star', 'Important', stars) : ''}${knownHere || vv.only === 'left' ? tab('left', 'Still to learn', t.questions.length - knownHere) : ''}</div>
        <button class="btn btn-sm" data-action="vv-all">${icon(allOpen ? 'minimize' : 'maximize')}${allOpen ? 'Hide answers' : 'Show all answers'}</button>
      </div>` : ''}
      ${groups.map((g) => `<section class="vv-group">${g.name ? `<h2>${esc(g.name)}</h2>` : ''}${g.qs.map((q) => vvQuestionHTML(t, q, known)).join('')}</section>`).join('')}
      ${t.questions.length && !show.length ? `<div class="empty-list">${icon('check')}<div>You have marked every question here as known.</div></div>` : ''}
    </div>
    <aside class="sm-toc"><div>On this page</div><nav>${toc}</nav></aside>
  </section>`;
}

function vivaView() {
  if (!vv.list && !vv.loading && !vv.error) vvLoadList();
  if (!vv.openId) return vvHubHTML();
  if (!state.booting && !vv.cache[vv.openId]) vvLoadTopic(vv.openId);
  return vvTopicHTML(vv.openId);
}

/* Runs after the view is in the page. */
function vvWire() {
  smWire();
  if (vv.target && vv.cache[vv.openId]) {
    const el = $(`#vv-q${vv.target}`);
    vv.target = 0;
    if (el) requestAnimationFrame(() => el.scrollIntoView({ block: 'start' }));
  }
  vvSpy();
}

function vvSpy() {
  if (state.view !== 'viva' || !vv.openId) return;
  const root = $('#viewRoot');
  const marks = $$('.sm-sheet, .vv-q', root);
  if (!marks.length) return;
  const top = root.getBoundingClientRect().top + 130;
  let cur = null;
  marks.forEach((s) => { if (s.getBoundingClientRect().top <= top) cur = s; });
  $$('.sm-toc button, .sm-toc-drop button', root).forEach((b) => b.classList.toggle('on', Boolean(cur) && b.dataset.to === cur.id));
  const now = $('#vvTocNow');
  if (now) now.textContent = cur ? $('h2 span, .vv-q-head span', cur).firstChild.textContent : 'On this page';
}

/* Redraw without moving the page under the reader. */
function vvRedraw() {
  const root = $('#viewRoot');
  const top = root.scrollTop;
  renderView();
  root.scrollTop = top;
}

function vvSetOpen(n, open) {
  if (open) vv.shown.add(n);
  else vv.shown.delete(n);
  const el = $(`#vv-q${n}`);
  if (!el) return;
  el.classList.toggle('open', open);
  $('.vv-q-head button', el).setAttribute('aria-expanded', String(open));
}

/* ------------------------------------------------------------------
   Clicks (called from the main click handler)
   ------------------------------------------------------------------ */
function vvAction(a, el) {
  const n = Number(el.dataset.n || 0);
  if (a === 'vv-open') { vvOpen(el.dataset.id, { question: Number(el.dataset.q || 0) }); return true; }
  if (a === 'vv-back') { vvClose(); return true; }
  if (a === 'vv-retry') { vv.error = ''; vvLoadList(); return true; }
  if (a === 'vv-toggle') { vvSetOpen(n, !vv.shown.has(n)); return true; }
  if (a === 'vv-goto') { vvSetOpen(n, true); return smAction('sm-jump', el); }
  if (a === 'vv-jump') return smAction('sm-jump', el);
  if (a === 'vv-only') { vv.only = el.dataset.only; vvRedraw(); return true; }
  if (a === 'vv-all') {
    const shown = $$('.vv-q', $('#viewRoot')).map((q) => Number(q.dataset.n));
    const open = !shown.every((k) => vv.shown.has(k));
    shown.forEach((k) => (open ? vv.shown.add(k) : vv.shown.delete(k)));
    vvRedraw();
    return true;
  }
  if (a === 'vv-known') {
    const known = vvKnown();
    const key = `${vv.openId}/${n}`;
    if (known.has(key)) known.delete(key);
    else known.add(key);
    smStore(VV_KNOWN, [...known]);
    vvRedraw();
    return true;
  }
  return false;
}

let _vvSearchTimer = null;
document.addEventListener('input', (e) => {
  if (e.target.id !== 'vvSearch') return;
  vv.search = e.target.value;
  clearTimeout(_vvSearchTimer);
  _vvSearchTimer = setTimeout(() => { const l = $('#vvList'); if (l) l.innerHTML = vvListHTML(); }, 100);
});
let _vvSpyTick = false;
document.addEventListener('scroll', (e) => {
  if (e.target.id !== 'viewRoot' || _vvSpyTick) return;
  _vvSpyTick = true;
  requestAnimationFrame(() => { _vvSpyTick = false; vvSpy(); });
}, true);
