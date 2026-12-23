'use strict';

/* ==================================================================
   Study layer: progress, URL routes, Home, Learn, global search.
   Loaded after app.js and shares its globals (state, $, esc, icon...).
   ================================================================== */

/* ------------------------------------------------------------------
   Progress store. Kept per browser: everyone on a shared passcode has the
   same server account, so saving it there would mix students' progress.
   ------------------------------------------------------------------ */
const STUDY_KEY = 'pyq-study-v1';
const study = (() => {
  const blank = { marks: {}, days: {}, read: {}, last: null };
  try {
    return { ...blank, ...(JSON.parse(localStorage.getItem(STUDY_KEY)) || {}) };
  } catch (_) {
    return blank;
  }
})();

function saveStudy() {
  try {
    localStorage.setItem(STUDY_KEY, JSON.stringify(study));
  } catch (_) {
    toast('Progress could not be saved in this browser.', { kind: 'warn', icon: 'alert' });
  }
}
function dayKey(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
function daysAgo(n) {
  const d = new Date();
  d.setDate(d.getDate() - n);
  return d;
}
function noteActivity() {
  const k = dayKey();
  study.days[k] = (study.days[k] || 0) + 1;
  saveStudy();
}
function markOf(qid) {
  return study.marks[qid] || '';
}
function setMark(qid, val) {
  const prev = markOf(qid);
  if (prev === val) delete study.marks[qid];
  else study.marks[qid] = val;
  if (!prev) noteActivity();
  else saveStudy();
  refreshMarkUI(qid);
}
function studyStreak() {
  // Today not started yet does not break a streak.
  let n = 0;
  for (let i = study.days[dayKey()] ? 0 : 1; study.days[dayKey(daysAgo(i))]; i += 1) n += 1;
  return n;
}
function progressOf(questions) {
  let done = 0;
  let revise = 0;
  questions.forEach((q) => {
    const m = markOf(q.id);
    if (m === 'done') done += 1;
    else if (m === 'revise') revise += 1;
  });
  const total = questions.length;
  return { total, done, revise, pct: total ? Math.round((done / total) * 100) : 0 };
}
function progressRingHTML(pct, size, stroke, inner = '') {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return `<span class="pring" style="width:${size}px;height:${size}px">
    <svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" aria-hidden="true">
      <circle class="pring-track" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke-width="${stroke}"/>
      ${pct > 0 ? `<circle class="pring-val" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke-width="${stroke}" stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - pct / 100)}" style="--c:${c}"/>` : ''}
    </svg>
    <span class="pring-in">${inner}</span>
  </span>`;
}

/* Done / Revise buttons, used in the question header and the mobile action bar */
function markButtonsHTML(qid) {
  const m = markOf(qid);
  return `<button class="mark-btn done${m === 'done' ? ' on' : ''}" data-do="mark" data-qid="${qid}" data-val="done" aria-pressed="${m === 'done'}">${icon('check')}<span>Done</span></button>
    <button class="mark-btn revise${m === 'revise' ? ' on' : ''}" data-do="mark" data-qid="${qid}" data-val="revise" aria-pressed="${m === 'revise'}">${icon('repeat')}<span>Revise</span></button>`;
}
function markDotHTML(qid) {
  const m = markOf(qid);
  if (!m) return '';
  return m === 'done'
    ? `<span class="mark-dot done" title="Done">${icon('check')}</span>`
    : `<span class="mark-dot revise" title="Marked to revise">${icon('repeat')}</span>`;
}
function refreshMarkUI(qid) {
  const m = markOf(qid);
  $$(`.mark-btn[data-qid="${qid}"]`).forEach((b) => {
    const on = b.dataset.val === m;
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', String(on));
  });
  $$(`[data-mark-slot="${qid}"]`).forEach((el) => { el.innerHTML = markDotHTML(qid); });
  renderRail();
  const chips = $('#studyChips');
  if (chips) chips.innerHTML = studyChipsInnerHTML();
}

/* ------------------------------------------------------------------
   Question labels
   ------------------------------------------------------------------ */
function cleanStem(text) {
  // Marks are always shown beside the question, so drop the trailing "[5]" / "[5 marks]".
  return String(text || '').replace(/\s*\[\s*[\d.+x×\s]+(?:marks?)?\s*\]\s*(?:[a-h]\)\s*)?$/i, '').trim();
}
/* A question is stored as "shared part — sub-question". The shared part is either a patient's case, shown above
   the question, or a lead-in ("Discuss the ED management of"), which is joined back into one sentence. */
const CASE_RE = /\.\s|\byears?\b|\bweeks?\b|\bmonths?\b|\bmale\b|patient|present|brought/i;
function splitStem(raw) {
  const stem = cleanStem(raw);
  const lower = (x) => (/^[A-Z][a-z]/.test(x) && !/\btrial\b/i.test(x) ? x[0].toLowerCase() + x.slice(1) : x);
  const at = stem.indexOf(' — ');
  if (at > 0) {
    let lead = stem.slice(0, at).trim();
    let ask = stem.slice(at + 3).trim();
    if (!CASE_RE.test(lead)) {
      lead = lead.replace(/\s*:$/, '');
      if (/^\w+ the following$/i.test(lead)) return { text: '', ask: `${lead.split(' ')[0]} ${lower(ask)}` };
      return { text: '', ask: / (of|on|in|for|to|and|with)$/i.test(lead) ? `${lead} ${lower(ask)}` : `${lead}: ${ask}` };
    }
    if (/\bDiscuss\W*$/i.test(lead) && !/^(what|how|why|which|when|describe|discuss|write|list|enumerate)\b/i.test(ask)) ask = `Discuss ${lower(ask)}`;
    return { text: lead.replace(/\s*\b(Discuss|Answer the following)\W*$/i, '').trim(), ask };
  }
  const m = stem.match(/^((?:an?\s+)?\d{1,3}[-\s]*(?:years?|months?|weeks?|days?|yrs?)\b.*?[.?])\s*((?:[a-e]\)\s*)?(?:kindly|discuss|describe|outline|enumerate|how|what|which|mention|explain|write|list|give)\b.*)$/i);
  return m ? { text: m[1], ask: m[2] } : { text: '', ask: stem };
}
/* "a) … b) …" reads better with each part on its own line */
function partsOnLines(ask) {
  return ask.replace(/\s+(?=[b-h]\)\s)/g, '\n');
}
function questionLinkHTML(q, opts = {}) {
  const rc = Number(q.repeat_count || 1);
  const { text, ask } = splitStem(q.stem);
  return `<a class="row-link" href="${questionHref(q, opts.topic)}">
    <span class="row-main">
      <span class="row-title">${esc(ask)}</span>
      ${text ? `<span class="row-case">${esc(text)}</span>` : ''}
      <span class="row-meta">${esc(opts.meta || qPaperLabel(q))} · ${esc(qMarksDisplay(q))}${opts.topic && q.has_answer ? `<span class="has-ans">${icon('check')}Answer</span>` : ''}</span>
    </span>
    ${rc >= 2 ? `<span class="row-count" title="Asked ${rc} times">${rc}×</span>` : ''}
    <span class="mark-slot" data-mark-slot="${q.id}">${markDotHTML(q.id)}</span>
    ${icon('right', 'row-chev')}
  </a>`;
}

/* ------------------------------------------------------------------
   Routes. The URL hash mirrors what is on screen, so refresh, back and
   shared links all land in the same place.
     #/   #/learn/<subject>/<topic>   #/questions/<subject|all>?topic=&q=   #/find
   ------------------------------------------------------------------ */
let _route = '';
const _scrollMemo = {};

function questionsHref(unit, params = {}) {
  const p = new URLSearchParams();
  if (params.topic) p.set('topic', params.topic);
  if (params.q) p.set('q', params.q);
  const qs = p.toString();
  return `#/questions${unit ? `/${unit}` : ''}${qs ? `?${qs}` : ''}`;
}
function questionHref(q, topic = '') {
  return questionsHref(resolveUnitForQuestion(q), { topic, q: q.id });
}
function routeFromState() {
  if (state.view === 'home') return '#/';
  if (state.view === 'lookup') return '#/find';
  if (state.view === 'health') return '#/health';
  if (state.view === 'learn') {
    const l = state.learn;
    return learnHref(l.unit, l.key);
  }
  const unit = state.bankMode === 'list' ? 'all' : state.selectedChapterKey || '';
  return questionsHref(unit, {
    topic: unit && unit !== 'all' && state.selectedSubtopic !== 'all' ? state.selectedSubtopic.replace(/^s:/, '') : '',
    q: unit && state.mobileDetailOpen && state.selectedId ? state.selectedId : '',
  });
}
function routeBase(route) {
  return route.replace(/([?&])q=\d+/, '$1').replace(/[?&]$/, '');
}
function commitRoute(replace = false) {
  if (state.booting || (state.auth.required && !state.auth.unlocked)) return;
  const next = routeFromState();
  if (next === _route) return;
  if (replace) window.history.replaceState(window.history.state, '', next);
  else window.history.pushState({ from: _route }, '', next);
  _route = next;
}
function applyRoute(hash) {
  const [path, query = ''] = String(hash || '#/').replace(/^#\/?/, '').split('?');
  const seg = path.split('/').filter(Boolean);
  const params = new URLSearchParams(query);
  state.mobileDetailOpen = false;
  state._filteredCache.key = '';
  if (seg[0] === 'learn') {
    state.view = 'learn';
    openLearn(seg[1] || '', seg[2] || '');
  } else if (seg[0] === 'questions') {
    state.view = 'bank';
    const unit = seg[1] || '';
    const known = _UNIT_BY_KEY.has(unit) || unit === 'unmapped';
    const topic = params.get('topic');
    const next = {
      bankMode: unit === 'all' ? 'list' : 'chapters',
      selectedChapterKey: known ? unit : null,
      selectedSubtopic: topic === 'other' ? 'other' : topicByKey(topic) ? `s:${topic}` : 'all',
    };
    if (Object.keys(next).some((k) => next[k] !== state[k])) {
      Object.assign(state, next);
      state.bankLimit = 80;
      state.bank.search = '';
    }
    const qid = Number(params.get('q'));
    const target = qid && state.questions.find((q) => Number(q.id) === qid);
    if (target && (known || unit === 'all')) {
      state.selectedId = qid;
      state.mobileDetailOpen = true;
      // A linked question must be visible even when old filters would hide it.
      if (!getFilteredQuestions().some((q) => Number(q.id) === qid)) resetQuestionFilters();
    }
  } else if (seg[0] === 'find') {
    state.view = 'lookup';
  } else if (seg[0] === 'health' && isAdmin()) {
    state.view = 'health';
  } else {
    state.view = 'home';
  }
  // An old or mistyped link settles on the address of the screen it opened.
  commitRoute(true);
}
function resetQuestionFilters() {
  state.bank = { search: '', paper: 'all', status: 'all', domain: 'all', repeated: false, sort: state.bank.sort, study: 'all' };
  state._filteredCache.key = '';
}
/* Go to a parent screen: a real "back" when we came from it, a normal visit otherwise. */
function goUp(parent) {
  if (window.history.state && window.history.state.from === parent) window.history.back();
  else window.location.hash = parent;
}

window.addEventListener('popstate', () => {
  if (state.booting) return;
  // Back closes whatever is on top first, without leaving the page underneath.
  const overlayClosers = [
    [search.open, closeSearch],
    [state.quizModal.open, closeQuizModal],
    [Boolean(state.lightbox), closeLightbox],
    [state.libraryOpen, closeLibraryModal],
    [state.filterPopOpen, closeFilterPopover],
    [state.dock.open, closeDock],
  ];
  const top = overlayClosers.find(([open]) => open);
  const next = window.location.hash || '#/';
  // Entries we wrote carry state; one without it was just created by following a link.
  const fresh = window.history.state === null;
  if (top) {
    top[1]();
    // A link inside the overlay is a real move; the back button is not.
    if (!fresh) {
      window.history.pushState({ from: next }, '', _route);
      return;
    }
  }
  if (fresh) window.history.replaceState({ from: _route }, '', next);
  const prev = _route;
  _route = next;
  const listStays = state.view === 'bank' && $('#qlist') && routeBase(prev) === routeBase(next);
  applyRoute(next);
  if (listStays) {
    // Same list on both sides: keep it in place so its scroll position survives.
    if (state.mobileDetailOpen) selectQuestion(state.selectedId);
    else showMobileDetail(false);
    return;
  }
  renderView();
  afterViewChange();
  const root = $('#viewRoot');
  if (root) root.scrollTop = fresh ? 0 : _scrollMemo[next] || 0;
});

document.addEventListener('click', (e) => {
  const a = e.target.closest('a[href^="#/"]');
  if (!a || a.getAttribute('href') !== _route || e.metaKey || e.ctrlKey || e.shiftKey) return;
  // Already here: scroll to the top instead of adding a duplicate history entry.
  e.preventDefault();
  if (search.open) closeSearch();
  const root = $('#viewRoot');
  if (root) root.scrollTo({ top: 0, behavior: 'smooth' });
}, true);

document.addEventListener('scroll', (e) => {
  const el = e.target;
  if (!el || !el.id) return;
  if (el.id === 'viewRoot') _scrollMemo[_route] = el.scrollTop;
  if (el.id === 'viewRoot' || el.id === 'qdetail') updateReadBar(el);
  if (el.id === 'viewRoot' && state.view === 'learn') markTocPosition();
}, true);

/* Highlight the section being read in the "On this page" list */
function markTocPosition() {
  const buttons = $$('.toc button');
  let current = null;
  buttons.forEach((b) => {
    const target = document.getElementById(b.dataset.to);
    if (target && target.getBoundingClientRect().top < 190) current = b;
  });
  buttons.forEach((b) => {
    if (b.classList.contains('on') === (b === current)) return;
    b.classList.toggle('on', b === current);
    // Keep the active label visible in the sideways-scrolling strip on phones.
    if (b === current) b.parentElement.scrollLeft = b.offsetLeft - 60;
  });
}

function updateReadBar(el) {
  const bar = $('#readBar');
  if (!bar) return;
  const max = el.scrollHeight - el.clientHeight;
  bar.style.transform = `scaleX(${isReading() && max > 40 ? Math.min(1, el.scrollTop / max) : 0})`;
}
function isReading() {
  return (state.view === 'bank' && state.mobileDetailOpen) || (state.view === 'learn' && Boolean(state.learn.key));
}

/* Data each screen needs, fetched once it is on screen */
function afterViewChange() {
  if (state.view === 'health' || state.view === 'home') ensureAnalyticsLoaded();
  if (state.view === 'learn' && state.learn.key) loadLearnTopic();
}

/* ------------------------------------------------------------------
   Home
   ------------------------------------------------------------------ */
function homeView() {
  const all = state.questions;
  if (!all.length) {
    return `<section class="view view-home"><div class="empty-list">${icon('file')}<div>No question papers yet.${isAdmin() ? ' Add PDFs to start.' : ''}</div>
      ${isAdmin() ? '<button class="btn btn-primary" data-action="open-library">Add PDFs</button>' : ''}</div></section>`;
  }
  return `<section class="view view-home">
    <div class="home-grid">
      <div class="home-main">
        ${homeContinueHTML()}
        ${homeRepeatsHTML()}
      </div>
      <div class="home-side">
        ${homeProgressHTML()}
        ${homeReviseHTML()}
        ${homeLearnHTML()}
      </div>
    </div>
  </section>`;
}
function homeContinueHTML() {
  const last = study.last;
  const q = last && last.type === 'q' ? state.questions.find((x) => Number(x.id) === Number(last.id)) : null;
  if (q) {
    const unit = _UNIT_BY_KEY.get(resolveUnitForQuestion(q));
    const siblings = state.questions.filter((x) => resolveUnitForQuestion(x) === resolveUnitForQuestion(q));
    const p = progressOf(siblings);
    return `<a class="continue" href="${questionHref(q)}">
      <span class="continue-lab">Continue${unit ? ` · ${esc(unit.name)}` : ''}</span>
      <span class="continue-title">${esc(splitStem(q.stem).ask)}</span>
      <span class="continue-foot"><span class="cbar"><i style="width:${p.pct}%"></i></span><span>${p.done} of ${p.total} done</span></span>
    </a>`;
  }
  const topic = last && last.type === 'learn' ? topicByKey(last.key) : null;
  if (topic) {
    return `<a class="continue" href="${learnHref(topic.unit, topic.key)}">
      <span class="continue-lab">Continue · ${esc(_UNIT_BY_KEY.get(topic.unit).name)}</span>
      <span class="continue-title">${esc(topic.title)}</span>
    </a>`;
  }
  const units = getFilteredChapters().filter((g) => !g.isUnmapped).slice(0, 1);
  if (!units.length) return '';
  return `<a class="continue" href="${questionsHref(units[0].key)}">
    <span class="continue-lab">Start here</span>
    <span class="continue-title">${esc(units[0].chapterName)}</span>
    <span class="continue-foot"><span>The most asked subject: ${units[0].total} questions</span></span>
  </a>`;
}
function clusterRowHTML(c) {
  const qs = c.questions || [];
  const q = qs.map((x) => state.questions.find((s) => Number(s.id) === Number(x.question_id))).find(Boolean);
  if (!q) return '';
  const years = (c.years || []).slice().sort();
  const span = years.length > 1 ? `${years[0]} to ${years[years.length - 1]}` : years[0] || '';
  return `<a class="row-link" href="${questionHref(q)}">
    <span class="row-count big">${c.count}×</span>
    <span class="row-main">
      <span class="row-title">${esc(cleanStem(c.representative_stem))}</span>
      <span class="row-meta">${esc(span)}</span>
    </span>
    <span class="mark-slot" data-mark-slot="${q.id}">${markDotHTML(q.id)}</span>
    ${icon('right', 'row-chev')}
  </a>`;
}
function homeRepeatsHTML() {
  const an = state.analytics;
  if (!an) {
    return `<section class="panel"><div class="panel-head"><h2>Asked most often</h2></div><div class="panel-sk">${'<div class="sk sk-line w80"></div>'.repeat(5)}</div></section>`;
  }
  // Topics already done drop off, so the list is always what is left to study.
  const open = (an.repeat_clusters || []).filter((c) => !(c.questions || []).some((x) => markOf(x.question_id) === 'done'));
  if (!open.length) return '';
  return `<section class="panel">
    <div class="panel-head"><h2>Asked most often</h2><button class="link" data-do="show-repeated">See all</button></div>
    <div class="rows">${open.slice(0, 6).map(clusterRowHTML).join('')}</div>
  </section>`;
}
function homeProgressHTML() {
  const p = progressOf(state.questions);
  const streak = studyStreak();
  const week = Array.from({ length: 7 }, (_, i) => daysAgo(6 - i));
  return `<section class="panel progress-panel">
    <div class="pp-top">
      ${progressRingHTML(p.pct, 84, 8, `<b>${p.pct}%</b>`)}
      <div class="pp-copy">
        <h2>${p.done} of ${p.total} done</h2>
        <p>${p.done || p.revise ? `${p.revise} to revise` : 'Mark a question Done to track it here.'}</p>
      </div>
    </div>
    <div class="week" role="img" aria-label="${streak} day streak">
      ${week.map((d) => {
        const n = study.days[dayKey(d)] || 0;
        const today = dayKey(d) === dayKey();
        return `<span class="wd${n ? ' on' : ''}${today ? ' today' : ''}" title="${n} studied"><i>${n ? icon('check') : ''}</i>${d.toLocaleDateString('en', { weekday: 'narrow' })}</span>`;
      }).join('')}
      ${streak ? `<span class="streak">${icon('flame')}${streak} day${streak === 1 ? '' : 's'}</span>` : ''}
    </div>
  </section>`;
}
function homeReviseHTML() {
  const list = state.questions.filter((q) => markOf(q.id) === 'revise');
  if (!list.length) return '';
  return `<section class="panel">
    <div class="panel-head"><h2>Revise</h2>${list.length > 4 ? `<button class="link" data-do="show-revise">All ${list.length}</button>` : ''}</div>
    <div class="rows">${list.slice(0, 4).map((q) => questionLinkHTML(q)).join('')}</div>
  </section>`;
}
function homeLearnHTML() {
  const units = learnUnits().slice().sort((a, z) => z.qs - a.qs).slice(0, 6);
  if (!units.length) return '';
  return `<section class="panel">
    <div class="panel-head"><h2>Learn by subject</h2><a class="link" href="#/learn">All ${learnUnits().length}</a></div>
    <div class="tile-grid">${units.map((u) => `<a class="tile tone-${u.tone}" href="${learnHref(u.key)}">
      ${toneIconHTML(u.icon)}<span>${esc(u.name)}</span></a>`).join('')}</div>
  </section>`;
}

/* ------------------------------------------------------------------
   Learn: subjects > topics. The textbooks are sources behind a topic,
   never something to pick from.
   ------------------------------------------------------------------ */
const LEARN_AREAS = [
  ['core', 'Emergency essentials'],
  ['body', 'Body systems'],
  ['people', 'People and special care'],
];
let _topicIndex = { from: null, byKey: new Map(), byChapter: new Map() };
let _learnStats = { version: -1, from: null, units: [], byTopic: new Map() };

function learnHref(unit, key) {
  return `#/learn${unit ? `/${unit}${key ? `/${key}` : ''}` : ''}`;
}
async function fetchLearnUnits() {
  const l = state.learn;
  try {
    l.units = await api('/api/learn');
    l.error = '';
  } catch (err) {
    l.error = err.message;
  }
}
function topicIndex() {
  const units = state.learn.units;
  if (_topicIndex.from !== units) {
    const byKey = new Map();
    const byChapter = new Map();
    (units || []).forEach((u) => u.groups.forEach((g) => g.topics.forEach((t) => {
      const topic = { ...t, unit: u.key, group: g.title };
      byKey.set(t.key, topic);
      t.chapter_ids.forEach((id) => byChapter.set(id, topic));
    })));
    _topicIndex = { from: units, byKey, byChapter };
  }
  return _topicIndex;
}
function topicByKey(key) {
  return topicIndex().byKey.get(key) || null;
}
/* A question belongs to the topic whose source chapter it was traced to */
function topicOfQuestion(q) {
  if (!q || !q.chapter_id || q.top_match_type === 'not_found') return null;
  return topicIndex().byChapter.get(q.chapter_id) || null;
}
/* Subjects with their question totals, plus the past questions of every topic */
function learnStats() {
  const units = state.learn.units;
  if (_learnStats.version === state.qVersion && _learnStats.from === units) return _learnStats;
  const byTopic = new Map();
  state.questions.forEach((q) => {
    const t = topicOfQuestion(q);
    if (!t) return;
    if (!byTopic.has(t.key)) byTopic.set(t.key, []);
    byTopic.get(t.key).push(q);
  });
  byTopic.forEach((list) => list.sort((a, z) => (z.repeat_count || 1) - (a.repeat_count || 1) || (z.year || 0) - (a.year || 0)));
  const list = (units || []).filter((u) => _UNIT_BY_KEY.has(u.key)).map((u) => {
    const topics = u.groups.flatMap((g) => g.topics);
    return {
      ..._UNIT_BY_KEY.get(u.key),
      groups: u.groups,
      topics,
      notes: topics.filter((t) => t.has_notes).length,
      qs: topics.reduce((n, t) => n + (byTopic.get(t.key) || []).length, 0),
    };
  });
  _learnStats = { version: state.qVersion, from: units, units: list, byTopic };
  return _learnStats;
}
function learnUnits() {
  return learnStats().units;
}
function topicQuestions(key) {
  return learnStats().byTopic.get(key) || [];
}
function plural(n, word) {
  return `${n} ${word}${n === 1 ? '' : 's'}`;
}
function toneIconHTML(name, size = '') {
  return `<span class="tone-ic${size ? ` ${size}` : ''}">${icon(name)}</span>`;
}
function openLearn(unit, key) {
  const l = state.learn;
  const topic = topicByKey(key);
  l.unit = topic ? topic.unit : _UNIT_BY_KEY.has(unit) ? unit : '';
  l.key = topic ? key : '';
  if (l.topic && l.topic.key !== l.key) l.topic = null;
  l.showAllQs = false;
}
function learnTopbarCopy() {
  const units = learnUnits();
  const topics = units.reduce((n, u) => n + u.topics.length, 0);
  return { title: 'Learn', sub: topics ? `${units.length} subjects · ${topics} topics` : '' };
}
async function loadLearnTopic() {
  const l = state.learn;
  const key = l.key;
  if (!key || (l.topic && l.topic.key === key)) return;
  try {
    const topic = await api(`/api/learn/${encodeURIComponent(key)}`);
    if (l.key !== key) return;
    l.topic = topic;
    study.last = { type: 'learn', key };
    saveStudy();
  } catch (err) {
    if (l.key !== key) return;
    l.topic = { key, error: err.message };
  }
  if (state.view === 'learn') renderView();
}
function learnView() {
  const l = state.learn;
  if (l.error) {
    return `<section class="view"><div class="empty-list">${icon('alert')}<div>Could not load the topics: ${esc(l.error)}</div><button class="btn" data-do="learn-retry">Try again</button></div></section>`;
  }
  const unit = learnUnits().find((u) => u.key === l.unit);
  // Cards rise in when a screen opens, not each time it is redrawn.
  const here = learnHref(l.unit, l.key);
  const enter = l._shown !== here ? ' enter' : '';
  l._shown = here;
  if (unit && l.key) return learnReaderHTML(unit);
  if (unit) return learnUnitHTML(unit, enter);
  return `<section class="view view-learn${enter}">
    <label class="search learn-search">${icon('search')}<input id="learnSearch" type="search" placeholder="Find a topic" value="${esc(l.search)}" aria-label="Find a topic" autocomplete="off"></label>
    <div id="learnBody">${learnHubHTML()}</div>
  </section>`;
}
function learnHubHTML() {
  const units = learnUnits();
  const term = state.learn.search.trim().toLowerCase();
  if (term) return learnResultsHTML(units, term);
  let i = 0;
  const card = (u) => {
    const read = u.topics.filter((t) => study.read[t.key]).length;
    return `<a class="subject tone-${u.tone}" href="${learnHref(u.key)}" style="--i:${i++}">
      ${toneIconHTML(u.icon)}
      <span class="subject-copy">
        <span class="subject-name">${esc(u.name)}</span>
        <span class="subject-meta">${plural(u.topics.length, 'topic')}${u.qs ? ` · ${plural(u.qs, 'question')}` : ''}</span>
      </span>
      ${icon('right', 'row-chev')}
      ${read ? `<span class="subject-bar" title="${read} of ${u.topics.length} topics read"><i style="width:${(read / u.topics.length) * 100}%"></i></span>` : ''}
    </a>`;
  };
  return `${topTopicsHTML(units)}
    ${LEARN_AREAS.map(([area, title]) => `<section class="learn-area">
      <h2>${title}</h2>
      <div class="subject-grid">${units.filter((u) => u.area === area).map(card).join('')}</div>
    </section>`).join('')}`;
}
/* The topics examiners return to most */
function topTopicsHTML(units) {
  const top = units
    .flatMap((u) => u.topics.map((t) => ({ u, t, n: topicQuestions(t.key).length })))
    .filter((x) => x.n)
    .sort((a, z) => z.n - a.n)
    .slice(0, 6);
  if (top.length < 6) return '';
  return `<section class="learn-area">
    <h2>Most asked in exams</h2>
    <div class="top-topics">${top.map(({ u, t, n }, i) => `<a class="top-topic tone-${u.tone}" href="${learnHref(u.key, t.key)}" style="--i:${i}">
      <span class="tt-rank">${i + 1}</span>
      <span class="tt-title">${esc(t.title)}</span>
      <span class="tt-bar"><i style="--w:${n / top[0].n}"></i></span>
      <span class="tt-n">${n}<small>questions</small></span>
    </a>`).join('')}</div>
  </section>`;
}
function learnResultsHTML(units, term) {
  const toks = term.split(/\s+/);
  const hit = (s) => toks.every((k) => s.toLowerCase().includes(k));
  const found = units
    .map((u) => ({ u, topics: hit(u.name) ? u.topics : u.topics.filter((t) => hit(t.title)) }))
    .filter((x) => x.topics.length);
  if (!found.length) return `<div class="empty-list">${icon('search')}<div>No topic matches “${esc(term)}”.</div></div>`;
  return `<div class="topic-groups">${found.map(({ u, topics }) => topicGroupHTML(u, { title: u.name, icon: u.icon, topics })).join('')}</div>`;
}
function topicGroupHTML(u, g, i = 0) {
  return `<section class="topic-group tone-${u.tone}" style="--i:${i}">
    <h2>${toneIconHTML(g.icon, 'sm')}<span>${esc(g.title)}</span><small>${g.topics.length}</small></h2>
    <div class="topic-list">${g.topics.map((t) => topicRowHTML(u, t)).join('')}</div>
  </section>`;
}
function topicRowHTML(u, t) {
  const n = topicQuestions(t.key).length;
  const read = Boolean(study.read[t.key]);
  return `<a class="topic-row${read ? ' read' : ''}" href="${learnHref(u.key, t.key)}">
    <span class="topic-dot">${read ? icon('check') : ''}</span>
    <span class="topic-title">${esc(t.title)}</span>
    ${t.has_notes ? '<span class="tag">Notes</span>' : ''}
    ${n ? `<span class="topic-qs" title="${plural(n, 'past question')}">${n} Q</span>` : ''}
    ${icon('right', 'row-chev')}
  </a>`;
}
function learnUnitHTML(u, enter) {
  const read = u.topics.filter((t) => study.read[t.key]).length;
  return `<section class="view view-learn${enter}">
    <div class="reader-bar"><button class="btn btn-ghost" data-do="up" data-href="#/learn">${icon('left')}Subjects</button></div>
    <header class="unit-hero tone-${u.tone}">
      ${toneIconHTML(u.icon, 'lg')}
      <div>
        <h1>${esc(u.name)}</h1>
        <p>${plural(u.topics.length, 'topic')}${read ? ` · ${read} read` : ''}${u.qs ? ` · <a class="link" href="${questionsHref(u.key)}">${plural(u.qs, 'past question')}</a>` : ''}</p>
      </div>
      <span class="hero-mark" aria-hidden="true">${icon(u.icon)}</span>
    </header>
    <div class="topic-groups">${u.groups.map((g, i) => topicGroupHTML(u, g, i)).join('')}</div>
  </section>`;
}

/* ------------------------------------------------------------------
   Learn: topic reader
   ------------------------------------------------------------------ */
function mindmapHTML(b) {
  const branches = (b.branches || []).filter((x) => x && x.label);
  if (!branches.length) return '';
  return `<div class="mm">
    ${b.title ? `<div class="fc-header">${icon('diagram')}<span>${esc(b.title)}</span></div>` : ''}
    <div class="mm-map">
      <div class="mm-root">${esc(b.root || b.title || '')}</div>
      <div class="mm-branches">${branches.map((br) => `
        <div class="mm-branch"><div class="mm-label">${esc(br.label)}</div>
        ${(br.items || []).length ? `<ul>${br.items.map((it) => `<li>${formatRichInline(it)}</li>`).join('')}</ul>` : ''}</div>`).join('')}
      </div>
    </div>
  </div>`;
}
const NOTE_BLOCKS = {
  table: aiTableHTML,
  flowchart: (b) => flowchartHTML(b.steps, b.title || 'Flowchart'),
  decision_tree: decisionTreeHTML,
  mindmap: mindmapHTML,
  timeline: timelineHTML,
  drugs: (b) => drugCardsHTML(b.items),
  scoring: scoringHTML,
  figure: figureHTML,
};
/* A drawing made for these notes. The SVG is ours, never a copy of a book figure, and uses the f-* classes
   in study.css so it follows the light and dark themes. scripts/content.py refuses scripts and links in it. */
function figureHTML(b) {
  if (!b || !/^<svg[\s>]/.test(String(b.svg || '').trim())) return '';
  return `<figure class="fig">
    ${b.title ? `<div class="fc-header">${icon('diagram')}<span>${esc(b.title)}</span></div>` : ''}
    <div class="fig-art" role="img" aria-label="${esc(b.alt || b.title || 'Diagram')}">${b.svg}</div>
    ${b.caption ? `<figcaption>${formatRichInline(b.caption)}</figcaption>` : ''}
  </figure>`;
}
function guidelineChangesHTML(items) {
  if (!Array.isArray(items) || !items.length) return '';
  return `<div class="recall-block changes">
    <div class="fc-header">${icon('refresh')}<span>What has changed since the books</span></div>
    ${items.map((g) => `<div class="change">
      <h5>${esc(g.topic || '')}</h5>
      <p><b>Books</b><span>${formatRichInline(g.book || '')}</span></p>
      <p class="now"><b>Now</b><span>${formatRichInline(g.now || '')}${g.source ? ` ${formatRichInline(`[${g.source}]`)}` : ''}</span></p>
    </div>`).join('')}
  </div>`;
}
function noteSectionsHTML(sections, prefix = 'sec') {
  return (sections || []).map((s, i) => `<div class="ans-sec" id="${prefix}-${i}">
      ${s.heading ? `<div class="ans-sec-head"><h4>${esc(s.heading)}</h4></div>` : ''}
      ${(s.bullets || []).length ? `<ul>${s.bullets.map((b) => `<li>${formatRichInline(b)}</li>`).join('')}</ul>` : ''}
      ${(s.blocks || []).length ? `<div class="ans-inline-visuals">${s.blocks.map((b) => (NOTE_BLOCKS[b.type] ? NOTE_BLOCKS[b.type](b) : '')).join('')}</div>` : ''}
    </div>`).join('');
}
function noteHTML(n) {
  const recall = [guidelineChangesHTML(n.guideline_changes), mnemonicsHTML(n.mnemonics), trapsHTML(n.traps), pearlsHTML(n.pearls)].join('');
  return `<article class="note ans-flow">
    ${n.summary ? `<div class="core"><div class="cl">Bottom line</div>${formatRichInline(n.summary)}</div>` : ''}
    ${(n.quick_revision || []).length ? `<div class="quick-rev-box"><div class="qr-head">${icon('zap')}<span>Quick revision</span></div><ul class="qr-list">${n.quick_revision.map((x) => `<li>${formatRichInline(x)}</li>`).join('')}</ul></div>` : ''}
    ${noteSectionsHTML(n.sections)}
    ${recall ? `<div class="ans-recall-inline" id="sec-recall">${recall}</div>` : ''}
    ${noteSourcesHTML(n.sources)}
  </article>`;
}
function noteSourcesHTML(items) {
  if (!Array.isArray(items) || !items.length) return '';
  return `<details class="card note-sources"><summary><span class="card-title">${icon('book')}Sources</span><span class="sources-summary">${items.length}</span>${icon('chevron')}</summary>
    <ol>${items.map((x) => `<li><b>${esc(x.tag)}</b> ${esc(x.detail || '')}${/^https:\/\//.test(x.url || '') ? ` <a class="link" href="${esc(x.url)}" target="_blank" rel="noopener">Open</a>` : ''}</li>`).join('')}</ol>
  </details>`;
}
function pearlsHTML(items) {
  if (!Array.isArray(items) || !items.length) return '';
  return `<div class="pearls"><h4>${icon('zap')}Exam pearls</h4><ul>${items.map((p) => `<li>${formatRichInline(p)}</li>`).join('')}</ul></div>`;
}
function learnReaderHTML(u) {
  const l = state.learn;
  const idx = u.topics.findIndex((t) => t.key === l.key);
  const meta = topicByKey(l.key);
  const loaded = l.topic && l.topic.key === l.key ? l.topic : null;
  const notes = loaded && loaded.notes;
  const qs = topicQuestions(meta.key);
  const p = progressOf(qs);
  const repeated = qs.filter((q) => Number(q.repeat_count || 1) >= 2).length;
  const isRead = Boolean(study.read[meta.key]);
  const shown = l.showAllQs ? qs : qs.slice(0, 8);
  const toc = notes ? [...(notes.sections || []).map((s, i) => [`sec-${i}`, s.heading]), ...(notes.mnemonics || notes.traps || notes.pearls ? [['sec-recall', 'Recall']] : []), ...(qs.length ? [['sec-pyq', 'Past questions']] : [])] : [];
  const step = (t, dir) => t ? `<a class="step ${dir}" href="${learnHref(u.key, t.key)}">${icon(dir === 'prev' ? 'left' : 'right')}<span><small>${dir === 'prev' ? 'Previous' : 'Next'}</small>${esc(t.title)}</span></a>` : '<span></span>';

  return `<section class="view view-reader tone-${u.tone}${toc.length > 2 ? ' has-toc' : ''}">
    <div class="reader-bar">
      <button class="btn btn-ghost" data-do="up" data-href="${learnHref(u.key)}">${icon('left')}${esc(u.name)}</button>
      ${notes ? `<button class="mark-btn done${isRead ? ' on' : ''}" data-do="read" data-key="${esc(meta.key)}" aria-pressed="${isRead}">${icon('check')}<span>${isRead ? 'Read' : 'Mark as read'}</span></button>` : ''}
    </div>
    ${toc.length > 2 ? `<nav class="toc" aria-label="On this page">${toc.map(([id, t]) => `<button data-do="jump" data-to="${id}">${esc(t)}</button>`).join('')}</nav>` : ''}
    <div class="reader-col">
      <header class="reader-head">
        ${toneIconHTML(u.icon, 'lg')}
        <div>
          <h1>${esc(meta.title)}</h1>
          <p>${esc(meta.group)}${qs.length ? ` · ${plural(qs.length, 'past question')}` : ''}${repeated ? ` · ${repeated} repeated` : ''}</p>
        </div>
      </header>
      ${!loaded ? '<div class="sk sk-line w80"></div><div class="sk sk-line w60"></div><div class="sk sk-block"></div>'
        : loaded.error ? `<div class="empty-list">${icon('alert')}<div>${esc(loaded.error)}</div></div>`
        : notes ? noteHTML(notes)
        : `<div class="soon">${icon('bookOpen')}<div><b>Notes for this topic are not ready yet</b>${qs.length ? '<span>Practise its past questions below.</span>' : ''}</div></div>`}
      ${qs.length ? `<section class="panel" id="sec-pyq">
        <div class="panel-head"><h2>Past questions</h2><span class="panel-sub">${p.done ? `${p.done} of ${p.total} done` : `${p.total}`}</span></div>
        <div class="rows">${shown.map((q) => questionLinkHTML(q, { topic: meta.key })).join('')}</div>
        ${qs.length > shown.length ? `<button class="more" data-do="more-qs">Show all ${qs.length}</button>` : ''}
      </section>` : loaded && !loaded.error ? '<p class="learn-hint">No past question is linked to this topic yet.</p>' : ''}
      <div class="steps">${step(u.topics[idx - 1], 'prev')}${step(u.topics[idx + 1], 'next')}</div>
    </div>
  </section>`;
}

/* ------------------------------------------------------------------
   Stored answer on the question page
   ------------------------------------------------------------------ */
function storedAnswerHTML(q, detail) {
  const a = detail.answer;
  const topic = topicOfQuestion(q);
  const notes = topic && topic.has_notes ? topic : null;
  const notesLink = notes ? `<a class="notes-link" href="${learnHref(notes.unit, notes.key)}">${icon('bookOpen')}<span>Notes: ${esc(notes.title)}</span>${icon('right')}</a>` : '';
  if (!a) {
    return `<div class="soon">${icon('clock')}<div><b>The answer is not ready yet</b></div></div>${notesLink}`;
  }
  return `<section class="card ans-stored">
    <div class="ans-top"><h2>Answer</h2>
      <button class="btn btn-sm btn-ghost" data-action="open-quiz" data-qid="${q.id}">${icon('target')}Quiz</button></div>
    <article class="ans-flow">
      <p class="ans-open">${formatRichInline(a.opening)}</p>
      ${noteSectionsHTML(a.sections, 'ans')}
      ${(a.traps || []).length ? `<div class="ans-recall-inline">${trapsHTML(a.traps)}</div>` : ''}
    </article>
  </section>${notesLink}`;
}

/* ------------------------------------------------------------------
   Doubt chat: opens beside the answer or the notes on screen
   ------------------------------------------------------------------ */
const doubt = { open: false, busy: false, chats: {} };
const DOUBT_STARTERS = ['Explain this in simple words', 'What are the must-write points?', 'What could the examiner ask next?'];

/* What the student is reading, or null when there is nothing checked to answer from */
function doubtContext() {
  if (!state.aiStatus || !state.aiStatus.enabled) return null;
  if (state.view === 'learn') {
    const l = state.learn;
    return l.key && l.topic && l.topic.key === l.key && l.topic.notes
      ? { id: `t:${l.key}`, topic: l.key, about: topicByKey(l.key).title } : null;
  }
  if (state.view !== 'bank' || (window.innerWidth <= 860 && !state.mobileDetailOpen)) return null;
  const q = state.questions.find((x) => Number(x.id) === Number(state.selectedId));
  const detail = q && state.detailCache[q.id];
  if (!detail) return null;
  const topic = topicOfQuestion(q);
  if (!detail.answer && !(topic && topic.has_notes)) return null;
  return { id: `q:${q.id}`, question_id: q.id, topic: topic ? topic.key : '', about: splitStem(q.stem).ask };
}
function doubtTextHTML(text) {
  return String(text).split(/\n{2,}/).map((para) => {
    const lines = para.split('\n').filter((x) => x.trim());
    const bullet = /^\s*(?:[-*•]|\d+[.)])\s+/;
    let html = '';
    let items = [];
    const flush = () => { if (items.length) html += `<ul>${items.map((x) => `<li>${formatRichInline(x)}</li>`).join('')}</ul>`; items = []; };
    lines.forEach((l) => {
      if (bullet.test(l)) items.push(l.replace(bullet, ''));
      else { flush(); html += `<p>${formatRichInline(l.replace(/^#+\s*/, ''))}</p>`; }
    });
    flush();
    return html;
  }).join('');
}
function renderDoubt() {
  const root = $('#doubtRoot');
  if (!root) return;
  const ctx = state.view === 'bank' && !$('#qdetail') ? null : doubtContext();
  root.dataset.view = state.view;
  if (!ctx) { root.innerHTML = ''; delete root.dataset.id; return; }
  if (!doubt.open) {
    root.dataset.id = '';
    root.innerHTML = `<button class="doubt-fab" data-do="doubt-open">${icon('chat')}<span>Ask a doubt</span></button>`;
    return;
  }
  if (root.dataset.id !== ctx.id) {
    root.dataset.id = ctx.id;
    root.innerHTML = `<aside class="doubt" role="dialog" aria-label="Ask a doubt">
      <header><div><b>Ask a doubt</b><span>${esc(ctx.about)}</span></div>
        <button class="icon-btn" data-do="doubt-close" aria-label="Close">${icon('x')}</button></header>
      <div class="doubt-log" id="doubtLog" aria-live="polite"></div>
      <form class="doubt-form" id="doubtForm">
        <textarea id="doubtInput" rows="1" maxlength="600" placeholder="Type your doubt" aria-label="Your doubt"></textarea>
        <button class="doubt-send" aria-label="Send">${icon('send')}</button>
      </form>
      <p class="doubt-note">Replies can be wrong. Do not type patient details.</p>
    </aside>`;
  }
  renderDoubtLog(ctx);
}
function renderDoubtLog(ctx = doubtContext()) {
  const log = $('#doubtLog');
  if (!log || !ctx) return;
  const msgs = doubt.chats[ctx.id] || [];
  const last = msgs[msgs.length - 1];
  log.innerHTML = msgs.length
    ? msgs.map((m) => `<div class="msg ${m.role}${m.error ? ' error' : ''}">${m.role === 'user' ? esc(m.text) : doubtTextHTML(m.text)}</div>`).join('')
      + (doubt.busy === ctx.id ? '<div class="msg assistant typing" aria-label="Writing"><i></i><i></i><i></i></div>' : '')
    : `<div class="starters">${DOUBT_STARTERS.map((t) => `<button data-do="doubt-ask" data-text="${esc(t)}">${esc(t)}</button>`).join('')}</div>`;
  // Show a new reply from its first line; keep the student's own message in view while waiting.
  const el = log.lastElementChild;
  if (last && el) log.scrollTop = last.role === 'assistant' && !doubt.busy ? el.offsetTop - 60 : log.scrollHeight;
}
async function askDoubt(text) {
  const ctx = doubtContext();
  text = text.trim();
  if (!ctx || !text || doubt.busy) return;
  const msgs = (doubt.chats[ctx.id] = (doubt.chats[ctx.id] || []).filter((m) => !m.error));
  msgs.push({ role: 'user', text });
  doubt.busy = ctx.id;
  renderDoubtLog(ctx);
  try {
    const res = await api('/api/doubt', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question_id: ctx.question_id || null, topic: ctx.topic, messages: msgs.slice(-7).map(({ role, text: t }) => ({ role, text: t.slice(0, 4000) })) }),
    });
    msgs.push({ role: 'assistant', text: res.text });
  } catch (err) {
    msgs.push({ role: 'assistant', text: err.message, error: true });
  }
  doubt.busy = false;
  renderDoubtLog();
}
function closeDoubt() {
  doubt.open = false;
  renderDoubt();
  const fab = $('.doubt-fab');
  if (fab) fab.focus();
}

/* ------------------------------------------------------------------
   Global search
   ------------------------------------------------------------------ */
const search = { open: false, term: '', back: null };

function openSearch() {
  search.open = true;
  search.back = document.activeElement;
  $('#searchOverlay').classList.add('open');
  $('#searchBox').innerHTML = `
    <div class="sr-head">${icon('search')}<input id="searchInput" type="search" placeholder="Search questions and topics" value="${esc(search.term)}" autocomplete="off" aria-label="Search everything">
      <button class="btn btn-ghost btn-sm" data-do="search-close">Close</button></div>
    <div class="sr-list" id="searchResults"></div>`;
  renderSearchResults();
  const inp = $('#searchInput');
  inp.focus();
  inp.select();
}
function closeSearch() {
  search.open = false;
  $('#searchOverlay').classList.remove('open');
  if (search.back && document.contains(search.back)) search.back.focus();
}
function renderSearchResults() {
  const box = $('#searchResults');
  if (!box) return;
  const toks = search.term.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (!toks.length) {
    box.innerHTML = `<p class="sr-hint">Try a condition, a drug or a topic.</p>`;
    return;
  }
  const has = (s) => toks.every((t) => s.includes(t));
  const units = CURRICULUM_UNITS.filter((u) => has(u.name.toLowerCase())).slice(0, 4);
  const topics = learnUnits()
    .flatMap((u) => u.topics.map((t) => ({ u, t })))
    .filter(({ t }) => has(t.title.toLowerCase()))
    .slice(0, 6);
  const all = state.questions.filter((q) => has(q._hay)).sort((a, z) => (z.repeat_count || 1) - (a.repeat_count || 1));
  const group = (title, html) => (html ? `<h3>${title}</h3><div class="rows">${html}</div>` : '');
  box.innerHTML =
    group('Question sets', units.map((u) => `<a class="row-link" href="${questionsHref(u.key)}">${icon(u.icon)}<span class="row-main"><span class="row-title">${esc(u.name)}</span></span>${icon('right', 'row-chev')}</a>`).join('')) +
    group('Learn', topics.map(({ u, t }) => `<a class="row-link" href="${learnHref(u.key, t.key)}">${icon(u.icon)}<span class="row-main"><span class="row-title">${esc(t.title)}</span><span class="row-meta">${esc(u.name)}</span></span>${icon('right', 'row-chev')}</a>`).join('')) +
    group(`Questions · ${all.length}`, all.slice(0, 30).map((q) => questionLinkHTML(q)).join('')) ||
    `<p class="sr-hint">Nothing matches “${esc(search.term)}”. <a href="#/find">Find its source in the books</a></p>`;
}

/* ------------------------------------------------------------------
   Question list: study filter chips
   ------------------------------------------------------------------ */
function studyChipsInnerHTML() {
  const cur = state.bank.study;
  const chip = (val, label) => `<button class="sub-chip${cur === val ? ' on' : ''}" data-do="study-filter" data-val="${val}" aria-pressed="${cur === val}">${label}</button>`;
  return `${chip('all', 'All')}${chip('todo', 'To do')}${chip('revise', 'Revise')}${chip('done', 'Done')}
    <button class="sub-chip${state.bank.repeated ? ' on' : ''}" data-do="toggle-repeated" aria-pressed="${state.bank.repeated}">${icon('repeat')}Repeated</button>`;
}
function rerenderBankList() {
  state._filteredCache.key = '';
  state.bankLimit = 80;
  state.mobileDetailOpen = false;
  renderView();
}

/* ------------------------------------------------------------------
   Events
   ------------------------------------------------------------------ */
document.addEventListener('click', (e) => {
  if (e.target === $('#searchOverlay')) { closeSearch(); return; }
  const el = e.target.closest('[data-do]');
  if (!el) return;
  const { do: act, val, qid } = el.dataset;
  if (act === 'search') openSearch();
  else if (act === 'doubt-open') {
    doubt.open = true;
    renderDoubt();
    if (window.innerWidth > 860) $('#doubtInput').focus();
  } else if (act === 'doubt-close') closeDoubt();
  else if (act === 'doubt-ask') askDoubt(el.dataset.text);
  else if (act === 'search-close') closeSearch();
  else if (act === 'up') goUp(el.dataset.href);
  else if (act === 'mark') setMark(Number(qid), val);
  else if (act === 'read') {
    const k = el.dataset.key;
    if (study.read[k]) { delete study.read[k]; saveStudy(); }
    else { study.read[k] = 1; noteActivity(); }
    const on = Boolean(study.read[k]);
    el.classList.toggle('on', on);
    el.setAttribute('aria-pressed', String(on));
    el.querySelector('span').textContent = on ? 'Read' : 'Mark as read';
  } else if (act === 'study-filter') {
    state.bank.study = val;
    rerenderBankList();
  } else if (act === 'toggle-repeated') {
    state.bank.repeated = !state.bank.repeated;
    rerenderBankList();
  } else if (act === 'show-revise') {
    resetQuestionFilters();
    state.bank.study = 'revise';
    state.bankMode = 'list';
    setView('bank');
  } else if (act === 'show-repeated') {
    resetQuestionFilters();
    state.bank.repeated = true;
    state.bank.sort = 'repeated';
    state.bankMode = 'list';
    setView('bank');
  } else if (act === 'learn-retry') {
    // Questions are grouped by topic, so both are drawn again.
    fetchLearnUnits().then(() => { state.qVersion += 1; renderView(); });
  } else if (act === 'more-qs') {
    state.learn.showAllQs = true;
    renderView();
  } else if (act === 'jump') {
    const t = document.getElementById(el.dataset.to);
    if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
});
document.addEventListener('submit', (e) => {
  if (e.target.id !== 'doubtForm') return;
  e.preventDefault();
  if (doubt.busy) return;
  const box = $('#doubtInput');
  askDoubt(box.value);
  box.value = '';
  box.style.height = '';
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'doubtInput') {
    e.target.style.height = 'auto';
    e.target.style.height = `${Math.min(e.target.scrollHeight, 130)}px`;
  }
  if (e.target.id === 'searchInput') {
    search.term = e.target.value;
    renderSearchResults();
  }
  if (e.target.id === 'learnSearch') {
    state.learn.search = e.target.value;
    $('#learnBody').innerHTML = learnHubHTML();
  }
});
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    if (search.open) closeSearch();
    else openSearch();
    return;
  }
  if (e.target.id === 'doubtInput' && e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    $('#doubtForm').requestSubmit();
    return;
  }
  if (e.key === 'Escape' && doubt.open && !search.open) { closeDoubt(); return; }
  if (!search.open) return;
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp' || (e.key === 'Enter' && e.target.id === 'searchInput')) {
    const links = $$('#searchResults a');
    if (!links.length) return;
    e.preventDefault();
    if (e.key === 'Enter') { links[0].click(); return; }
    const i = links.indexOf(document.activeElement);
    const to = e.key === 'ArrowDown' ? i + 1 : i - 1;
    if (to < 0) $('#searchInput').focus();
    else if (links[to]) links[to].focus();
  }
});
