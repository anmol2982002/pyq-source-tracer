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
    $('#viewRoot').scrollTop = 0;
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
  if (ch) return { title: ch.title, sub: `${smNum(ch.id)} · ${ch.section}` };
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
  return `<div class="sm-table-wrap"><table class="sm-table cols-${head.length}">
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
      <button class="btn btn-sm btn-ghost sm-back" data-action="sm-back">${icon('left')}All chapters</button>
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

/* Runs after the view is in the page: draw the arrows and follow the scroll. */
function smWire() {
  if (sm.observer) sm.observer.disconnect();
  const flows = $$('.fl', $('#viewRoot'));
  sm.observer = new ResizeObserver((entries) => entries.forEach((en) => smLayoutFlow(en.target)));
  flows.forEach((f) => { smLayoutFlow(f); sm.observer.observe(f); });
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
  const pos = new Map(f.nodes.map((n, i) => [n.id, i]));
  const askRows = new Set(f.nodes.filter((n) => n.kind === 'ask').map((n) => n.row));
  const nodes = f.nodes.map((n, i) => {
    const outs = f.edges.filter((e) => e.from === n.id);
    const plain = outs.length === 1 && !outs[0].label && pos.get(outs[0].to) === i + 1;
    const links = plain || !outs.length ? '' : `<div class="fl-links">${outs.map((e) => {
      const t = f.nodes[pos.get(e.to)];
      return t ? `<button data-action="sm-flow-jump" data-to="${esc(e.to)}">${e.label ? `<b>${smInline(e.label)}</b>` : ''}${icon(pos.get(e.to) === i + 1 ? 'arrowDown' : 'arrowRight')}<span>${smInline(t.title)}</span></button>` : '';
    }).join('')}</div>`;
    const align = askRows.has(n.row) ? 'center' : n.text.length ? 'stretch' : 'start';
    return `<div class="fl-node ${esc(n.kind)}${n.text.length ? '' : ' solo'}${plain ? ' flows-on' : ''}" data-node="${esc(n.id)}" style="grid-row:${n.row};grid-column:${n.c1}/${n.c2 + 1};align-self:${align}">
      <div class="fl-title">${smInline(n.title)}</div>
      ${n.text.length === 1 ? `<div class="fl-text">${smInline(n.text[0])}</div>` : n.text.length ? `<ul>${n.text.map((t) => `<li>${smInline(t)}</li>`).join('')}</ul>` : ''}
      ${links}
    </div>`;
  }).join('');
  const kinds = new Set(f.nodes.map((n) => n.kind));
  // Four or more columns sit close together, unless a label has to fit between two boxes.
  const row = (id) => (f.nodes[pos.get(id)] || {}).row;
  const beside = f.edges.some((e) => e.label && row(e.from) === row(e.to));
  const spacing = f.cols > 3 ? ` dense${beside ? ' beside' : ''}` : '';
  const legend = [['ask', 'Decision'], ['do', 'Action'], ['danger', 'Emergency step'], ['ok', 'End point']]
    .filter(([k]) => kinds.has(k)).map(([k, t]) => `<span class="${k}">${t}</span>`);
  return `<figure class="fl${full ? ' full' : ''}" data-flow="${key}">
    <figcaption><span class="fl-name">${icon('diagram')}<b>${smInline(f.title)}</b></span>${full
      ? `<button class="icon-btn" data-action="sm-flow-close" aria-label="Close flowchart">${icon('x')}</button>`
      : `<button class="btn btn-sm" data-action="sm-flow-open" data-flow="${key}">${icon('maximize')}<span>Full screen</span></button>`}</figcaption>
    <div class="fl-scroll"><div class="fl-grid${spacing}" style="--cols:${f.cols}">
      <svg class="fl-lines" aria-hidden="true"></svg>${nodes}<div class="fl-labels" aria-hidden="true"></div>
    </div></div>
    ${legend.length > 1 || f.caption ? `<div class="fl-foot">${legend.length > 1 ? `<div class="fl-legend">${legend.join('')}</div>` : ''}${f.caption ? `<p>${smInline(f.caption)}</p>` : ''}</div>` : ''}
  </figure>`;
}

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
  // Too narrow for side-by-side boxes: read it as steps with labelled links instead.
  const steps = !full && width < Math.max(430, f.cols * (f.cols > 4 ? 142 : 158));
  fig.classList.toggle('steps', steps);
  const svg = $('.fl-lines', fig);
  const labels = $('.fl-labels', fig);
  svg.innerHTML = '';
  labels.innerHTML = '';
  if (steps) return;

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
  sm.fullObserver = new ResizeObserver(() => smLayoutFlow(fig));
  sm.fullObserver.observe(fig);
  $('[data-action="sm-flow-close"]', ov).focus();
}

function smCloseFlow() {
  if (sm.fullObserver) { sm.fullObserver.disconnect(); sm.fullObserver = null; }
  const ov = $('#flowOverlay');
  if (ov) ov.remove();
}

function smFlash(el) {
  el.classList.remove('flash');
  void el.offsetWidth;
  el.classList.add('flash');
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
  if (a === 'sm-flow-jump') {
    const node = $(`.fl-node[data-node="${el.dataset.to}"]`, el.closest('.fl'));
    if (node) { node.scrollIntoView({ behavior: 'smooth', block: 'center' }); smFlash(node); }
    return true;
  }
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
