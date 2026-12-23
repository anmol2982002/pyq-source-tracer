'use strict';

/* ==================================================================
   Chapter Notes — list, reader and flowcharts

   A summary is Markdown plus a few blocks (see docs/SUMMARY_GUIDE.md):
   :::key  :::alert  :::tip  :::update  :::mnemonic  :::timeline
   :::numbers  :::proc  :::recall  :::flow
   ================================================================== */

const SM_LAST = 'sum-last';
const SM_DONE = 'sum-done';

const sm = {
  list: null, // chapters of the book, in order
  loading: false,
  error: '',
  search: '',
  openId: null,
  cache: {},
  flows: new Map(), // key -> parsed flowchart
  flowSeq: 0,
  observer: null,
};

const SM_SECTION_ICONS = {
  'Resuscitation and Analgesia': 'activity',
  'Signs, Symptoms, and Presentations': 'stethoscope',
  'General Concepts and System Injuries': 'shield',
  'Orthopedic Injuries': 'bone',
  'Soft Tissue Injuries': 'shield',
  'Head and Neck': 'eye',
  'Pulmonary System': 'wind',
  'Cardiac System': 'heart',
  'Vascular System': 'activity',
  'Gastrointestinal System': 'layers',
  'Genitourinary and Gynecologic Systems': 'droplet',
  'Neurological System': 'brain',
  'Behavioral Disorders': 'users',
  'Immunologic and Inflammatory': 'sparkles',
  'Hematology and Oncology': 'target',
  'Metabolism and Endocrinology': 'zap',
  'Infectious Diseases': 'bug',
  Environment: 'sun',
  Toxicology: 'droplet',
  'The Pediatric Patient': 'baby',
  'The Pregnant Patient': 'heart',
  'The Geriatric Patient': 'users',
  'Special Clinical Circumstances': 'compass',
  'Underserved Populations': 'users',
  'Online chapters': 'file',
};

/* ------------------------------------------------------------------
   Data
   ------------------------------------------------------------------ */
async function smLoadList() {
  if (sm.list || sm.loading) return;
  sm.loading = true;
  sm.error = '';
  try {
    sm.list = await api('/api/summaries');
  } catch (err) {
    sm.error = err.message;
  }
  sm.loading = false;
  if (state.view === 'summaries') renderView();
}

async function smLoadChapter(id) {
  if (sm.cache[id]) return;
  try {
    sm.cache[id] = await api(`/api/summaries/${encodeURIComponent(id)}`);
  } catch (err) {
    sm.cache[id] = { error: err.message };
  }
  if (state.view === 'summaries' && sm.openId === id) renderView();
}

function smStore(key, value) {
  try {
    if (value === undefined) return JSON.parse(localStorage.getItem(key) || 'null');
    localStorage.setItem(key, JSON.stringify(value));
  } catch (_) { /* private mode: progress is simply not kept */ }
  return null;
}
const smDone = () => new Set(smStore(SM_DONE) || []);
const smChapter = (id) => (sm.list || []).find((c) => c.id === id) || null;
const smReady = () => (sm.list || []).filter((c) => c.ready);
const smNum = (id) => (/^e/.test(id) ? id : `Chapter ${id}`);

/* Past questions are already traced to a book chapter, e.g. "3 - Shock". */
function smQuestionsFor(id) {
  if (sm._qv !== state.qVersion) {
    sm._qv = state.qVersion;
    sm._qmap = new Map();
    const rosen = state.books.filter((b) => /rosen/i.test(b.title)).map((b) => Number(b.id));
    state.questions.forEach((q) => {
      if (!rosen.includes(Number(q.top_book_id)) || q.top_match_type === 'not_found') return;
      const m = String(q.chapter_title || '').match(/^(e?\d+)\s*-/i);
      if (!m) return;
      if (!sm._qmap.has(m[1])) sm._qmap.set(m[1], []);
      sm._qmap.get(m[1]).push(q);
    });
  }
  return sm._qmap.get(id) || [];
}

/* ------------------------------------------------------------------
   Navigation
   ------------------------------------------------------------------ */
function smOpen(id, opts = {}) {
  const ch = smChapter(id);
  if (sm.list && (!ch || !ch.ready)) return;
  const wasOpen = sm.openId;
  if (!wasOpen && state.view === 'summaries') sm.listTop = $('#viewRoot').scrollTop;
  sm.openId = id;
  smStore(SM_LAST, id);
  if (!opts.fromHistory) {
    const url = `#summary/${id}`;
    try {
      if (wasOpen) window.history.replaceState({ summary: id }, '', url);
      else window.history.pushState({ summary: id }, '', url);
    } catch (_) { /* file:// or sandboxed */ }
  }
  if (state.view !== 'summaries') setView('summaries');
  else renderView();
  $('#viewRoot').scrollTop = 0;
  smLoadChapter(id);
}

function smClose(fromHistory = false) {
  if (!sm.openId) return;
  if (!fromHistory && window.history.state && window.history.state.summary) {
    window.history.back(); // popstate brings us back here
    return;
  }
  sm.openId = null;
  if (/^#summary\//.test(location.hash)) {
    try { window.history.replaceState(null, '', location.pathname + location.search); } catch (_) {}
  }
  if (state.view === 'summaries') {
    renderView();
    $('#viewRoot').scrollTop = sm.listTop || 0; // back to the same place in the list
  }
}

/* Returns true when the back button was used up by this section. */
function smHandlePop() {
  if ($('#flowOverlay')) { smCloseFlow(); return true; }
  const m = location.hash.match(/^#summary\/(e?\d+)$/);
  if (m) {
    if (sm.openId !== m[1] || state.view !== 'summaries') smOpen(m[1], { fromHistory: true });
    return true;
  }
  if (sm.openId) { smClose(true); return state.view === 'summaries'; }
  return false;
}

function smBoot() {
  const m = location.hash.match(/^#summary\/(e?\d+)$/);
  if (!m) return;
  sm.openId = m[1];
  state.view = 'summaries';
}

function smLeave() {
  sm.openId = null;
  if (/^#summary\//.test(location.hash)) {
    try { window.history.replaceState(null, '', location.pathname + location.search); } catch (_) {}
  }
}

/* ------------------------------------------------------------------
   Chapter list
   ------------------------------------------------------------------ */
function smTopbarCopy() {
  const ch = sm.openId && smChapter(sm.openId);
  if (ch) return { title: ch.title, sub: `${smNum(ch.id)} · ${ch.section}`, back: { action: 'sm-back', label: 'All chapters' } };
  return { title: 'Chapter Notes', sub: 'Rosen’s Emergency Medicine, 10th edition, chapter by chapter' };
}

function smCardHTML(c, done) {
  const qs = smQuestionsFor(c.id).length;
  return `<button class="sm-card${done.has(c.id) ? ' done' : ''}" data-action="sm-open" data-id="${esc(c.id)}">
    <span class="sm-card-num">${esc(c.id)}</span>
    <span class="sm-card-copy">
      <span class="sm-card-title">${esc(c.title)}</span>
      <span class="sm-card-blurb">${esc(c.blurb)}</span>
      <span class="sm-card-meta">
        <span>${icon('clock')}${c.minutes} min</span>
        ${qs ? `<span>${icon('grid')}${qs} past question${qs === 1 ? '' : 's'}</span>` : ''}
        ${done.has(c.id) ? `<span class="ok">${icon('check')}Read</span>` : ''}
      </span>
    </span>
  </button>`;
}

function smListHTML() {
  const done = smDone();
  const term = sm.search.trim().toLowerCase();
  const hit = (c) => !term || [c.id, `chapter ${c.id}`, c.title, c.section, c.blurb, c.keywords, ...(c.headings || [])]
    .join(' ').toLowerCase().includes(term);

  const sections = [];
  sm.list.forEach((c) => {
    let s = sections[sections.length - 1];
    if (!s || s.name !== c.section || s.part !== c.part) {
      s = { name: c.section, part: c.part, ready: [], later: [] };
      sections.push(s);
    }
    if (hit(c)) (c.ready ? s.ready : s.later).push(c);
  });

  const written = sections.filter((s) => s.ready.length);
  const later = sections.filter((s) => s.later.length);
  if (!written.length && !later.length) {
    return `<div class="empty-list">${icon('search')}<div>No chapter matches “${esc(sm.search)}”.</div></div>`;
  }

  const last = !term && smStore(SM_LAST);
  const resume = last && smChapter(last);
  const resumeHTML = resume && resume.ready && !done.has(last)
    ? `<button class="sm-resume" data-action="sm-open" data-id="${esc(last)}">${icon('bookOpen')}<span><b>Continue reading</b>${esc(smNum(last))}: ${esc(resume.title)}</span>${icon('right')}</button>`
    : '';

  const writtenHTML = written.map((s) => `
    <section class="sm-section">
      <header class="sm-section-head">
        <span class="unit-ic">${icon(SM_SECTION_ICONS[s.name] || 'book')}</span>
        <div><h2>${esc(s.name)}</h2><p>${esc(s.part)}</p></div>
      </header>
      <div class="sm-grid">${s.ready.map((c) => smCardHTML(c, done)).join('')}</div>
    </section>`).join('');

  const parts = [...new Set(later.map((s) => s.part))];
  const total = later.reduce((n, s) => n + s.later.length, 0);
  const laterHTML = !later.length ? '' : `
    <section class="sm-later">
      <h2>Not written yet <span>${total} chapter${total === 1 ? '' : 's'}</span></h2>
      ${parts.map((p) => {
        const secs = later.filter((s) => s.part === p);
        const n = secs.reduce((k, s) => k + s.later.length, 0);
        return `<details${term ? ' open' : ''}><summary><span>${esc(p)}</span><em>${n}</em>${icon('chevron')}</summary>
          <div class="sm-later-body">${secs.map((s) => `<div><h3>${icon(SM_SECTION_ICONS[s.name] || 'book')}${esc(s.name)}</h3><ul>${s.later.map((c) => `<li><b>${esc(c.id)}</b>${esc(c.title)}</li>`).join('')}</ul></div>`).join('')}</div>
        </details>`;
      }).join('')}
    </section>`;

  return resumeHTML + writtenHTML + laterHTML;
}

function smHubHTML() {
  if (sm.error) {
    return `<section class="view sm-hub"><div class="empty-list">${icon('alert')}<div>Could not load the chapters: ${esc(sm.error)}</div><button class="btn btn-sm" data-action="sm-retry">Try again</button></div></section>`;
  }
  if (!sm.list) {
    return `<section class="view sm-hub"><div class="sm-grid">${'<div class="sk-card"><div class="sk sk-line w45"></div><div class="sk sk-line w80"></div><div class="sk sk-line w60"></div></div>'.repeat(6)}</div></section>`;
  }
  return `<section class="view sm-hub">
    <div class="clean-bar">
      <label class="search clean-search">${icon('search')}<input id="smSearch" type="search" placeholder="Search chapters, topics or drugs…" value="${esc(sm.search)}" aria-label="Search chapter notes"></label>
      <span class="clean-count"><b>${smReady().length}</b> of ${sm.list.length} written</span>
    </div>
    <div id="smList">${smListHTML()}</div>
  </section>`;
}

/* ------------------------------------------------------------------
   Markdown and blocks
   ------------------------------------------------------------------ */
function smInline(raw) {
  return esc(raw)
    .replace(/\[Std\]/g, '<span class="sm-tag std" title="Standard teaching, not from Rosen">Standard</span>')
    .replace(/\[U: ([^\]]+)\]/g, '<span class="sm-tag upd" title="Newer guideline or trial that updates Rosen">$1</span>')
    .replace(/\{([RT] [^}]+)\}/g, (_, ref) => vvCite(ref))
    .replace(/\[\[(e?\d+)\]\]/g, (_, id) => {
      const c = smChapter(id);
      return c && c.ready
        ? `<button class="sm-xref" data-action="sm-open" data-id="${id}">${smNum(id)}</button>`
        : smNum(id);
    })
    .replace(/\[([^\]]+)\]\((https:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/==(.+?)==/g, '<mark>$1</mark>')
    .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?!\w)/g, '$1<em>$2</em>')
    .replace(/&lt;br&gt;/g, '<br>');
}

function smPageChip(ref, ch) {
  const label = `p. ${esc(ref.replace('-', '–'))}`;
  const first = parseInt(ref, 10);
  if (ch.book_id && ch.first_page && first) {
    const pdf = ch.pdf_start + (first - ch.first_page);
    return `<button class="sm-page" data-action="sm-page" data-book="${ch.book_id}" data-page="${pdf}" title="Open the book at page ${first}">${label}</button>`;
  }
  return `<span class="sm-page">${label}</span>`;
}

const smCells = (line) => line.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim());

function smTableHTML(lines) {
  const head = smCells(lines[0]);
  const rows = lines.slice(2).map(smCells);
  return `<div class="sm-table-wrap"><div class="sm-swipe" aria-hidden="true">Slide sideways for all columns →</div><table class="sm-table cols-${head.length}">
    <thead><tr>${head.map((h) => `<th scope="col">${smInline(h)}</th>`).join('')}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${head.map((h, i) => {
      const cell = smInline(r[i] || '');
      return i === 0 ? `<th scope="row">${cell}</th>` : `<td data-label="${esc(h.replace(/\*/g, ''))}"${cell ? '' : ' class="empty"'}>${cell}</td>`;
    }).join('')}</tr>`).join('')}</tbody></table></div>`;
}

function smListBlock(lines) {
  let html = '';
  const stack = [];
  lines.forEach((ln) => {
    const m = ln.match(/^(\s*)([-]|\d+\.)\s+(.*)$/);
    if (!m) return;
    const depth = Math.floor(m[1].length / 2);
    const tag = m[2] === '-' ? 'ul' : 'ol';
    while (stack.length > depth + 1) html += `</li></${stack.pop()}>`;
    if (stack.length === depth + 1) html += '</li>';
    else {
      // A list that goes on after a table keeps its numbers.
      const from = tag === 'ol' ? parseInt(m[2], 10) - 1 : 0;
      html += `<${tag} class="sm-${tag}"${from ? ` style="counter-reset:n ${from}"` : ''}>`;
      stack.push(tag);
    }
    html += `<li>${smInline(m[3])}`;
  });
  while (stack.length) html += `</li></${stack.pop()}>`;
  return html;
}

const smRows = (lines) => lines.filter((l) => l.trim()).map((l) => l.split('|').map((c) => c.trim()));

const SM_BOXES = {
  key: { icon: 'zap', title: 'The chapter in one minute' },
  alert: { icon: 'alert', title: 'Do not miss' },
  tip: { icon: 'target', title: 'Exam point' },
  update: { icon: 'refresh', title: 'Newer than Rosen' },
  check: { icon: 'info', title: 'Check this in the book' },
};

function smBlockHTML(type, arg, lines, ch) {
  if (SM_BOXES[type]) {
    const b = SM_BOXES[type];
    return `<aside class="sm-box ${type}"><div class="sm-box-title">${icon(b.icon)}<span>${smInline(arg || b.title)}</span></div>${smBodyHTML(lines, ch)}</aside>`;
  }
  if (type === 'flow') {
    const key = `f${++sm.flowSeq}`;
    sm.flows.set(key, { title: arg, ...smParseFlow(lines) });
    return smFlowHTML(key);
  }
  if (type === 'mnemonic') {
    const [word, use] = arg.split('|').map((s) => s.trim());
    return `<div class="sm-mn"><div class="sm-mn-head"><b>${esc(word)}</b><span>${smInline(use || '')}</span></div><ol>${smRows(lines).map(([l, t, d]) => `<li><i>${esc(l)}</i><span><b>${smInline(t || '')}</b>${d ? ` ${smInline(d)}` : ''}</span></li>`).join('')}</ol></div>`;
  }
  if (type === 'timeline') {
    return `<ol class="sm-time">${smRows(lines).map(([t, title, what, why]) => `<li><span class="sm-time-at">${esc(t)}</span><div><b>${smInline(title || '')}</b><p>${smInline(what || '')}</p>${why ? `<p class="why">${smInline(why)}</p>` : ''}</div></li>`).join('')}</ol>`;
  }
  if (type === 'numbers') {
    return `<div class="sm-nums">${smRows(lines).map(([v, l]) => `<div><b>${smInline(v)}</b><span>${smInline(l || '')}</span></div>`).join('')}</div>`;
  }
  if (type === 'proc') {
    const [title, use] = arg.split('|').map((s) => s.trim());
    return `<details class="sm-proc"><summary><span><b>${smInline(title)}</b>${use ? `<em>${smInline(use)}</em>` : ''}</span>${icon('chevron')}</summary><div class="sm-proc-body">${smBodyHTML(lines, ch)}</div></details>`;
  }
  if (type === 'recall') {
    return `<div class="sm-recall">${smRows(lines).map(([q, a], i) => `<details><summary><i>${i + 1}</i><span>${smInline(q)}</span>${icon('chevron')}</summary><p>${smInline(a || '')}</p></details>`).join('')}</div>`;
  }
  return smBodyHTML(lines, ch);
}

function smBodyHTML(lines, ch) {
  let html = '';
  let i = 0;
  const starts = (l) => /^(#{3,4} |\||:::|\s*[-] |\s*\d+\. )/.test(l);
  while (i < lines.length) {
    const ln = lines[i];
    if (!ln.trim()) { i += 1; continue; }
    const block = ln.match(/^:::(\w+)\s*(.*)$/);
    if (block) {
      const inner = [];
      let depth = 1;
      i += 1;
      while (i < lines.length) {
        if (/^:::\w/.test(lines[i])) depth += 1;
        else if (/^:::\s*$/.test(lines[i])) depth -= 1;
        if (!depth) break;
        inner.push(lines[i]);
        i += 1;
      }
      i += 1;
      html += smBlockHTML(block[1], block[2].trim(), inner, ch);
      continue;
    }
    if (/^#{3,4} /.test(ln)) {
      const m = ln.match(/^#{3,4} (.*?)(?:\s*\{p ([^}]+)\})?\s*$/);
      html += `<h3>${smInline(m[1])}${m[2] ? smPageChip(m[2], ch) : ''}</h3>`;
      i += 1;
      continue;
    }
    if (ln.startsWith('|')) {
      const rows = [];
      while (i < lines.length && lines[i].startsWith('|')) rows.push(lines[i++]);
      html += smTableHTML(rows);
      continue;
    }
    if (/^\s*([-]|\d+\.) /.test(ln)) {
      const items = [];
      while (i < lines.length && /^\s*([-]|\d+\.) /.test(lines[i])) items.push(lines[i++]);
      html += smListBlock(items);
      continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() && !(para.length && starts(lines[i]))) para.push(lines[i++].trim());
    html += `<p>${smInline(para.join(' '))}</p>`;
  }
  // Neighbouring mnemonics sit side by side.
  return html.replace(/(?:<div class="sm-mn">.*?<\/ol><\/div>)+/gs, (m) => `<div class="sm-mn-grid">${m}</div>`);
}

function smSections(body) {
  const out = [];
  let cur = { title: '', page: '', lines: [] };
  let fence = 0;
  body.split('\n').forEach((ln) => {
    if (/^:::\w/.test(ln)) fence += 1;
    else if (/^:::\s*$/.test(ln)) fence = Math.max(0, fence - 1);
    const m = !fence && ln.match(/^## (.*?)(?:\s*\{p ([^}]+)\})?\s*$/);
    if (m) {
      if (cur.title || cur.lines.some((l) => l.trim())) out.push(cur);
      cur = { title: m[1], page: m[2] || '', lines: [] };
    } else cur.lines.push(ln);
  });
  out.push(cur);
  return out;
}

/* ------------------------------------------------------------------
   Reader
   ------------------------------------------------------------------ */
function smReaderHTML(id) {
  const ch = sm.cache[id];
  if (!ch) {
    return `<section class="view sm-reader"><div class="sm-main"><div class="sk-card"><div class="sk sk-line w30"></div><div class="sk sk-line w80"></div></div><div class="sk-card"><div class="sk sk-block"></div><div class="sk sk-line w80"></div><div class="sk sk-line w60"></div></div></div></section>`;
  }
  if (ch.error) {
    return `<section class="view sm-reader"><div class="empty-list">${icon('alert')}<div>${esc(ch.error)}</div><button class="btn btn-sm" data-action="sm-back">All chapters</button></div></section>`;
  }
  sm.flows.clear();
  const secs = smSections(ch.body);
  const numbered = secs.filter((s) => s.title);
  const ready = smReady();
  const pos = ready.findIndex((c) => c.id === id);
  const prev = ready[pos - 1];
  const next = pos >= 0 ? ready[pos + 1] : null;
  const qs = smQuestionsFor(id);
  const done = smDone().has(id);

  const secHTML = secs.map((s) => {
    if (!s.title) return smBodyHTML(s.lines, ch);
    const n = numbered.indexOf(s) + 1;
    return `<section class="sm-sheet" id="sm-s${n}" data-sec="${n}">
      <h2><i>${n}</i><span>${smInline(s.title)}</span>${s.page ? smPageChip(s.page, ch) : ''}</h2>
      ${smBodyHTML(s.lines, ch)}
    </section>`;
  }).join('');

  const toc = [...numbered.map((s, i) => ({ id: `sm-s${i + 1}`, t: s.title })), ...(qs.length ? [{ id: 'sm-qs', t: 'Past questions' }] : [])];
  const step = (c, dir) => (c
    ? `<button class="sm-step ${dir}" data-action="sm-open" data-id="${esc(c.id)}">${dir === 'prev' ? icon('left') : ''}<span><em>${dir === 'prev' ? 'Previous' : 'Next'}</em>${esc(c.id)}. ${esc(c.title)}</span>${dir === 'next' ? icon('right') : ''}</button>`
    : '<span></span>');

  return `<section class="view sm-reader">
    <div class="sm-main">
      <header class="sm-head">
        <div class="sm-kicker">${esc(smNum(id))} · ${esc(ch.section)}</div>
        <h1>${esc(ch.title)}</h1>
        <p>${smInline(ch.blurb)}</p>
        <div class="sm-facts">
          <span>${icon('clock')}${ch.minutes} min</span>
          <span>${icon('book')}Rosen p. ${esc(ch.pages.replace('-', '–'))}</span>
          ${qs.length ? `<button data-action="sm-jump" data-to="sm-qs">${icon('grid')}${qs.length} past question${qs.length === 1 ? '' : 's'}</button>` : ''}
        </div>
        <p class="sm-legend">Everything is from Rosen’s 10th edition unless it carries a tag: <span class="sm-tag upd">Guideline, year</span> is newer than the book, <span class="sm-tag std">Standard</span> is common teaching.</p>
      </header>
      <div class="sm-toc-mobile"><button class="sm-toc-toggle" data-action="sm-toc" aria-expanded="false">${icon('layers')}<span id="smTocNow">On this page</span>${icon('chevron')}</button>
        <nav class="sm-toc-drop">${toc.map((t) => `<button data-action="sm-jump" data-to="${t.id}">${smInline(t.t)}</button>`).join('')}</nav></div>
      ${secHTML}
      ${qs.length ? `<section class="sm-sheet" id="sm-qs"><h2><i>${icon('grid')}</i><span>Past questions from this chapter</span></h2>
        <ul class="sm-qs">${qs.slice().sort((a, b) => Number(b.repeat_count || 1) - Number(a.repeat_count || 1)).map((q) => `<li><button data-action="sm-question" data-qid="${q.id}"><span>${esc(q.stem)}</span><em>${esc(qPaperLabel(q))}${Number(q.repeat_count || 1) > 1 ? ` · asked ${q.repeat_count}×` : ''}</em></button></li>`).join('')}</ul></section>` : ''}
      <div class="sm-end">
        <button class="btn ${done ? 'btn-soft' : 'btn-primary'}" data-action="sm-done" data-id="${esc(id)}">${icon('check')}${done ? 'Read' : 'Mark as read'}</button>
      </div>
      <nav class="sm-steps">${step(prev, 'prev')}${step(next, 'next')}</nav>
    </div>
    <aside class="sm-toc"><div>On this page</div><nav>${toc.map((t) => `<button data-action="sm-jump" data-to="${t.id}">${smInline(t.t)}</button>`).join('')}</nav></aside>
  </section>`;
}

function summariesView() {
  if (!sm.list && !sm.loading && !sm.error) smLoadList();
  if (sm.openId) {
    if (sm.list && !sm.cache[sm.openId]) smLoadChapter(sm.openId);
    if (!sm.list) return smHubHTML();
    return smReaderHTML(sm.openId);
  }
  return smHubHTML();
}

/* A table that is too wide is first set tighter; only if that fails does it slide sideways. */
function smFitTable(el) {
  const over = () => el.scrollWidth > el.clientWidth + 1;
  el.classList.remove('tight', 'wide');
  if (over()) el.classList.add('tight');
  if (over()) { el.classList.remove('tight'); el.classList.add('wide'); }
}

/* Runs after the view is in the page: draw the arrows and follow the scroll. */
function smWire() {
  if (sm.observer) sm.observer.disconnect();
  const flows = $$('.fl', $('#viewRoot'));
  const size = (el) => `${el.clientWidth}x${el.offsetHeight}`;
  const fit = (el) => {
    if (el.classList.contains('sm-table-wrap')) { smFitTable(el); return; }
    // Drawing changes the chart's own height; that alone is no reason to draw it again.
    if (el.dataset.size === size(el)) return;
    smLayoutFlow(el);
    el.dataset.size = size(el);
  };
  sm.observer = new ResizeObserver((entries) => entries.forEach((en) => fit(en.target)));
  [...flows, ...$$('.sm-table-wrap', $('#viewRoot'))].forEach((el) => { fit(el); sm.observer.observe(el); });
  smSpy();
}

let _smSpyTick = false;
function smSpy() {
  if (state.view !== 'summaries' || !sm.openId) return;
  const root = $('#viewRoot');
  const secs = $$('.sm-sheet', root);
  if (!secs.length) return;
  const top = root.getBoundingClientRect().top + 130;
  let cur = null;
  secs.forEach((s) => { if (s.getBoundingClientRect().top <= top) cur = s; });
  if (root.scrollTop + root.clientHeight >= root.scrollHeight - 4) cur = secs[secs.length - 1];
  $$('.sm-toc button, .sm-toc-drop button', root).forEach((b) => b.classList.toggle('on', Boolean(cur) && b.dataset.to === cur.id));
  const now = $('#smTocNow');
  if (now) now.textContent = cur ? $('h2 span', cur).textContent : 'On this page';
}

/* ------------------------------------------------------------------
   Flowcharts

   Node:  id @row,col[-col] kind | Title | line | line
   Edge:  a -> b : label      (~> draws it dashed)
          a -> b {out=right in=top lane=left}   to choose the route
   Kinds: start ask do danger ok note
   Nothing extra is written for phones: smPhonePlans works out the narrow layout.
   ------------------------------------------------------------------ */
function smParseFlow(lines) {
  const f = { nodes: [], edges: [], caption: '', cols: 1, rows: 1 };
  lines.forEach((raw) => {
    const ln = raw.trim();
    if (!ln) return;
    if (ln.startsWith('>')) { f.caption = ln.slice(1).trim(); return; }
    let m = ln.match(/^(\w+)\s+@(\d+),(\d+)(?:-(\d+))?\s+(\w+)\s*\|\s*(.*)$/);
    if (m) {
      const [title, ...text] = m[6].split('|').map((s) => s.trim());
      const n = { id: m[1], row: +m[2], c1: +m[3], c2: +(m[4] || m[3]), kind: m[5], title, text };
      f.nodes.push(n);
      f.cols = Math.max(f.cols, n.c2);
      f.rows = Math.max(f.rows, n.row);
      return;
    }
    m = ln.match(/^(\w+)\s*(->|~>)\s*(\w+)\s*(?:\{([^}]*)\})?\s*(?::\s*(.*))?$/);
    if (m) {
      const opt = {};
      (m[4] || '').split(/\s+/).forEach((kv) => { const [k, v] = kv.split('='); if (v) opt[k] = v; });
      f.edges.push({ from: m[1], to: m[3], dashed: m[2] === '~>', opt, label: (m[5] || '').trim() });
      return;
    }
    console.warn('Flowchart line not understood:', ln);
  });
  return f;
}

function smFlowHTML(key, full = false) {
  const f = sm.flows.get(key);
  const rowOf = new Map(f.nodes.map((n) => [n.id, n.row]));
  const nodes = f.nodes.map((n) => `<div class="fl-node ${esc(n.kind)}${n.text.length ? '' : ' solo'}" data-node="${esc(n.id)}">
      <div class="fl-title">${smInline(n.title)}</div>
      ${n.text.length === 1 ? `<div class="fl-text">${smInline(n.text[0])}</div>` : n.text.length ? `<ul>${n.text.map((t) => `<li>${smInline(t)}</li>`).join('')}</ul>` : ''}
    </div>`).join('');
  const kinds = new Set(f.nodes.map((n) => n.kind));
  // Four or more columns sit close together, unless a label has to fit between two boxes.
  const beside = f.edges.some((e) => e.label && rowOf.get(e.from) === rowOf.get(e.to));
  const spacing = f.cols > 3 ? ` dense${beside ? ' beside' : ''}` : '';
  const legend = [['ask', 'Decision'], ['do', 'Action'], ['danger', 'Emergency step'], ['ok', 'End point']]
    .filter(([k]) => kinds.has(k)).map(([k, t]) => `<span class="${k}">${t}</span>`);
  return `<figure class="fl${full ? ' full' : ''}" data-flow="${key}">
    <figcaption><span class="fl-name">${icon('diagram')}<b>${smInline(f.title)}</b></span>${full
      ? `<button class="icon-btn" data-action="sm-flow-close" aria-label="Close flowchart">${icon('x')}</button>`
      : `<button class="btn btn-sm" data-action="sm-flow-open" data-flow="${key}">${icon('maximize')}<span>Full screen</span></button>`}</figcaption>
    ${full ? '<p class="fl-tip">Tap the chart to zoom in, tap again to see all of it.</p>' : ''}
    <div class="fl-scroll"><div class="fl-grid${spacing}">
      <svg class="fl-lines" aria-hidden="true"></svg>${nodes}<div class="fl-labels" aria-hidden="true"></div>
    </div></div>
    ${legend.length > 1 || f.caption ? `<div class="fl-foot">${legend.length > 1 ? `<div class="fl-legend">${legend.join('')}</div>` : ''}${f.caption ? `<p>${smInline(f.caption)}</p>` : ''}</div>` : ''}
  </figure>`;
}

/* Put every box in its cell. `plan` maps a box to its row and columns. */
function smPlaceFlow(f, grid, plan, cols) {
  const at = (id) => plan.get(id);
  const askRows = new Set(f.nodes.filter((n) => n.kind === 'ask').map((n) => at(n.id).row));
  const byId = new Map(f.nodes.map((n) => [n.id, n]));
  // An arrow between neighbours needs room for its head, and for its label.
  const level = f.edges.filter((e) => at(e.from) && at(e.to) && at(e.from).row === at(e.to).row);
  grid.classList.toggle('gap', level.length > 0);
  const longest = Math.max(0, ...level.map((e) => e.label.length));
  grid.style.columnGap = longest ? `${Math.max(44, 26 + longest * 6)}px` : '';
  grid.style.setProperty('--cols', cols);
  $$('.fl-node', grid).forEach((el) => {
    const n = byId.get(el.dataset.node);
    const p = at(n.id);
    el.style.gridRow = p.row;
    el.style.gridColumn = `${p.c1}/${p.c2 + 1}`;
    el.style.alignSelf = askRows.has(p.row) ? 'center' : n.text.length ? 'stretch' : 'start';
  });
}

const smWidePlan = (f) => new Map(f.nodes.map((n) => [n.id, { row: n.row, c1: n.c1, c2: n.c2 }]));

/* The same chart folded into two columns. Side-by-side branches move into pairs,
   each branch keeping the boxes that hang straight below it. */
function smFoldPlan(f) {
  const rows = [];
  [...f.nodes].sort((a, b) => a.row - b.row || a.c1 - b.c1).forEach((n) => { (rows[n.row] = rows[n.row] || []).push(n); });
  const list = rows.filter(Boolean);
  const byId = new Map(f.nodes.map((n) => [n.id, n]));
  const into = (id) => f.edges.filter((e) => e.to === id).map((e) => byId.get(e.from));
  const plan = new Map();
  let row = 0;
  const put = (nodes) => {
    row += 1;
    nodes.forEach((n, i) => plan.set(n.id, nodes.length === 1 ? { row, c1: 1, c2: 2 } : { row, c1: i + 1, c2: i + 1 }));
  };
  for (let i = 0; i < list.length; i += 1) {
    if (list[i].length < 3) { put(list[i]); continue; }
    // How many of the next rows simply continue these branches?
    const band = [list[i]];
    while (list[i + 1] && list[i + 1].length > 1 && list[i + 1].every((n) => {
      const from = into(n.id);
      return n.c1 === n.c2 && from.length === 1 && from[0].row === n.row - 1 && from[0].c1 === n.c1 && from[0].c2 === n.c2;
    })) { i += 1; band.push(list[i]); }
    const last = band[band.length - 1];
    const leads = (n) => {
      const end = last.find((x) => x.c1 === n.c1) || n;
      return f.edges.some((e) => e.from === end.id && !e.dashed) ? 1 : 0;
    };
    const flat = f.edges.some((e) => byId.get(e.from).row === list[i].at(0).row && byId.get(e.to).row === list[i].at(0).row);
    // Branches that end here come first, so the ones that go on stay next to what follows.
    const heads = flat ? band[0] : [...band[0]].sort((a, b) => leads(a) - leads(b) || a.c1 - b.c1);
    for (let k = 0; k < heads.length; k += 2) {
      const pair = heads.slice(k, k + 2);
      band.forEach((line) => {
        const here = line === band[0] ? pair : pair.map((h) => line.find((n) => n.c1 === h.c1));
        if (!here.some(Boolean)) return;
        row += 1;
        here.forEach((n, c) => { if (n) plan.set(n.id, pair.length === 1 ? { row, c1: 1, c2: 2 } : { row, c1: c + 1, c2: c + 1 }); });
      });
    }
  }
  return plan;
}

/* The left half and the right half of the chart, each stacked in its own column.
   Suits charts where two long branches run side by side. */
function smHalfPlan(f) {
  const plan = new Map();
  const mid = (f.cols + 1) / 2;
  const inRow = (r) => f.nodes.filter((n) => n.row === r).length;
  let split = false;
  let next = [1, 1];
  [...f.nodes].sort((a, b) => a.row - b.row || a.c1 - b.c1).forEach((n) => {
    if (inRow(n.row) > 1) split = true;
    const wide = n.c1 < mid && n.c2 > mid;
    if (!split || wide) {
      const row = Math.max(...next);
      plan.set(n.id, { row, c1: 1, c2: 2 });
      next = [row + 1, row + 1];
      return;
    }
    const side = (n.c1 + n.c2) / 2 <= mid ? 0 : 1;
    plan.set(n.id, { row: next[side], c1: side + 1, c2: side + 1 });
    next[side] += 1;
  });
  return plan;
}

/* Every layout worth trying on a narrow screen. */
function smPhonePlans(f) {
  const out = [];
  if (f.cols <= 3) out.push({ plan: smWidePlan(f), cols: f.cols });
  if (f.cols > 2) out.push({ plan: smFoldPlan(f), cols: 2 }, { plan: smHalfPlan(f), cols: 2 });
  return out;
}

/* Where a long medical word may break, so it never splits at a random letter. */
const smSoft = (el) => {
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const t = walk.currentNode;
    const next = t.data.replace(/\b(pseudo|anti|contra|inter|extra|crico|physio|norepi|epi|pericardio|cardio|laryngo|thrombo|fibrino|neuro|hypo|hyper|echo|trans|broncho|haemo|haemato|immuno|resusci|succinyl|supra|vaso|pneumo|encephalo|catheter|oxygen|intu|venti|dexa|para|nitro|chole|gastro|hepato|meningo|micro|methaemo|dis|re|over|under)(?=[a-z]{5})/gi, '$1\u00AD')
      .replace(/([a-z]{5})(ation|isation|graphy|logy|tomy|plasty|centesis|lytic|lysis|genation)\b/gi, '$1\u00AD$2');
    if (next !== t.data) t.data = next;
  }
};

function smRound(points, r = 9) {
  const p = points.filter((q, i) => !i || Math.abs(q[0] - points[i - 1][0]) + Math.abs(q[1] - points[i - 1][1]) > 0.5);
  let d = `M${p[0][0]} ${p[0][1]}`;
  for (let i = 1; i < p.length - 1; i += 1) {
    const [a, b, c] = [p[i - 1], p[i], p[i + 1]];
    const la = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const lc = Math.hypot(c[0] - b[0], c[1] - b[1]);
    const k = Math.min(r, la / 2, lc / 2);
    d += ` L${b[0] - ((b[0] - a[0]) / la) * k} ${b[1] - ((b[1] - a[1]) / la) * k}`;
    d += ` Q${b[0]} ${b[1]} ${b[0] + ((c[0] - b[0]) / lc) * k} ${b[1] + ((c[1] - b[1]) / lc) * k}`;
  }
  const z = p[p.length - 1];
  return `${d} L${z[0]} ${z[1]}`;
}

function smLayoutFlow(fig) {
  const f = sm.flows.get(fig.dataset.flow);
  const grid = $('.fl-grid', fig);
  if (!f || !grid) return;
  const full = fig.classList.contains('full');
  const width = $('.fl-scroll', fig).clientWidth;
  if (!width) return;
  // Too narrow for the full-size chart: draw the same chart in its phone arrangement.
  const phone = !full && width < Math.max(430, f.cols * (f.cols > 4 ? 142 : 158));
  fig.classList.toggle('phone', phone);
  if (!phone) smPlaceFlow(f, grid, smWidePlan(f), f.cols);
  const svg = $('.fl-lines', fig);
  const labels = $('.fl-labels', fig);
  svg.innerHTML = '';
  labels.innerHTML = '';
  if (!phone) { grid.style.width = ''; grid.style.transform = ''; grid.style.columnGap = ''; grid.style.margin = ''; grid.parentElement.style.height = ''; }
  if (phone) { smDrawPhoneFlow(fig, f, grid, width); return; }

  const g = grid.getBoundingClientRect();
  const R = new Map();
  $$('.fl-node', grid).forEach((el) => {
    const b = el.getBoundingClientRect();
    const o = { l: b.left - g.left, r: b.right - g.left, t: b.top - g.top, b: b.bottom - g.top };
    o.cx = (o.l + o.r) / 2;
    o.cy = (o.t + o.b) / 2;
    R.set(el.dataset.node, o);
  });
  const byId = new Map(f.nodes.map((n) => [n.id, n]));
  const rowTop = {};
  const rowBot = {};
  f.nodes.forEach((n) => {
    const r = R.get(n.id);
    rowTop[n.row] = Math.min(rowTop[n.row] ?? 1e9, r.t);
    rowBot[n.row] = Math.max(rowBot[n.row] ?? 0, r.b);
  });
  const clear = (pts, skip) => {
    for (let i = 1; i < pts.length; i += 1) {
      const [x1, y1] = pts[i - 1];
      const [x2, y2] = pts[i];
      const box = { l: Math.min(x1, x2), r: Math.max(x1, x2), t: Math.min(y1, y2), b: Math.max(y1, y2) };
      for (const [id, r] of R) {
        const pad = skip.includes(id) ? -2 : 3;
        if (box.r > r.l - pad && box.l < r.r + pad && box.b > r.t - pad && box.t < r.b + pad) return false;
      }
    }
    return true;
  };

  const outCount = {};
  f.edges.forEach((e) => { outCount[e.from] = (outCount[e.from] || 0) + 1; });
  const problems = [];

  const route = (e) => {
    const a = R.get(e.from);
    const b = R.get(e.to);
    const A = byId.get(e.from);
    const B = byId.get(e.to);
    const skip = [e.from, e.to];
    const inset = (n) => Math.min(34, (n.r - n.l) / 4);
    const exit = { right: [a.r, a.cy], left: [a.l, a.cy], bottom: [a.cx, a.b], bottomleft: [a.l + inset(a), a.b], bottomright: [a.r - inset(a), a.b] };
    const entry = { top: [b.cx, b.t], left: [b.l, b.cy], right: [b.r, b.cy], bottom: [b.cx, b.b], topleft: [b.l + inset(b), b.t], topright: [b.r - inset(b), b.t] };
    const lane = (side) => {
      const lo = Math.min(A.row, B.row);
      const hi = Math.max(A.row, B.row);
      const inWay = f.nodes.filter((n) => n.row >= lo && n.row <= hi && n.c1 <= Math.max(A.c2, B.c2) && n.c2 >= Math.min(A.c1, B.c1)).map((n) => R.get(n.id));
      return side === 'left' ? Math.min(...inWay.map((r) => r.l)) - 21 : Math.max(...inWay.map((r) => r.r)) + 21;
    };
    const viaLane = (side) => { const x = lane(side); return [exit[side], [x, a.cy], [x, b.cy], entry[side]]; };
    const o = e.opt;
    const options = [];
    if (o.lane) options.push(viaLane(o.lane));
    if (o.out && o.in) {
      const s = exit[o.out];
      const t = entry[o.in];
      const sideOut = o.out === 'left' || o.out === 'right';
      const sideIn = o.in === 'left' || o.in === 'right';
      if (sideOut && !sideIn) options.push([s, [t[0], s[1]], t]);
      else if (!sideOut && sideIn) options.push([s, [s[0], t[1]], t]);
      else if (sideOut) { const x = (s[0] + t[0]) / 2; options.push([s, [x, s[1]], [x, t[1]], t]); }
      else { const y = rowBot[A.row] + 15; options.push([s, [s[0], y], [t[0], y], t]); }
    }
    if (A.row === B.row) {
      const y = (Math.max(a.t, b.t) + Math.min(a.b, b.b)) / 2;
      options.push(b.l > a.r ? [[a.r, y], [b.l, y]] : [[a.l, y], [b.r, y]]);
      const yy = rowBot[A.row] + 16;
      options.push([exit.bottom, [a.cx, yy], [b.cx, yy], entry.bottom]);
    } else if (B.row > A.row) {
      if (b.cx > a.l + 12 && b.cx < a.r - 12) options.push([[b.cx, a.b], entry.top]);
      if (a.cx > b.l + 12 && a.cx < b.r - 12) options.push([exit.bottom, [a.cx, b.t]]);
      const side = b.cx > a.cx ? 'right' : 'left';
      const elbowSide = [exit[side], [b.cx, a.cy], entry.top];
      // A labelled branch leaves from the corner so it never shares a line with its sibling.
      const from = e.label && outCount[e.from] > 1 ? exit[`bottom${side}`] : exit.bottom;
      const y1 = rowBot[A.row] + 15;
      const y2 = rowTop[B.row] - 24;
      const elbowLow = [from, [from[0], y1], [b.cx, y1], entry.top];
      const elbowHigh = [from, [from[0], y2], [b.cx, y2], entry.top];
      if (A.kind === 'ask' && outCount[e.from] === 2) options.push(elbowSide, elbowLow, elbowHigh);
      else options.push(elbowLow, elbowHigh, elbowSide);
      options.push(viaLane('left'), viaLane('right'));
    } else options.push(viaLane('left'), viaLane('right'));
    const good = options.find((p) => clear(p, skip));
    if (!good) problems.push(`${e.from} → ${e.to}`);
    return good || options[0];
  };

  const mark = `m-${fig.dataset.flow}${full ? '-full' : ''}`;
  let paths = '';
  f.edges.forEach((e) => {
    if (!R.has(e.from) || !R.has(e.to)) { problems.push(`${e.from} → ${e.to}: unknown box`); return; }
    const pts = route(e);
    paths += `<path d="${smRound(pts)}" class="${e.dashed ? 'dash' : ''}" marker-end="url(#${mark})"/>`;
    if (!e.label) return;
    const lb = document.createElement('span');
    lb.className = /^yes/i.test(e.label) ? 'yes' : /^no\b/i.test(e.label) ? 'no' : '';
    lb.innerHTML = smInline(e.label);
    const [p, q, z] = pts;
    let x;
    let y;
    if (Math.abs(p[1] - q[1]) < 1) { // leaves sideways
      const looped = z && f.nodes.some((n) => n.id === e.to && n.row < byId.get(e.from).row) && pts.length === 4;
      if (looped) { x = q[0]; y = rowTop[byId.get(e.from).row] - 23; }
      else { x = p[0] + Math.sign(q[0] - p[0]) * Math.min(24, Math.abs(q[0] - p[0]) / 2); y = p[1]; }
    } else if (pts.length === 2) { // straight down
      x = p[0];
      y = p[1] + Math.min(19, (q[1] - p[1]) / 2);
    } else { // down, then across: sit on the level stretch
      x = (q[0] + z[0]) / 2;
      y = q[1];
    }
    lb.style.left = `${x}px`;
    lb.style.top = `${y}px`;
    labels.appendChild(lb);
  });
  svg.setAttribute('width', g.width);
  svg.setAttribute('height', g.height);
  svg.innerHTML = `<defs><marker id="${mark}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse"><path d="M1 1.2 9 5 1 8.8z"/></marker></defs>${paths}`;
  fig.dataset.problems = problems.join('; ');
  if (problems.length) console.warn(`Flowchart "${f.title}": no clear route for`, problems.join('; '));
  if (full) smFitFull(fig);
}

/* Full screen on a small screen: the whole chart is in view first, and a tap zooms in. */
function smFitFull(fig) {
  const grid = $('.fl-grid', fig);
  const room = $('.fl-scroll', fig).clientWidth - 12;
  const w = grid.offsetWidth;
  const h = grid.offsetHeight;
  const k = room / w;
  // Only offer the zoom when fitting the chart has made its words small.
  fig.classList.toggle('fits', k < 0.85);
  if (k >= 1 || (k < 0.85 && fig.classList.contains('zoomed'))) return;
  grid.style.transform = `scale(${k})`;
  grid.style.margin = `0 ${-w * (1 - k)}px ${-h * (1 - k)}px 0`;
}

function smZoomFull(fig, ev) {
  const scroll = $('.fl-scroll', fig);
  const grid = $('.fl-grid', fig);
  const b = grid.getBoundingClientRect();
  const x = (ev.clientX - b.left) / b.width;
  const y = (ev.clientY - b.top) / b.height;
  fig.classList.toggle('zoomed');
  smLayoutFlow(fig);
  if (!fig.classList.contains('zoomed')) return;
  scroll.scrollLeft = x * grid.offsetWidth - scroll.clientWidth / 2;
  scroll.scrollTop = y * grid.offsetHeight - scroll.clientHeight / 2;
}

/* ------------------------------------------------------------------
   The phone chart: same boxes, arrows and labels in a narrow grid.
   Each arrow takes the shortest clear way through the gaps. It never
   crosses a box, and never shares a line with an unrelated arrow.
   ------------------------------------------------------------------ */
const smLevel = (p, q) => Math.abs(p[1] - q[1]) < 0.5;

/* Do two straight pieces lie on the same line for some length? */
function smOverlap(p, q, u, v, least = 2) {
  const h = smLevel(p, q);
  if (h !== smLevel(u, v)) return false;
  const k = h ? 0 : 1;
  if (Math.abs(p[1 - k] - u[1 - k]) > 4) return false;
  return Math.min(Math.max(p[k], q[k]), Math.max(u[k], v[k])) - Math.max(Math.min(p[k], q[k]), Math.min(u[k], v[k])) > least;
}

function smCross(p, q, u, v) {
  if (smLevel(p, q) === smLevel(u, v)) return false;
  const [a, b, c, d] = smLevel(p, q) ? [p, q, u, v] : [u, v, p, q];
  return c[0] > Math.min(a[0], b[0]) + 1 && c[0] < Math.max(a[0], b[0]) - 1 && a[1] > Math.min(c[1], d[1]) + 1 && a[1] < Math.max(c[1], d[1]) - 1;
}

function smPhoneRoute(e, R, lanes, others) {
  const a = R.get(e.from);
  const b = R.get(e.to);
  const hits = (p, q, skip) => {
    const l = Math.min(p[0], q[0]);
    const r = Math.max(p[0], q[0]);
    const t = Math.min(p[1], q[1]);
    const m = Math.max(p[1], q[1]);
    for (const [id, n] of R) if (id !== skip && r > n.l - 3 && l < n.r + 3 && m > n.t - 3 && t < n.b + 3) return true;
    return false;
  };
  const cost = (p, q) => {
    let c = Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]);
    others.forEach((o) => {
      if (o.from === e.from) return;
      // Two arrows may join on the way to one box, unless a label belongs to only one of them.
      const join = o.to === e.to;
      if (join && !e.label && !o.label) return;
      for (let i = 1; i < o.pts.length; i += 1) {
        const [u, v] = [o.pts[i - 1], o.pts[i]];
        if (smOverlap(p, q, u, v)) c += join ? 150 : 2000;
        // Lines that nearly touch end to end would read as one arrow.
        else if (!join && smOverlap(p, q, u, v, -26)) c += 120;
        // Leave room beside a label for the arrow next to it.
        else if (join && !smLevel(p, q) && !smLevel(u, v) && Math.abs(p[0] - u[0]) < (e.label || o.label).length * 3 + 16) c += 45;
        if (smCross(p, q, u, v)) c += 60;
      }
    });
    return c;
  };
  const uniq = (list) => [...new Set(list.map((v) => Math.round(v * 2) / 2))].sort((x, y) => x - y);
  const xs = uniq([...lanes.x, a.cx, b.cx, b.cx - 26, b.cx + 26, b.cx - 34, b.cx + 34]);
  const ys = uniq([...lanes.y, a.cy, b.cy]);
  const inside = (n) => xs.filter((x) => x >= n.l + 12 && x <= n.r - 12);
  const starts = [
    ...inside(a).map((x) => ({ p: [x, a.b], d: 'd', c: Math.min(20, Math.abs(x - a.cx)) })),
    { p: [a.r, a.cy], d: 'r', c: 16 }, { p: [a.l, a.cy], d: 'l', c: 16 },
  ];
  const ends = [
    ...inside(b).map((x) => ({ p: [x, b.t], d: 'd', c: Math.min(20, Math.abs(x - b.cx)) })),
    { p: [b.l, b.cy], d: 'r', c: 24 }, { p: [b.r, b.cy], d: 'l', c: 24 },
    ...inside(b).map((x) => ({ p: [x, b.b], d: 'u', c: 40 + Math.min(20, Math.abs(x - b.cx)) })),
  ];
  const dirs = { d: [0, 1], u: [0, -1], r: [1, 0], l: [-1, 0] };
  const onward = (p, q, d) => (q[0] - p[0]) * dirs[d][0] + (q[1] - p[1]) * dirs[d][1];
  const aligned = (p, q, d) => (dirs[d][0] ? Math.abs(p[1] - q[1]) < 0.6 : Math.abs(p[0] - q[0]) < 0.6);
  let best = null;
  const open = [];
  const seen = new Map();
  const push = (st) => { const k = `${st.p}|${st.d}`; if (st.c < (seen.get(k) ?? 1e9)) { seen.set(k, st.c); open.push(st); } };
  const finish = (st) => { if (!best || st.c < best.c) best = st; };
  starts.forEach((s) => {
    ends.forEach((t) => { // straight across the gap
      if (t.d === s.d && aligned(s.p, t.p, s.d) && onward(s.p, t.p, s.d) > 12) {
        const q = dirs[s.d][0] ? [t.p[0], s.p[1]] : [s.p[0], t.p[1]];
        let ok = true;
        for (const [id, n] of R) if (id !== e.from && id !== e.to && Math.max(s.p[0], q[0]) > n.l - 3 && Math.min(s.p[0], q[0]) < n.r + 3 && Math.max(s.p[1], q[1]) > n.t - 3 && Math.min(s.p[1], q[1]) < n.b + 3) ok = false;
        if (ok) finish({ p: q, c: s.c + t.c + cost(s.p, q), prev: { p: s.p } });
      }
    });
    (dirs[s.d][0] ? xs : ys).forEach((v) => {
      const p = dirs[s.d][0] ? [v, s.p[1]] : [s.p[0], v];
      const far = onward(s.p, p, s.d);
      if (far > 4 && far < 60 && !hits(s.p, p, e.from)) push({ p, d: s.d, c: s.c + cost(s.p, p), prev: { p: s.p } });
    });
  });
  while (open.length) {
    let i = 0;
    for (let k = 1; k < open.length; k += 1) if (open[k].c < open[i].c) i = k;
    const st = open.splice(i, 1)[0];
    if (best && st.c >= best.c) break;
    if (st.c > seen.get(`${st.p}|${st.d}`)) continue;
    ends.forEach((t) => {
      if (!aligned(st.p, t.p, t.d) || onward(st.p, t.p, t.d) < 12 || hits(st.p, t.p, e.to)) return;
      if (dirs[t.d][0] === -dirs[st.d][0] && dirs[t.d][1] === -dirs[st.d][1]) return;
      finish({ p: t.p, c: st.c + t.c + cost(st.p, t.p) + (st.d === t.d ? 0 : 18), prev: st });
    });
    Object.keys(dirs).forEach((d) => {
      if (dirs[d][0] === -dirs[st.d][0] && dirs[d][1] === -dirs[st.d][1]) return;
      const line = dirs[d][0] ? xs : ys;
      const k = dirs[d][0] ? 0 : 1;
      const next = dirs[d][k] > 0 ? line.find((v) => v > st.p[k] + 0.6) : [...line].reverse().find((v) => v < st.p[k] - 0.6);
      if (next === undefined) return;
      const p = k ? [st.p[0], next] : [next, st.p[1]];
      if (!hits(st.p, p)) push({ p, d, c: st.c + cost(st.p, p) + (d === st.d ? 0 : 18), prev: st });
    });
  }
  if (!best) return null;
  const pts = [];
  for (let st = best; st; st = st.prev) pts.unshift(st.p);
  return pts.filter((p, i) => !i || i === pts.length - 1 || smLevel(pts[i - 1], p) !== smLevel(p, pts[i + 1]));
}

function smTryPhonePlan(f, grid, width, { plan, cols, need = [0, 250, 290, 340][cols] }) {
  const scroll = grid.parentElement;
  smPlaceFlow(f, grid, plan, cols);
  // Below this width the words no longer fit their boxes, so the whole chart shrinks a little.
  const k = Math.min(1, width / need);
  grid.style.width = `${width / k}px`;
  grid.style.transform = k < 1 ? `scale(${k})` : '';
  scroll.style.height = '';

  const g = grid.getBoundingClientRect();
  const R = new Map();
  $$('.fl-node', grid).forEach((el) => {
    const b = el.getBoundingClientRect();
    const o = { l: (b.left - g.left) / k, r: (b.right - g.left) / k, t: (b.top - g.top) / k, b: (b.bottom - g.top) / k };
    o.cx = (o.l + o.r) / 2;
    o.cy = (o.t + o.b) / 2;
    R.set(el.dataset.node, o);
  });
  const W = g.width / k;
  const H = g.height / k;
  scroll.style.height = k < 1 ? `${g.height}px` : '';

  // The free lanes: beside and between the columns, and between the rows.
  const colL = {};
  const colR = {};
  const top = {};
  const bot = {};
  f.nodes.forEach((n) => {
    const r = R.get(n.id);
    const p = plan.get(n.id);
    colL[p.c1] = Math.min(colL[p.c1] ?? 1e9, r.l);
    colR[p.c2] = Math.max(colR[p.c2] ?? 0, r.r);
    top[p.row] = Math.min(top[p.row] ?? 1e9, r.t);
    bot[p.row] = Math.max(bot[p.row] ?? 0, r.b);
  });
  const lanes = { x: [5, W - 5], y: [] };
  for (let c = 1; c < cols; c += 1) {
    if (colR[c] === undefined || colL[c + 1] === undefined) continue;
    const mid = (colR[c] + colL[c + 1]) / 2;
    lanes.x.push(mid);
    if (colL[c + 1] - colR[c] > 20) lanes.x.push(mid - 6, mid + 6);
  }
  const rows = Object.keys(top).map(Number).sort((x, y) => x - y);
  rows.slice(1).forEach((row, i) => {
    const y1 = bot[rows[i]];
    const y2 = top[row];
    lanes.y.push(y1 + 9, (y1 + y2) / 2, y2 - 16);
  });
  const wires = f.edges.map((e) => ({ ...e, pts: null }));
  for (let round = 0; round < 3; round += 1) {
    wires.forEach((w) => {
      const pts = smPhoneRoute(w, R, lanes, wires.filter((o) => o !== w && o.pts));
      if (pts) w.pts = pts;
    });
  }

  // Lower is better: tangled or missing arrows first, then broken words, crossings and length.
  let score = H / 40;
  const each = (w, o, fn) => { for (let i = 1; i < w.pts.length; i += 1) for (let j = 1; j < o.pts.length; j += 1) if (fn(w.pts[i - 1], w.pts[i], o.pts[j - 1], o.pts[j])) return true; return false; };
  const problems = [];
  wires.forEach((w, i) => {
    if (!w.pts) { problems.push(`${w.from} → ${w.to}`); return; }
    score += w.pts.length;
    wires.slice(i + 1).forEach((o) => {
      if (!o.pts || o.from === w.from) return;
      if (o.to !== w.to && each(w, o, smOverlap)) problems.push(`${w.from} → ${w.to} runs along ${o.from} → ${o.to}`);
      if (each(w, o, smCross)) score += 12;
    });
  });
  grid.classList.add('measure');
  const broken = $$('.fl-node', grid).filter((el) => el.scrollWidth > el.clientWidth + 1).length;
  grid.classList.remove('measure');
  return { plan, cols, need, k, W, H, R, wires, problems, broken, score: score + problems.length * 1000 + broken * 60 };
}

/* A label sits on its own arrow, off every box, label and other arrow. */
function smPhoneLabels({ wires, R, W }, labels) {
  const placed = [];
  return wires.filter((w) => w.pts && w.label).map((w) => {
    const lb = document.createElement('span');
    lb.className = /^yes/i.test(w.label) ? 'yes' : /^no\b/i.test(w.label) ? 'no' : '';
    lb.innerHTML = smInline(w.label);
    labels.appendChild(lb);
    const hw = lb.offsetWidth / 2;
    const hh = lb.offsetHeight / 2;
    const spots = [];
    for (let i = w.pts.length - 1; i > 0; i -= 1) {
      const [p, q] = [w.pts[i - 1], w.pts[i]];
      const len = Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]);
      const half = smLevel(p, q) ? hw : hh;
      const head = i === w.pts.length - 1 ? 9 : 0;
      for (let d = head + half; d <= len - half + 0.5; d += 2) spots.push({ x: q[0] + ((p[0] - q[0]) * d) / len, y: q[1] + ((p[1] - q[1]) * d) / len });
    }
    const box = (s, pad) => ({ l: s.x - hw - pad, r: s.x + hw + pad, t: s.y - hh - pad, b: s.y + hh + pad });
    const meets = (x, y) => x.r > y.l && x.l < y.r && x.b > y.t && x.t < y.b;
    const free = (s) => { const x = box(s, 0); return x.l >= 0 && x.r <= W && ![...R.values()].some((n) => meets(x, n)) && !placed.some((n) => meets(x, n)); };
    const alone = (s) => { const x = box(s, -1); return !wires.some((o) => o !== w && o.pts && o.pts.some((q, i) => i && meets(x, { l: Math.min(q[0], o.pts[i - 1][0]), r: Math.max(q[0], o.pts[i - 1][0]), t: Math.min(q[1], o.pts[i - 1][1]), b: Math.max(q[1], o.pts[i - 1][1]) }))); };
    const spot = spots.find((s) => free(s) && alone(s));
    const [p, q] = w.pts;
    const s = spot || spots.find(free) || { x: (p[0] + q[0]) / 2, y: (p[1] + q[1]) / 2 };
    placed.push(box(s, 1));
    lb.style.left = `${s.x}px`;
    lb.style.top = `${s.y}px`;
    return { el: lb, clear: Boolean(spot) };
  });
}

function smDrawPhoneFlow(fig, f, grid, width) {
  if (!fig.dataset.soft) { fig.dataset.soft = '1'; $$('.fl-node', grid).forEach(smSoft); }
  const svg = $('.fl-lines', fig);
  const labels = $('.fl-labels', fig);
  const attempt = (p) => {
    const t = smTryPhonePlan(f, grid, width, p);
    t.spots = smPhoneLabels(t, labels);
    t.score += t.spots.filter((x) => !x.clear).length * 300;
    return t;
  };
  const plans = smPhonePlans(f);
  const tried = plans.map(attempt);
  const pick = () => tried.reduce((a, b) => (b.score < a.score ? b : a));
  // Nothing clean on a very small phone: use the layout of a normal one, shrunk to fit.
  if (pick().score >= 300 && width < 372) tried.push(...plans.map((p) => attempt({ ...p, need: 372 })));
  const best = pick();
  const { wires, problems } = best !== tried[tried.length - 1] ? smTryPhonePlan(f, grid, width, best) : best;
  const { W, H } = best;
  labels.innerHTML = '';
  best.spots.forEach((x) => {
    labels.appendChild(x.el);
    if (!x.clear) problems.push(`no clear place for “${x.el.textContent}”`);
  });

  const mark = `m-${fig.dataset.flow}-phone`;
  const paths = wires.filter((w) => w.pts).map((w) => `<path d="${smRound(w.pts, 6)}" class="${w.dashed ? 'dash' : ''}" marker-end="url(#${mark})"/>`).join('');
  svg.setAttribute('width', W);
  svg.setAttribute('height', H);
  svg.innerHTML = `<defs><marker id="${mark}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M1 1.2 9 5 1 8.8z"/></marker></defs>${paths}`;
  fig.dataset.problems = problems.join('; ');
  if (problems.length) console.warn(`Flowchart "${f.title}" on a phone:`, problems.join('; '));
}

function smOpenFlow(key) {
  smCloseFlow();
  const ov = document.createElement('div');
  ov.id = 'flowOverlay';
  ov.className = 'fl-overlay';
  ov.setAttribute('role', 'dialog');
  ov.setAttribute('aria-modal', 'true');
  ov.innerHTML = smFlowHTML(key, true);
  document.body.appendChild(ov);
  const fig = $('.fl', ov);
  smLayoutFlow(fig);
  $('.fl-scroll', fig).addEventListener('click', (ev) => { if (fig.classList.contains('fits')) smZoomFull(fig, ev); });
  sm.fullObserver = new ResizeObserver(() => smLayoutFlow(fig));
  sm.fullObserver.observe(fig);
  $('[data-action="sm-flow-close"]', ov).focus();
}

function smCloseFlow() {
  if (sm.fullObserver) { sm.fullObserver.disconnect(); sm.fullObserver = null; }
  const ov = $('#flowOverlay');
  if (ov) ov.remove();
}

/* ------------------------------------------------------------------
   Clicks (called from the main click handler)
   ------------------------------------------------------------------ */
function smAction(a, el) {
  if (a === 'sm-open') { smOpen(el.dataset.id); return true; }
  if (a === 'sm-back') { smClose(); return true; }
  if (a === 'sm-retry') { sm.error = ''; smLoadList(); return true; }
  if (a === 'sm-jump') {
    const to = document.getElementById(el.dataset.to);
    const wrap = $('.sm-toc-mobile');
    if (wrap) { wrap.classList.remove('open'); $('.sm-toc-toggle', wrap).setAttribute('aria-expanded', 'false'); }
    if (to) to.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return true;
  }
  if (a === 'sm-toc') {
    const open = el.parentElement.classList.toggle('open');
    el.setAttribute('aria-expanded', String(open));
    return true;
  }
  if (a === 'sm-page') { openBookPage(Number(el.dataset.book), Number(el.dataset.page)); return true; }
  if (a === 'sm-done') {
    const done = smDone();
    if (done.has(el.dataset.id)) done.delete(el.dataset.id);
    else done.add(el.dataset.id);
    smStore(SM_DONE, [...done]);
    const on = done.has(el.dataset.id);
    el.className = `btn ${on ? 'btn-soft' : 'btn-primary'}`;
    el.innerHTML = `${icon('check')}${on ? 'Read' : 'Mark as read'}`;
    return true;
  }
  if (a === 'sm-question') {
    smLeave();
    state.bankMode = 'list';
    state.bank = { search: '', paper: 'all', status: 'all', domain: 'all', repeated: false, sort: 'paper' };
    state.view = 'bank';
    selectQuestion(Number(el.dataset.qid));
    renderView();
    return true;
  }
  if (a === 'sm-flow-open') { smOpenFlow(el.dataset.flow); return true; }
  if (a === 'sm-flow-close') { smCloseFlow(); return true; }
  return false;
}

let _smSearchTimer = null;
document.addEventListener('input', (e) => {
  if (e.target.id !== 'smSearch') return;
  sm.search = e.target.value;
  clearTimeout(_smSearchTimer);
  _smSearchTimer = setTimeout(() => { const l = $('#smList'); if (l) l.innerHTML = smListHTML(); }, 100);
});
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('#flowOverlay')) smCloseFlow(); });
document.addEventListener('scroll', (e) => {
  if (e.target.id !== 'viewRoot' || _smSpyTick) return;
  _smSpyTick = true;
  requestAnimationFrame(() => { _smSpyTick = false; smSpy(); });
}, true);
