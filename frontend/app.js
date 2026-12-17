'use strict';

/* ==================================================================
   PYQ Source Tracer — Frontend Application
   ================================================================== */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[c]));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

const BOOK_PALETTE = ['#0E7C6B', '#3B5BDB', '#9C4221', '#5F3DC4', '#0B7285', '#2B8A3E'];

const ICONS = {
  search: '<circle cx="11" cy="11" r="7"/><path d="M16.6 16.6 21 21"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon: '<path d="M20.5 13.2A8.5 8.5 0 1 1 10.8 3.5a6.8 6.8 0 0 0 9.7 9.7z"/>',
  book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
  chart: '<path d="M3 3v18h18"/><path d="M7 16v-5M12 16V7M17 16v-8"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  grid: '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="3.5" cy="6" r="1"/><circle cx="3.5" cy="12" r="1"/><circle cx="3.5" cy="18" r="1"/>',
  sparkles: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
  left: '<path d="M15 18l-6-6 6-6"/>',
  right: '<path d="m9 18 6-6-6-6"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  checkCircle: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
  alert: '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.1"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-2.6-6.4"/><path d="M21 3v6h-6"/>',
  maximize: '<path d="M8 3H5a2 2 0 0 0-2 2v3M16 3h3a2 2 0 0 1 2 2v3M8 21H5a2 2 0 0 1-2-2v-3M16 21h3a2 2 0 0 0 2-2v-3"/>',
  minimize: '<path d="M8 3v3a2 2 0 0 1-2 2H3M16 3v3a2 2 0 0 0 2 2h3M8 21v-3a2 2 0 0 0-2-2H3M16 21v-3a2 2 0 0 1 2-2h3"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>',
  image: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9" r="1.6"/><path d="m21 16-5-5-8 8"/>',
  trash: '<path d="M4 7h16M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M6 7l1 13a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1l1-13"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  file: '<path d="M14 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7z"/><path d="M14 2v5h5M9 13h6M9 17h4"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.5v.1"/>',
  highlight: '<path d="m9 11-4 4a2.1 2.1 0 0 0 3 3l4-4"/><path d="m14 4 6 6-8 8-6-6z"/><path d="m12 6 6 6"/>',
  repeat: '<path d="M17 2l4 4-4 4"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
  zap: '<path d="M13 2 4 14h6l-1 8 9-12h-6z"/>',
  arrowRight: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  bookOpen: '<path d="M2 5h7a3 3 0 0 1 3 3v13a3 3 0 0 0-3-3H2z"/><path d="M22 5h-7a3 3 0 0 0-3 3v13a3 3 0 0 1 3-3h7z"/>',
  scan: '<path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/><path d="M7 12h10"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  sliders: '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
  diagram: '<rect x="3" y="3" width="6" height="6" rx="1.5"/><rect x="15" y="3" width="6" height="6" rx="1.5"/><rect x="9" y="15" width="6" height="6" rx="1.5"/><path d="M6 9v2a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V9M12 13v2"/>',
  lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
};
function icon(name, cls = '') {
  const p = ICONS[name] || ICONS.info;
  return `<svg class="ic ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
}

const state = {
  view: 'bank',
  theme: localStorage.getItem('pyq-theme') || 'day',
  booting: true,
  railCollapsed: false,
  sourcesExpanded: {},
  editingAnswer: {},
  editingSource: {},
  lightbox: null,
  mobileDetailOpen: false,
  mobileFiltersOpen: false,
  bank: { search: '', paper: 'all', status: 'all', domain: 'all', repeated: false, sort: 'paper' },
  bankLimit: 80,
  qVersion: 0,
  _filteredCache: { key: '', items: [] },
  selectedId: null,
  detailReqSeq: 0,
  detailLoading: false,
  detailCache: {},
  answerLoading: {},
  deepLoading: {},
  tracing: {},
  batchRunning: false,
  stats: null,
  aiStatus: { enabled: false, primary_provider: 'none', primary_model: '', fallback_models: [] },
  books: [],
  papers: [],
  questions: [],
  heatmapCache: {},
  selectedBookId: null,
  bookSort: 'yield',
  analytics: null,
  job: { running: false, phase: 'idle', message: '', progress: 0, total: 0, last_error: '' },
  taskPanelOpen: false,
  pollTimer: null,
  dock: {
    open: false,
    bookId: null,
    page: 1,
    zoom: 1,
    highlights: true,
    full: false,
    sourceQ: null,
    sourceRank: null,
    boxes: [],
    focusedAspect: null,
    focusedBoxes: [],
    aspectHits: [],
    imgLoading: true,
    imgError: false,
    pagePyqs: null,
    shouldScrollHl: false,
    isSsc: false,
  },
  lookup: {
    tab: 'paste',
    text: '',
    bookId: 'all',
    loading: false,
    result: null,
    ocrText: '',
    ocrName: '',
    saved: false,
  },
  ssc: {
    loaded: false,
    loading: false,
    books: [],
    booksDir: '',
    notes: [],
    selectedNoteId: null,
    detailCache: {},
    subtab: 'notes',
    filters: { search: '', bookId: 'all', mastery: 'all' },
    gen: { bookId: '', pageSpec: '', usePrinted: false, extraFocus: '', generating: false },
    uploading: false,
    editing: null,
    mcqAnswers: {},
    cardIdx: 0,
    cardFlipped: false,
    cardHint: false,
    customSaving: false,
    customCardOpen: false,
    newCard: { front: '', back: '', hint: '' },
  },
  libraryOpen: false,
  auth: { checked: false, required: false, unlocked: true, role: 'admin', has_admin_login: false, sscEnabled: false, error: '', busy: false },
  lastRevision: 0,
  revTimer: null,
  lastWriteAt: 0,
};

function isAdmin() {
  return state.auth.role === 'admin';
}

/* ------------------------------------------------------------------
   API Helpers
   ------------------------------------------------------------------ */
async function api(url, opts = {}) {
  const res = await fetch(url, opts);
  const ct = res.headers.get('content-type') || '';
  const data = ct.includes('application/json') ? await res.json() : await res.text();
  if (res.status === 401 && !url.startsWith('/api/auth/')) {
    state.auth.unlocked = false;
    state.auth.role = 'visitor';
    stopRevisionPolling();
    renderAuthGate();
  }
  if (!res.ok) {
    const msg = (data && (data.detail || data.message)) || `Request failed (${res.status})`;
    throw new Error(msg);
  }
  return data;
}

/* ------------------------------------------------------------------
   Data Normalization Helpers
   ------------------------------------------------------------------ */
function bookColor(bookId) {
  const idx = state.books.findIndex((b) => Number(b.id) === Number(bookId));
  return BOOK_PALETTE[Math.max(0, idx) % BOOK_PALETTE.length];
}
function bookById(id) {
  return state.books.find((b) => Number(b.id) === Number(id)) || null;
}
function sscBookById(id) {
  return (state.ssc.books || []).find((b) => Number(b.id) === Number(id)) || null;
}
function bookShortTitle(title) {
  if (!title) return 'Textbook';
  return title.split(':')[0].split('(')[0].trim().slice(0, 32);
}
function printedPageFor(book, pdfPage) {
  if (!book) return String(pdfPage);
  const p = Number(pdfPage) + Number(book.page_offset || 0);
  return p > 0 ? String(p) : String(pdfPage);
}
function statusOf(q) {
  if (!q.top_match_type) return 'untraced';
  if (q.top_match_type === 'not_found') return 'notinbooks';
  const pct = certaintyPct(q);
  return pct >= 75 ? 'matched' : 'uncertain';
}
function statusLabel(q) {
  return { matched: 'Matched', uncertain: 'Uncertain', notinbooks: 'Not in Books', untraced: 'Untraced' }[statusOf(q)];
}
function statusClass(q) {
  return { matched: 'ok', uncertain: 'warn', notinbooks: 'bad', untraced: 'muted' }[statusOf(q)];
}
function certaintyPct(q) {
  if (!q.top_match_type || q.top_match_type === 'not_found') return 0;
  return Math.round((Number(q.top_confidence) || 0) * 100);
}
function certClass(pct) {
  if (pct >= 75) return 'ok';
  if (pct >= 45) return 'warn';
  return pct > 0 ? 'bad' : 'none';
}
function matchLabel(pct, matchType) {
  if (!matchType) return 'Not traced yet';
  if (matchType === 'not_found') return 'No match in books';
  if (pct >= 90) return 'Exact textbook match';
  if (pct >= 75) return 'Closely paraphrased match';
  return 'Uncertain match';
}
function qPaperKey(q) {
  if (!q.paper_id) return 'saved';
  return String(q.paper_id);
}
function qPaperLabel(q) {
  if (!q.paper_id) return 'Saved lookup';
  if (q.paper_name) return q.paper_name;
  const parts = [];
  if (q.exam_name) parts.push(q.exam_name);
  if (q.year) parts.push(String(q.year));
  return parts.join(' · ') || q.paper_filename || `Paper ${q.paper_id}`;
}
function qMarksNum(q) {
  if (q.marks !== null && q.marks !== undefined && !Number.isNaN(Number(q.marks))) return Number(q.marks);
  const m = String(q.marks_label || '').match(/\d+(?:\.\d+)?/);
  return m ? Number(m[0]) : 0;
}
function qMarksDisplay(q) {
  if (q.marks_label) return `${q.marks_label} marks`;
  if (q.marks) return `${q.marks} marks`;
  return q.question_type === 'mcq' ? 'MCQ' : 'Subjective';
}
function qPrimaryDomain(q) {
  return (q.domains && q.domains[0]) || 'General / Core';
}
function highlightTerms(text, terms) {
  let out = esc(text || '');
  const uniq = [...new Set((terms || []).filter((t) => t && t.length >= 3))].sort((a, b) => b.length - a.length);
  uniq.slice(0, 14).forEach((term) => {
    const safe = term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    try {
      out = out.replace(new RegExp(`\\b(${safe})\\b`, 'gi'), '<mark>$1</mark>');
    } catch (_) {}
  });
  return out;
}

/* ------------------------------------------------------------------
   Theme & Toasts
   ------------------------------------------------------------------ */
function renderTheme() {
  document.documentElement.setAttribute('data-theme', state.theme);
  const el = $('#themeIcon');
  if (el) el.innerHTML = icon(state.theme === 'day' ? 'moon' : 'sun');
}
function toggleTheme() {
  document.documentElement.classList.add('theme-switching');
  state.theme = state.theme === 'day' ? 'night' : 'day';
  localStorage.setItem('pyq-theme', state.theme);
  renderTheme();
  setTimeout(() => document.documentElement.classList.remove('theme-switching'), 360);
}
function toast(msg, opts = {}) {
  const wrap = $('#toasts');
  if (!wrap) return;
  const el = document.createElement('div');
  el.className = 'toast ' + (opts.kind || '');
  el.innerHTML = `${icon(opts.icon || 'checkCircle')}<div>${msg}</div>${
    opts.action ? `<button class="toast-action">${esc(opts.action.label)}</button>` : ''
  }`;
  let dismissed = false;
  const dismiss = () => {
    if (dismissed) return;
    dismissed = true;
    el.classList.add('out');
    setTimeout(() => el.remove(), 260);
  };
  if (opts.action) {
    el.querySelector('.toast-action').addEventListener('click', () => {
      opts.action.fn();
      dismiss();
    });
  }
  wrap.appendChild(el);
  setTimeout(dismiss, opts.duration || 3600);
}

/* ------------------------------------------------------------------
   Shell Navigation & Live Status
   ------------------------------------------------------------------ */
const NAV = [
  { id: 'bank', label: 'Question Bank', icon: 'grid', title: 'Question Bank', sub: 'Every exam question traced cleanly to its textbook passage' },
  { id: 'lookup', label: 'Quick Lookup', icon: 'search', title: 'Quick Lookup', sub: 'Put your question or screenshot — find its book source and add to PYQs' },
  { id: 'analytics', label: 'Exam Insights', icon: 'chart', title: 'Exam Insights', sub: 'Papers, domains, repeated concepts and library coverage' },
  { id: 'ssc', label: 'SSC Studio', icon: 'bookOpen', title: 'SSC CGL Study Studio', sub: 'Local-only exhaustive notes, memory tricks, Tier 2 traps, quiz & flashcards', localOnly: true },
];

function activeNavItems() {
  return NAV.filter((n) => !n.localOnly || state.auth.sscEnabled);
}

function renderNav() {
  const counts = {
    bank: state.questions.length,
    lookup: '',
    analytics: '',
    ssc: state.ssc.notes.length ? state.ssc.notes.length : '',
  };
  $('#mainNav').innerHTML = activeNavItems().map(
    (n) => `
    <button class="nav-item ${state.view === n.id ? 'active' : ''}" data-action="nav" data-nav="${n.id}" title="${n.label}">
      ${icon(n.icon)}<span class="nav-label-text">${n.label}</span>
      ${counts[n.id] !== '' ? `<span class="count">${counts[n.id]}</span>` : ''}
    </button>`
  ).join('');
}

function renderTopbar() {
  const items = activeNavItems();
  const n = items.find((x) => x.id === state.view) || items[0];
  $('#topTitle').textContent = n.title;
  $('#topSub').textContent = n.sub;
  const admin = isAdmin();
  const syncBtn = $('#syncTopBtn');
  const libBtn = $('#libraryBtn');
  const tBtn = $('#taskBtn');
  if (syncBtn) syncBtn.style.display = admin ? '' : 'none';
  if (libBtn) libBtn.style.display = admin ? '' : 'none';
  if (tBtn) tBtn.style.display = admin ? '' : 'none';
}

function renderRail() {
  const total = state.questions.length;
  const matched = state.questions.filter((q) => q.top_match_type && q.top_match_type !== 'not_found').length;
  const pct = total ? Math.round((matched / total) * 100) : 0;
  $('#railCov').textContent = total ? `${pct}%` : '—';
  $('#railCovBar').style.width = `${pct}%`;
  $('#railCovSub').textContent = total ? `${matched} of ${total} questions traced` : 'Add PYQ PDFs to begin';

  const foot = $('#railFoot');
  if (foot) {
    const ai = state.aiStatus;
    const roleTag = isAdmin() ? 'Admin' : 'Shared Editor';
    foot.innerHTML = ai && ai.enabled
      ? `<span class="ai-dot"></span><span>${roleTag} · ${esc(ai.primary_model || ai.primary_provider)}</span>`
      : `<span class="ai-dot off"></span><span>${roleTag} · AI off</span>`;
  }
}

function renderJobUI() {
  const j = state.job || {};
  const running = Boolean(j.running);
  const dot = $('#taskDot');
  if (dot) dot.style.display = running ? '' : 'none';
  const live = $('#taskPopLive');
  if (live) live.className = running ? 'live' : 'live idle';

  const pct = j.total > 0 ? Math.min(100, Math.round((j.progress / j.total) * 100)) : running ? 35 : 100;
  const rowHtml = j.message || running || j.last_error
    ? `<div class="task-row">
        <div class="task-top">
          <span class="task-name">${esc(j.phase && j.phase !== 'idle' ? j.phase.toUpperCase() : 'Background job')}</span>
          <span class="task-state ${running ? 'running' : 'done'}">${running ? 'Running' : j.last_error ? 'Error' : 'Done'}</span>
        </div>
        <div class="task-step">${esc(j.last_error || j.message || 'Ready')}</div>
        ${running ? `<div class="task-bar"><i style="width:${pct}%"></i></div>` : ''}
      </div>`
    : `<div class="task-empty">No active background tasks.</div>`;

  const popBody = $('#taskPopBody');
  if (popBody) popBody.innerHTML = rowHtml;

  const syncBtn = $('#syncTopBtn');
  const syncLbl = $('#syncTopLabel');
  const untraced = state.questions.filter((q) => !q.top_match_type).length;
  if (syncBtn) {
    syncBtn.classList.toggle('syncing', running);
    syncBtn.disabled = running;
  }
  if (syncLbl) {
    syncLbl.textContent = running
      ? j.total > 0
        ? `Syncing ${j.progress}/${j.total}`
        : 'Syncing…'
      : untraced > 0
      ? `Sync (${untraced} new)`
      : 'Sync';
  }
}

function startJobPolling() {
  if (state.pollTimer) return;
  state.pollTimer = setInterval(async () => {
    try {
      const snap = await api('/api/jobs/status');
      const wasRunning = state.job.running;
      state.job = snap;
      renderJobUI();
      if (wasRunning && !snap.running) {
        stopJobPolling();
        if (snap.last_error) {
          toast(esc(snap.last_error), { kind: 'bad', icon: 'alert', duration: 5000 });
        } else {
          toast(esc(snap.message || 'Background task finished'), { icon: 'checkCircle' });
        }
        await reloadLibraryData();
      }
    } catch (_) {
      stopJobPolling();
    }
  }, 1500);
}

function stopJobPolling() {
  if (state.pollTimer) {
    clearInterval(state.pollTimer);
    state.pollTimer = null;
  }
}

function setView(v) {
  if (v === 'ssc' && !state.auth.sscEnabled) v = 'bank';
  state.view = v;
  renderNav();
  renderTopbar();
  renderView();
  $('#viewRoot').scrollTop = 0;
  if (v === 'analytics') ensureAnalyticsLoaded();
  if (v === 'ssc') ensureSscStudioLoaded();
  if (v === 'lookup') {
    setTimeout(() => {
      const t = $('#lookupText');
      if (t) t.focus();
    }, 60);
  }
}

function renderView() {
  renderNav();
  renderTopbar();
  renderRail();
  renderJobUI();

  const root = $('#viewRoot');
  if (state.booting) {
    root.innerHTML = `<div class="view"><div class="sk-detail">
      <div class="sk-card"><div class="sk sk-line w30"></div><div class="sk sk-line w80"></div><div class="sk sk-line w60"></div></div>
      <div class="sk-card"><div class="sk sk-block"></div><div class="sk sk-line w80"></div><div class="sk sk-line w45"></div></div>
    </div></div>`;
    return;
  }
  if (state.view === 'bank') {
    root.innerHTML = bankView();
    wireBankListScroll();
  }
  else if (state.view === 'lookup') root.innerHTML = quickLookupView();
  else if (state.view === 'ssc' && state.auth.sscEnabled) root.innerHTML = sscStudioView();
  else root.innerHTML = analyticsView();
}

function buildQuestionSearchHay(q) {
  return [
    q.stem,
    q.question_num,
    qPaperLabel(q),
    ...(q.domains || []),
    q.top_book_title || '',
    q.top_printed_page ? `p. ${q.top_printed_page} ${q.top_printed_page}` : '',
    q.top_pdf_page ? `pdf ${q.top_pdf_page}` : '',
  ].join(' ').toLowerCase();
}

/* ------------------------------------------------------------------
   Question Bank View
   ------------------------------------------------------------------ */
function getFilteredQuestions() {
  const b = state.bank;
  const cacheKey = `${state.qVersion}|${b.search}|${b.paper}|${b.status}|${b.domain}|${b.repeated}|${b.sort}`;
  if (state._filteredCache && state._filteredCache.key === cacheKey) {
    return state._filteredCache.items;
  }

  let list = state.questions.slice();
  if (b.search.trim()) {
    const s = b.search.trim().toLowerCase();
    list = list.filter((q) => (q._hay || buildQuestionSearchHay(q)).includes(s));
  }
  if (b.paper !== 'all') {
    list = list.filter((q) => qPaperKey(q) === b.paper);
  }
  if (b.status !== 'all') {
    list = list.filter((q) => statusOf(q) === b.status);
  }
  if (b.domain !== 'all') {
    list = list.filter((q) => (q.domains || []).includes(b.domain));
  }
  if (b.repeated) {
    list = list.filter((q) => (q.repeat_count || 1) >= 2);
  }
  const sorters = {
    paper: (a, z) => (a.paper_id || 99999) - (z.paper_id || 99999) || a.id - z.id,
    repeated: (a, z) => (z.repeat_count || 1) - (a.repeat_count || 1) || qMarksNum(z) - qMarksNum(a),
    marks: (a, z) => qMarksNum(z) - qMarksNum(a) || (z.repeat_count || 1) - (a.repeat_count || 1),
    certainty: (a, z) => certaintyPct(z) - certaintyPct(a),
  };
  list.sort(sorters[b.sort] || sorters.paper);
  state._filteredCache = { key: cacheKey, items: list };
  return list;
}

function paperFilterOptions() {
  const seen = new Map();
  state.questions.forEach((q) => {
    const k = qPaperKey(q);
    if (!seen.has(k)) seen.set(k, qPaperLabel(q));
  });
  return [...seen.entries()]
    .map(([k, lbl]) => `<option value="${esc(k)}" ${state.bank.paper === k ? 'selected' : ''}>${esc(lbl)}</option>`)
    .join('');
}

function domainOptions() {
  const set = new Set();
  state.questions.forEach((q) => (q.domains || []).forEach((d) => set.add(d)));
  return [...set].sort().map((d) => `<option value="${esc(d)}" ${state.bank.domain === d ? 'selected' : ''}>${esc(d)}</option>`).join('');
}

function qitemHTML(q) {
  const active = Number(q.id) === Number(state.selectedId) ? 'active' : '';
  const pct = certaintyPct(q);
  const rc = Number(q.repeat_count || 1);
  const srcPage = q.top_printed_page || q.top_pdf_page;
  const bookLine = q.top_book_title
    ? `${bookShortTitle(q.top_book_title)}${srcPage ? ` · p. ${srcPage}` : ''}`
    : q.top_match_type === 'not_found'
    ? 'Not found in current books'
    : 'Not traced yet';

  return `<button class="qitem ${active}" data-qid="${q.id}" aria-pressed="${Boolean(active)}">
    <div class="qitem-top">
      <span class="qpaper">${esc(qPaperLabel(q))}${q.question_num ? ` · Q${esc(q.question_num)}` : ''}</span>
      <span class="qmarks">${esc(qMarksDisplay(q))}</span>
    </div>
    <div class="qtitle-sm">${esc(q.stem)}</div>
    <div class="qitem-meta">
      <span class="dotchip ${statusClass(q)}"><i></i>${statusLabel(q)}${pct ? ` · ${pct}%` : ''}</span>
      <span class="sep">·</span><span>${esc(qPrimaryDomain(q))}</span>
      ${rc >= 2 ? `<span class="repchip">${icon('repeat')}${rc}×</span>` : ''}
    </div>
    <div class="qbook">${icon('book')}${esc(bookLine)}</div>
  </button>`;
}

function detailSkeleton() {
  return `<div class="detail-grid">
    <div class="card sk-head"><div class="sk-chips"><span class="sk sk-chip"></span><span class="sk sk-chip"></span><span class="sk sk-chip"></span></div><div class="sk sk-line w80" style="height:22px"></div><div class="sk sk-line w45"></div></div>
    <div class="card sk-card"><div class="sk sk-line w60"></div><div class="sk sk-line w80"></div><div class="sk sk-line w30"></div></div>
    <div class="card sk-card"><div class="sk sk-line w30"></div><div class="sk sk-block"></div></div>
  </div>`;
}

function activeBankFilterCount() {
  let c = 0;
  if (state.bank.paper !== 'all') c += 1;
  if (state.bank.status !== 'all') c += 1;
  if (state.bank.domain !== 'all') c += 1;
  if (state.bank.repeated) c += 1;
  return c;
}

function qlistWindowHTML(filtered) {
  if (!filtered.length) {
    return `<div class="empty-list">${icon('search')}<div>No questions match these filters.</div><button class="btn btn-sm" data-action="clear-filters">Clear filters</button></div>`;
  }
  const selIdx = state.selectedId
    ? filtered.findIndex((q) => Number(q.id) === Number(state.selectedId))
    : -1;
  const visibleEnd = Math.min(filtered.length, Math.max(state.bankLimit, selIdx >= 0 ? selIdx + 20 : 80));
  const slice = filtered.slice(0, visibleEnd);
  const remaining = filtered.length - visibleEnd;
  return `${slice.map(qitemHTML).join('')}${
    remaining > 0
      ? `<div class="list-more"><button class="btn btn-sm btn-ghost" data-action="load-more-qs">Show ${Math.min(80, remaining)} more (${remaining} left)</button></div>`
      : `<div class="list-foot">Navigate <kbd>j</kbd><kbd>k</kbd> or <kbd>↑</kbd><kbd>↓</kbd></div>`
  }`;
}

function appendMoreQitems() {
  const listEl = $('#qlist');
  if (!listEl) return;
  const filtered = getFilteredQuestions();
  const prevRendered = listEl.querySelectorAll('.qitem').length;
  if (prevRendered >= filtered.length) return;
  const nextEnd = Math.min(filtered.length, prevRendered + 80);
  state.bankLimit = Math.max(state.bankLimit, nextEnd);
  const foot = listEl.querySelector('.list-more, .list-foot');
  if (foot) foot.remove();
  listEl.insertAdjacentHTML('beforeend', filtered.slice(prevRendered, nextEnd).map(qitemHTML).join(''));
  const remaining = filtered.length - nextEnd;
  listEl.insertAdjacentHTML(
    'beforeend',
    remaining > 0
      ? `<div class="list-more"><button class="btn btn-sm btn-ghost" data-action="load-more-qs">Show ${Math.min(80, remaining)} more (${remaining} left)</button></div>`
      : `<div class="list-foot">Navigate <kbd>j</kbd><kbd>k</kbd> or <kbd>↑</kbd><kbd>↓</kbd></div>`
  );
}

function wireBankListScroll() {
  const listEl = $('#qlist');
  if (!listEl) return;
  listEl.onscroll = () => {
    if (listEl.scrollTop + listEl.clientHeight >= listEl.scrollHeight - 360) {
      appendMoreQitems();
    }
  };
}

function bankView() {
  const filtered = getFilteredQuestions();
  const selectedSummary =
    state.questions.find((q) => Number(q.id) === Number(state.selectedId)) || filtered[0] || null;
  if (selectedSummary && !state.selectedId) {
    state.selectedId = selectedSummary.id;
    loadQuestionDetail(selectedSummary.id);
  }
  const detail = selectedSummary ? state.detailCache[selectedSummary.id] : null;
  const fCnt = activeBankFilterCount();

  return `<section class="view view-bank${state.mobileDetailOpen ? ' mobile-detail-mode' : ''}">
    <div class="toolbar${state.mobileFiltersOpen ? ' filters-open' : ''}" role="search">
      <div class="mobile-search-row">
        <label class="search">${icon('search')}<input id="bankSearch" type="search" placeholder="Search questions, concepts, books, pages…" value="${esc(state.bank.search)}" aria-label="Search questions"></label>
        <button class="btn btn-sm mobile-filter-btn${fCnt || state.mobileFiltersOpen ? ' active' : ''}" data-action="toggle-mobile-filters" aria-expanded="${state.mobileFiltersOpen}">
          ${icon('sliders')}<span>Filters${fCnt ? ` (${fCnt})` : ''}</span>
        </button>
      </div>
      <div class="toolbar-filters">
        <label class="field"><select id="paperFilter" aria-label="Filter by paper"><option value="all">All papers</option>${paperFilterOptions()}</select><span class="chev">${icon('chevron')}</span></label>
        <label class="field"><select id="statusFilter" aria-label="Filter by status">
          <option value="all" ${state.bank.status === 'all' ? 'selected' : ''}>All statuses</option>
          <option value="matched" ${state.bank.status === 'matched' ? 'selected' : ''}>Matched</option>
          <option value="uncertain" ${state.bank.status === 'uncertain' ? 'selected' : ''}>Uncertain</option>
          <option value="notinbooks" ${state.bank.status === 'notinbooks' ? 'selected' : ''}>Not in Books</option>
          <option value="untraced" ${state.bank.status === 'untraced' ? 'selected' : ''}>Untraced</option>
        </select><span class="chev">${icon('chevron')}</span></label>
        <label class="field"><select id="domainFilter" aria-label="Filter by clinical domain"><option value="all">All domains</option>${domainOptions()}</select><span class="chev">${icon('chevron')}</span></label>
        <label class="switch" title="Show only repeated exam concepts"><input type="checkbox" id="repeatedToggle" ${state.bank.repeated ? 'checked' : ''}><span class="track"></span>Repeated only</label>
        <div class="spacer"></div>
        <label class="field"><select id="sortSelect" aria-label="Sort questions">
          <option value="paper" ${state.bank.sort === 'paper' ? 'selected' : ''}>Paper order</option>
          <option value="repeated" ${state.bank.sort === 'repeated' ? 'selected' : ''}>Most repeated</option>
          <option value="marks" ${state.bank.sort === 'marks' ? 'selected' : ''}>Highest marks</option>
          <option value="certainty" ${state.bank.sort === 'certainty' ? 'selected' : ''}>Certainty</option>
        </select><span class="chev">${icon('chevron')}</span></label>
        <span class="toolbar-count" id="bankCount"><b>${filtered.length}</b> of ${state.questions.length} questions</span>
      </div>
    </div>
    <div class="bank-body${state.mobileDetailOpen ? ' mobile-detail-active' : ''}">
      <div class="qlist" id="qlist" aria-label="Question list">
        ${qlistWindowHTML(filtered)}
      </div>
      <div class="qdetail" id="qdetail">
        ${!selectedSummary ? `<div class="empty-list" style="margin-top:20px">${icon('grid')}<div>${state.questions.length ? 'Select a question to inspect its provenance.' : 'Upload PYQ PDFs in Library & Sync to get started.'}</div></div>` : state.detailLoading || !detail ? detailSkeleton() : detailHTML(selectedSummary, detail)}
      </div>
    </div>
  </section>`;
}

function refreshBankListOnly() {
  const filtered = getFilteredQuestions();
  const listEl = $('#qlist');
  const cntEl = $('#bankCount');
  if (cntEl) cntEl.innerHTML = `<b>${filtered.length}</b> of ${state.questions.length} questions`;
  if (listEl) {
    listEl.innerHTML = qlistWindowHTML(filtered);
    listEl.scrollTop = 0;
    wireBankListScroll();
  }
}

function detailHTML(summary, detail) {
  const q = detail.question;
  const mappings = detail.mappings || [];
  const validMaps = mappings.filter((m) => m.match_type && m.match_type !== 'not_found');
  const primary = validMaps[0] || mappings[0] || null;
  const intel = detail.intel || {};
  const freq = detail.frequency || {};
  const aiNote = detail.ai_note || null;
  const rc = Math.max(Number(summary.repeat_count || 1), Number(freq.total_occurrences || 1));

  const pct = primary && primary.match_type !== 'not_found' ? Math.round(Number(primary.confidence || 0) * 100) : 0;
  const mType = primary ? primary.match_type : null;
  const st = !mType ? 'untraced' : mType === 'not_found' ? 'notinbooks' : pct >= 75 ? 'matched' : 'uncertain';
  const ringCls = !mType ? 'none' : certClass(pct);
  const label = matchLabel(pct, mType);
  const desc = {
    matched: pct >= 90 ? 'Wording aligns directly with the highlighted textbook passage.' : 'Closely paraphrased concept — inspect the highlighted textbook lines.',
    uncertain: 'Wording differs from textbook phrasing. Verify the lines or let AI Deep Find look deeper.',
    notinbooks: 'No passage in the currently indexed books matched above threshold.',
    untraced: 'This question has not been traced against indexed textbooks yet.',
  }[st];

  const verified = primary ? primary.verified_status : 'unreviewed';
  const deepBusy = Boolean(state.deepLoading[q.id]);
  const traceBusy = Boolean(state.tracing[q.id]);
  const ansBusy = Boolean(state.answerLoading[q.id]);
  const tbVisuals = detail.visuals || [];
  const filteredList = getFilteredQuestions();
  const listPos = filteredList.findIndex((item) => Number(item.id) === Number(q.id));
  const hasPrev = listPos > 0;
  const hasNext = listPos >= 0 && listPos < filteredList.length - 1;
  const eligibleDeep = st === 'uncertain' || st === 'untraced' || st === 'notinbooks';

  const optEntries = Object.entries(q.options || {});
  const subtasks = intel.subtasks || [];
  const concepts = [...new Set([...(intel.anchors || []), ...(intel.keywords || [])])].slice(0, 10);

  return `<div class="detail-grid">
    <div class="mobile-detail-bar">
      <button class="btn btn-sm btn-ghost" data-action="mobile-back">${icon('left')}Questions</button>
      <span class="mdb-pos">${listPos >= 0 ? `${listPos + 1} of ${filteredList.length}` : 'Question'}</span>
      <div class="mdb-nav">
        <button class="icon-btn" data-action="mobile-step" data-dir="-1" ${!hasPrev ? 'disabled' : ''} aria-label="Previous question">${icon('left')}</button>
        <button class="icon-btn" data-action="mobile-step" data-dir="1" ${!hasNext ? 'disabled' : ''} aria-label="Next question">${icon('right')}</button>
      </div>
    </div>
    <header class="card qhero">
      <div class="qbadges">
        <span class="chip solid">${esc(qPaperLabel(summary))}</span>
        ${q.question_num ? `<span class="chip solid">Q${esc(q.question_num)}</span>` : ''}
        <span class="chip solid">${esc(qMarksDisplay(q))}</span>
        ${(intel.domains || []).map((d) => `<span class="chip accent">${esc(d)}</span>`).join('')}
        ${rc >= 2 ? `<span class="chip accent">${icon('repeat')}Appeared ${rc}×</span>` : `<span class="chip">1st appearance</span>`}
        ${primary && primary.ai_enhanced ? `<span class="chip accent">${icon('sparkles')}AI Verified</span>` : ''}
      </div>
      ${intel.vignette ? `<div class="vignette"><div class="lab">${icon('file')}Clinical vignette</div><p>${esc(intel.vignette)}</p></div>` : ''}
      <h1 class="qtitle">${esc(intel.prompt || q.stem)}</h1>
      ${q.question_type === 'mcq' && optEntries.length
        ? `<div class="opts">
            ${optEntries.map(([k, v]) => {
              const isAns = String(q.correct_answer || '').toUpperCase() === String(k).toUpperCase();
              return `<div class="opt ${isAns ? 'correct' : ''}">
                <span class="opt-letter">${esc(k)}</span><span>${esc(v)}</span>
                ${isAns ? `<span class="opt-flag">${icon('check')}Official answer</span>` : ''}
              </div>`;
            }).join('')}
          </div>`
        : ''}
      <div class="qsub">
        <span>${q.question_type === 'mcq' ? 'Single best answer' : 'Subjective question'}</span>
        ${q.external_id ? `<span class="sep">·</span><span>ID: ${esc(q.external_id)}</span>` : ''}
        ${rc >= 2 ? `<span class="sep">·</span><span class="ok">High-yield repeat topic</span>` : ''}
      </div>

      ${subtasks.length ? `
        <div class="rubric">
          <span class="rubric-label">Question aspects &amp; highlights (click to jump to exact textbook lines)</span>
          ${subtasks.map((stItem, idx) => {
            const hits = stItem.hits || [];
            if (hits.length) {
              const pagesTxt = [...new Set(hits.map((h) => `p. ${h.printed_page || h.pdf_page}`))].join(', ');
              return `<button class="aspect-pill ok" data-action="open-aspect" data-qid="${q.id}" data-subtask-idx="${idx}" title="Jump to highlighted ${esc(stItem.label)} lines in textbook">
                ${icon('check')}<span>${esc(stItem.label)}</span><span class="ap-page">· ${esc(pagesTxt)}</span>
              </button>`;
            }
            if (stItem.covered === true) {
              return `<span class="aspect-pill ok">${icon('check')}<span>${esc(stItem.label)}</span></span>`;
            }
            if (stItem.covered === false) {
              return `<span class="aspect-pill miss">${icon('alert')}<span>${esc(stItem.label)}</span></span>`;
            }
            return `<span class="aspect-pill">${esc(stItem.label)}</span>`;
          }).join('')}
        </div>` : ''}

      ${concepts.length ? `
        <div class="concepts">
          <span class="rubric-label" style="width:auto;margin:0 4px 0 0">Topics</span>
          ${concepts.slice(0, 7).map((c) => `<button class="concept-tag" data-action="concept" data-concept="${esc(c)}">${icon('target')}${esc(c)}</button>`).join('')}
        </div>` : ''}
    </header>

    <section class="card cert-card">
      <div class="ring ${ringCls}" aria-hidden="true">
        <svg viewBox="0 0 58 58">
          <circle class="ring-track" cx="29" cy="29" r="24"/>
          <circle class="ring-val" cx="29" cy="29" r="24" stroke-dasharray="150.8" stroke-dashoffset="${150.8 * (1 - pct / 100)}"/>
        </svg>
        <span class="ring-num">${!mType ? '—' : `${pct}%`}</span>
      </div>
      <div class="cert-main">
        <div class="cert-label">${esc(label)}
          ${verified === 'confirmed' ? `<span class="verify-badge ok">${icon('check')}Confirmed</span>` : ''}
          ${verified === 'rejected' ? `<span class="verify-badge bad">${icon('alert')}Flagged wrong</span>` : ''}
        </div>
        <div class="cert-desc">${esc(desc)}</div>
      </div>
      <div class="cert-actions">
        ${st === 'untraced' ? `<button class="btn btn-primary btn-sm" data-action="trace" data-qid="${q.id}" ${traceBusy ? 'disabled' : ''}>${traceBusy ? 'Tracing…' : 'Trace now'}</button>` : ''}
        <button class="btn ${eligibleDeep ? 'btn-primary' : 'btn-ghost'} btn-sm" data-action="deepfind" data-qid="${q.id}" ${deepBusy ? 'disabled' : ''}>
          ${icon('sparkles')}${deepBusy ? 'Looking deeper…' : 'Deep Find with AI'}
        </button>
        ${primary && primary.id ? `
          <button class="btn btn-ghost btn-sm" data-action="verify" data-qid="${q.id}" data-mid="${primary.id}" data-val="confirmed" ${verified === 'confirmed' ? 'disabled' : ''}>${icon('check')}Confirm</button>
          <button class="btn btn-ghost btn-sm" data-action="verify" data-qid="${q.id}" data-mid="${primary.id}" data-val="rejected" ${verified === 'rejected' ? 'disabled' : ''}>${icon('x')}Wrong</button>
        ` : ''}
        <button class="btn btn-ghost btn-sm" data-action="retrace" data-qid="${q.id}" ${traceBusy ? 'disabled' : ''}>${icon('refresh')}Re-trace</button>
      </div>
    </section>

    ${visualsSectionHTML(q, detail)}
    ${sourcesSectionHTML(q, validMaps, mType, concepts, tbVisuals)}
    ${answerCardHTML(q, validMaps, aiNote, ansBusy, tbVisuals)}
    ${repeatsCardHTML(q, freq)}
  </div>`;
}

function aiTableHTML(tbl) {
  if (!tbl || !Array.isArray(tbl.headers) || !tbl.headers.length || !Array.isArray(tbl.rows) || !tbl.rows.length) {
    return '';
  }
  const cites = tbl.citations || [];
  return `<div class="ai-table-block">
    <div class="ai-table-head">
      ${tbl.title ? `<span class="ai-table-title">${esc(tbl.title)}</span>` : ''}
      ${cites.length ? `<div class="ai-table-cites">${cites.map((c) => `
        <button class="cite" data-action="cite" data-book="${c.book_id}" data-page="${c.pdf_page}">${icon('bookOpen')}p. ${esc(c.printed_page || c.pdf_page)}</button>
      `).join('')}</div>` : ''}
    </div>
    <div class="ai-table-wrap">
      <table class="ai-table">
        <thead><tr>${tbl.headers.map((h) => `<th>${esc(h)}</th>`).join('')}</tr></thead>
        <tbody>
          ${tbl.rows.map((row) => `<tr>${row.map((cell) => `<td>${esc(cell)}</td>`).join('')}</tr>`).join('')}
        </tbody>
      </table>
    </div>
  </div>`;
}

function flowchartHTML(steps, title = 'Clinical / Management Flowchart') {
  if (!Array.isArray(steps) || !steps.length) return '';
  return `<div class="flowchart">
    <div class="fc-header">${icon('diagram')}<span>${esc(title)}</span></div>
    <div class="fc-chain">
      ${steps.map((st, idx) => `
        <div class="fc-node">
          <div class="fc-node-top">
            <span class="fc-step">Step ${esc(st.step || (idx + 1))}</span>
            <span class="fc-title">${esc(st.title || '')}</span>
            ${st.branch ? `<span class="fc-branch">${esc(st.branch)}</span>` : ''}
          </div>
          ${st.detail ? `<div class="fc-detail">${esc(st.detail)}</div>` : ''}
        </div>
        ${idx < steps.length - 1 ? `<div class="fc-arrow" aria-hidden="true"><svg viewBox="0 0 20 18" width="16" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 1v14M5 10l5 5 5-5"/></svg></div>` : ''}
      `).join('')}
    </div>
  </div>`;
}

function visualTileHTML(v, vIdx, qid, visualSrc = 'detail', mid = 0) {
  const kindLabel = v.kind === 'table' ? 'Table' : v.kind === 'flowchart' ? 'Flowchart' : 'Diagram';
  const kindCls = v.kind === 'table' ? 'solid' : 'accent';
  const td = v.table_data;
  return `<div class="vis-card">
    <div class="vis-card-top">
      <span class="chip ${kindCls}">${esc(kindLabel)}</span>
      <button class="cite" data-action="cite" data-book="${v.book_id}" data-page="${v.pdf_page}" title="Open full PDF page">
        ${icon('bookOpen')}${esc(bookShortTitle(v.book_title))} · p. ${esc(v.printed_page || v.pdf_page)}
      </button>
    </div>
    <div class="vis-img-wrap" data-action="open-lightbox" data-qid="${qid}" data-visual-src="${visualSrc}" data-mid="${mid}" data-vidx="${vIdx}" role="button" tabindex="0" title="Click to enlarge">
      <img loading="lazy" src="${esc(v.image_url)}" alt="${esc(v.title)}">
      <span class="vis-zoom-pill">${icon('maximize')}Zoom</span>
    </div>
    <div class="vis-caption">${esc(v.title)}</div>
    ${td && td.headers && td.rows && td.rows.length ? `
      <details class="vis-tbl-details">
        <summary>${icon('grid')}View structured table (${td.rows.length} rows)</summary>
        ${aiTableHTML(td)}
      </details>` : ''}
  </div>`;
}

function visualsSectionHTML(q, detail) {
  const tbVisuals = detail.visuals || [];
  const aiTables = (detail.ai_note && detail.ai_note.tables) || [];
  const aiFlow = (detail.ai_note && detail.ai_note.flowchart_steps) || [];
  const itemCount = tbVisuals.length + aiTables.length + (aiFlow.length ? 1 : 0);
  if (!itemCount) return '';

  return `<section class="card visuals-card">
    <div class="card-head">
      <span class="card-title">${icon('diagram')}Diagrams, Flowcharts &amp; Tables</span>
      <span class="chip accent">${itemCount} visual${itemCount === 1 ? '' : 's'}</span>
      <span class="card-sub">Tap any textbook figure to zoom</span>
    </div>
    <div class="visuals-body">
      ${tbVisuals.length ? `<div class="visual-grid">${tbVisuals.map((v, i) => visualTileHTML(v, i, q.id, 'detail', 0)).join('')}</div>` : ''}
      ${aiFlow.length ? flowchartHTML(aiFlow, 'Structured Algorithm / Pathway') : ''}
      ${aiTables.length ? `<div class="visual-ai-tables">${aiTables.map((t) => aiTableHTML(t)).join('')}</div>` : ''}
    </div>
  </section>`;
}

function sourcesSectionHTML(q, validMaps, mType, concepts, tbVisuals = []) {
  const expanded = Boolean(state.sourcesExpanded[q.id]);
  const top = validMaps[0] || null;
  const topPage = top ? top.printed_page || top.pdf_page : null;
  const visSuffix = tbVisuals.length ? ` · ${tbVisuals.length} fig/table${tbVisuals.length > 1 ? 's' : ''}` : '';
  const summaryTxt = validMaps.length
    ? `${validMaps.length} match${validMaps.length > 1 ? 'es' : ''}${visSuffix} · Top: ${bookShortTitle(top.book_title)} p. ${topPage} (${Math.round((top.confidence || 0) * 100)}%)`
    : !mType
    ? 'Not traced yet'
    : 'No match found in indexed books';

  return `<section class="card sources-card ${expanded ? 'expanded' : ''}" data-sources-card="${q.id}">
    <div class="sources-toggle" data-action="toggle-sources" data-qid="${q.id}" role="button" tabindex="0" aria-expanded="${expanded}">
      <span class="card-title">${icon('book')}Textbook sources</span>
      <span class="sources-summary">${esc(summaryTxt)}</span>
      ${top ? `<button class="btn btn-sm btn-soft" data-action="open-source" data-qid="${q.id}" data-rank="0" title="Open textbook page directly">${icon('bookOpen')}Open p. ${esc(topPage)}</button>` : ''}
      <span class="sources-chev" aria-hidden="true">${icon('chevron')}</span>
    </div>
    <div class="sources-collapse">
      <div>
        <div class="sources-inner">
          <div class="sources">
            ${validMaps.length
              ? validMaps.map((m, idx) => sourceCardHTML(q.id, m, idx, concepts)).join('')
              : `<div class="sources-empty">${icon('book')}
                  <div>${!mType ? 'This question has not been traced yet.' : 'No matching textbook passage was found.'}</div>
                  ${!mType
                    ? `<button class="btn btn-primary btn-sm" data-action="trace" data-qid="${q.id}">${icon('target')}Trace this question</button>`
                    : `<button class="btn btn-primary btn-sm" data-action="deepfind" data-qid="${q.id}">${icon('sparkles')}Try Deep Find with AI</button>`}
                </div>`}
          </div>
        </div>
      </div>
    </div>
  </section>`;
}

function sourceCardHTML(qid, m, idx, terms) {
  const pct = Math.round(Number(m.confidence || 0) * 100);
  const cls = certClass(pct);
  const covered = (m.score_breakdown && m.score_breakdown.covered_aspects) || [];
  const pAspects = (m.part_breakdown || []).map((p) => p.part_label);
  const aspectTags = [...new Set([...covered, ...pAspects])];
  const prPage = m.printed_page || m.pdf_page;
  const editDraft = m.id ? state.editingSource[m.id] : null;
  const mVisuals = m.visuals || [];

  return `<div class="source ${editDraft ? 'editing' : ''}" data-source-idx="${idx}" data-qid="${qid}" role="button" tabindex="0">
    <div class="src-head">
      <span class="rank ${idx === 0 ? 'top' : ''}">#${idx + 1}</span>
      <div class="src-main">
        <div class="src-book"><span class="book-dot" style="background:${bookColor(m.book_id)}"></span>${esc(m.book_title || 'Indexed Textbook')}</div>
        <div class="src-crumb">${esc(m.chunk_breadcrumb || m.section_title || 'Matched passage')}</div>
        <div class="src-pages">
          <span>Book <span class="pill">p. ${esc(prPage)}</span></span>
          <span>PDF <span class="pill">p. ${esc(m.pdf_page)}</span></span>
          ${m.user_edited ? `<span class="chip accent" style="height:20px;font-size:10px">${icon('check')}Edited</span>` : ''}
          ${aspectTags.map((a) => `<span class="chip accent" style="height:20px;font-size:10px">${esc(a)}</span>`).join('')}
        </div>
      </div>
      <span class="src-cert ${cls}">${pct}%</span>
    </div>
    ${m.matched_quote && !editDraft ? `<div class="excerpt">${highlightTerms(m.matched_quote, terms)}</div>` : ''}
    ${mVisuals.length && !editDraft ? `
      <div class="src-visuals">
        <div class="src-vis-label">${icon('diagram')}<span>Figures / Tables on this page (${mVisuals.length})</span></div>
        <div class="src-vis-strip">
          ${mVisuals.map((v, vi) => `
            <div class="src-vis-item">
              <div class="src-vis-thumb" data-action="open-lightbox" data-qid="${qid}" data-visual-src="mapping" data-mid="${m.id}" data-vidx="${vi}" role="button" tabindex="0" title="${esc(v.title)}">
                <img loading="lazy" src="${esc(v.image_url)}" alt="${esc(v.title)}">
                <span>${icon('maximize')}</span>
              </div>
              <div class="src-vis-meta">
                <div class="src-vis-title">${esc(v.title)}</div>
                ${v.table_data && v.table_data.rows && v.table_data.rows.length ? `<button class="cite" data-action="open-lightbox" data-qid="${qid}" data-visual-src="mapping" data-mid="${m.id}" data-vidx="${vi}">${icon('grid')}View table (${v.table_data.rows.length} rows)</button>` : ''}
              </div>
            </div>
          `).join('')}
        </div>
      </div>` : ''}
    ${editDraft ? `
      <div class="source-edit-form" data-edit-mid="${m.id}">
        <div class="edit-row-2">
          <label class="edit-label">Textbook
            <select class="edit-input" data-src-mid="${m.id}" data-src-field="book_id">
              ${state.books.map((b) => `<option value="${b.id}" ${Number(editDraft.book_id) === Number(b.id) ? 'selected' : ''}>${esc(b.title)}</option>`).join('')}
            </select>
          </label>
          <label class="edit-label">Book Printed Page
            <input class="edit-input" type="text" data-src-mid="${m.id}" data-src-field="printed_page" value="${esc(editDraft.printed_page)}" placeholder="e.g. 1478">
          </label>
        </div>
        <label class="edit-label">Matched Textbook Passage / Quote
          <textarea class="edit-input edit-textarea" rows="3" data-src-mid="${m.id}" data-src-field="matched_quote" placeholder="Paste or refine the key textbook lines (page highlights will re-align automatically)">${esc(editDraft.matched_quote)}</textarea>
        </label>
        <label class="edit-label">Study Note / Provenance Explanation
          <textarea class="edit-input edit-textarea" rows="2" data-src-mid="${m.id}" data-src-field="explanation" placeholder="Personal study note for this source">${esc(editDraft.explanation)}</textarea>
        </label>
        <div class="edit-actions">
          <button class="btn btn-primary btn-sm" data-action="save-edit-source" data-qid="${qid}" data-mid="${m.id}" ${editDraft.saving ? 'disabled' : ''}>${editDraft.saving ? 'Saving…' : 'Save permanently'}</button>
          <button class="btn btn-ghost btn-sm" data-action="cancel-edit-source" data-qid="${qid}" data-mid="${m.id}">Cancel</button>
        </div>
      </div>` : `
      <div class="src-foot">
        <button class="btn btn-sm btn-soft" data-action="open-source" data-qid="${qid}" data-rank="${idx}">${icon('bookOpen')}Open page &amp; highlights</button>
        <button class="btn btn-sm btn-ghost" data-action="toggle-passage">${icon('chevron')}Full context</button>
        ${m.id ? `<button class="btn btn-sm btn-ghost" data-action="edit-source" data-qid="${qid}" data-mid="${m.id}">${icon('edit')}Edit source</button>` : ''}
        <span class="src-note">${icon('info')}${(m.highlight_boxes || []).length} highlighted region${(m.highlight_boxes || []).length === 1 ? '' : 's'}</span>
      </div>`}
    <div class="passage"><div><div class="passage-body">
      ${m.explanation ? `<p style="font-family:var(--font-ui);font-size:11.5px;color:var(--ink-3);margin-bottom:8px">${esc(m.explanation)}</p>` : ''}
      <div>${highlightTerms(m.parent_content || m.chunk_content || '', terms)}</div>
    </div></div></div>
  </div>`;
}

function answerCardHTML(q, validMaps, aiNote, busy, tbVisuals = []) {
  const marksLabel = qMarksDisplay(q);
  const editDraft = state.editingAnswer[q.id];
  const head = `<div class="card-head">
    <span class="card-title">${icon('sparkles')}AI Exam Answer</span>
    <span class="chip accent">Scaled to ${esc(marksLabel)}</span>
    ${aiNote && aiNote.is_edited ? `<span class="chip solid">${icon('check')}Edited</span>` : ''}
    <div class="card-actions">
      <button class="icon-btn ${editDraft ? 'active' : ''}" data-action="edit-answer" data-qid="${q.id}" title="${editDraft ? 'Cancel editing' : 'Edit answer permanently'}" aria-label="Edit answer" ${busy ? 'disabled' : ''}>
        ${icon(editDraft ? 'x' : 'edit')}
      </button>
      <button class="icon-btn" data-action="generate-answer" data-qid="${q.id}" data-refresh="${aiNote ? '1' : '0'}" title="${aiNote ? 'Regenerate answer' : 'Generate answer'}" aria-label="Generate AI exam answer" ${busy || editDraft ? 'disabled' : ''}>
        ${icon(aiNote ? 'refresh' : 'sparkles')}
      </button>
    </div>
  </div>`;

  if (busy) {
    return `<section class="card">${head}<div class="answer-body"><div class="answer-loading">
      <div class="step">${icon('refresh')}Reading matched textbook pages and all requested sections…</div>
      <div class="sk sk-line w80"></div><div class="sk sk-line w60"></div>
      <div class="step" style="margin-top:4px">${icon('refresh')}Structuring high-yield exam answer with page citations…</div>
      <div class="sk sk-line w80"></div><div class="sk sk-line w45"></div><div class="sk sk-line w60"></div>
    </div></div></section>`;
  }

  if (editDraft) {
    return `<section class="card">${head}<div class="answer-body">
      <div class="edit-panel">
        <label class="edit-label">Core Concept / Summary
          <textarea class="edit-input edit-textarea" rows="2" data-edit-qid="${q.id}" data-edit-field="summary" placeholder="1-2 sentence high-yield takeaway">${esc(editDraft.summary)}</textarea>
        </label>
        <div class="edit-sections-list">
          ${editDraft.sections.map((sec, si) => `
            <div class="edit-sec-card">
              <div class="edit-sec-top">
                <input class="edit-input" type="text" data-edit-qid="${q.id}" data-edit-field="heading" data-sec-idx="${si}" value="${esc(sec.heading)}" placeholder="Section heading (e.g. Clinical Features)">
                ${editDraft.sections.length > 1 ? `<button class="icon-btn" data-action="remove-edit-section" data-qid="${q.id}" data-sec-idx="${si}" title="Remove section" aria-label="Remove section">${icon('trash')}</button>` : ''}
              </div>
              <textarea class="edit-input edit-textarea" rows="4" data-edit-qid="${q.id}" data-edit-field="bullets" data-sec-idx="${si}" placeholder="One bullet point per line">${esc(sec.bulletsText)}</textarea>
            </div>
          `).join('')}
        </div>
        <button class="btn btn-sm btn-soft" data-action="add-edit-section" data-qid="${q.id}">${icon('plus')}Add section</button>
        <label class="edit-label">High-Yield Examiner Pearls (one per line)
          <textarea class="edit-input edit-textarea" rows="3" data-edit-qid="${q.id}" data-edit-field="pearls" placeholder="High-yield exam pearls or common traps">${esc(editDraft.pearlsText)}</textarea>
        </label>
        <div class="edit-actions">
          <button class="btn btn-primary btn-sm" data-action="save-edit-answer" data-qid="${q.id}" ${editDraft.saving ? 'disabled' : ''}>${editDraft.saving ? 'Saving…' : 'Save permanently'}</button>
          <button class="btn btn-ghost btn-sm" data-action="cancel-edit-answer" data-qid="${q.id}">Cancel</button>
        </div>
      </div>
    </div></section>`;
  }

  if (!aiNote) {
    return `<section class="card">${head}<div class="answer-body"><div class="answer-empty">
      <div class="ae-icon">${icon('sparkles')}</div>
      <h4>Generate a complete exam-oriented answer</h4>
      <p>Structured to cover every part of the question prompt using the grounded textbook pages (including adjacent treatment &amp; dosage pages).</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center">
        <button class="btn btn-primary btn-sm" data-action="generate-answer" data-qid="${q.id}" data-refresh="0" ${!validMaps.length || !state.aiStatus.enabled ? 'disabled' : ''}>
          ${icon('sparkles')}${!state.aiStatus.enabled ? 'Server AI not configured' : validMaps.length ? 'Generate answer' : 'Trace source first'}
        </button>
        <button class="btn btn-ghost btn-sm" data-action="edit-answer" data-qid="${q.id}">${icon('edit')}Write manually</button>
      </div>
    </div></div></section>`;
  }

  const allCites = aiNote.citations || [];
  const aiTables = aiNote.tables || [];
  const aiFlow = aiNote.flowchart_steps || [];
  return `<section class="card">${head}<div class="answer-body">
    ${aiNote.summary ? `<div class="core"><div class="cl">Core concept</div>${esc(aiNote.summary)}</div>` : ''}
    ${(aiNote.sections || []).map((sec) => `
      <div class="ans-sec">
        <div class="ans-sec-head">
          <h4>${esc(sec.heading)}</h4>
          ${(sec.citations || []).length ? `<div style="display:flex;gap:4px;flex-wrap:wrap">${sec.citations.map((c) => `
            <button class="cite" data-action="cite" data-book="${c.book_id}" data-page="${c.pdf_page}">${icon('bookOpen')}p. ${esc(c.printed_page || c.pdf_page)}</button>
          `).join('')}</div>` : ''}
        </div>
        <ul>${(sec.bullets || []).map((b) => `<li>${esc(b)}</li>`).join('')}</ul>
      </div>`).join('')}
    ${aiFlow.length ? `<div class="ans-visuals-inline">${flowchartHTML(aiFlow, 'Stepwise Management / Algorithm')}</div>` : ''}
    ${aiTables.length ? `<div class="ans-visuals-inline">${aiTables.map((t) => aiTableHTML(t)).join('')}</div>` : ''}
    ${tbVisuals.length ? `
      <div class="ans-tb-visuals">
        <div class="cites-label">${icon('diagram')}<span>Referenced textbook diagrams &amp; tables</span></div>
        <div class="ans-vis-chips">
          ${tbVisuals.map((v, vi) => `
            <button class="cite" data-action="open-lightbox" data-qid="${q.id}" data-visual-src="detail" data-vidx="${vi}">
              ${icon('image')}${esc(v.label || v.kind)}: ${esc(v.title.slice(0, 48))}${v.title.length > 48 ? '…' : ''} · p. ${esc(v.printed_page || v.pdf_page)}
            </button>`).join('')}
        </div>
      </div>` : ''}
    ${(aiNote.pearls || []).length ? `
      <div class="pearls">
        <h4>${icon('zap')}High-yield examiner pearls</h4>
        <ul>${aiNote.pearls.map((p) => `<li>${esc(p)}</li>`).join('')}</ul>
      </div>` : ''}
    ${allCites.length ? `
      <div class="cites">
        <span class="cl">Grounded in</span>
        ${allCites.map((c) => `
          <button class="cite" data-action="cite" data-book="${c.book_id}" data-page="${c.pdf_page}">
            ${icon('bookOpen')}${esc(bookShortTitle(c.book_title))} · p. ${esc(c.printed_page || c.pdf_page)}
          </button>`).join('')}
      </div>` : ''}
    <div class="answer-foot">${icon('checkCircle')}${aiNote.is_edited ? 'User curated &amp; saved permanently' : `Generated by ${esc(aiNote.model || aiNote.provider || 'AI')} · cached locally`} · click Edit or Regenerate anytime</div>
  </div></section>`;
}

function repeatsCardHTML(q, freq) {
  const matches = freq.matches || [];
  if (!matches.length) return '';
  const totalOcc = Math.max(1, Number(freq.total_occurrences || 1), matches.length + 1);
  const head = `<div class="card-head"><span class="card-title">${icon('repeat')}Repeat intelligence</span><div class="card-actions"><span class="card-sub">Appeared ${totalOcc} times across papers</span></div></div>`;
  return `<section class="card">${head}<div class="card-pad"><div class="repeat-rows">
    ${matches.map((m) => {
      const simPct = Math.round(Number(m.similarity || 0) * 100);
      const label = m.paper_name || [m.exam_name, m.year].filter(Boolean).join(' · ') || m.paper_filename || 'PYQ';
      return `<button class="repeat-row" data-action="jump-repeat" data-qid="${m.question_id}">
        <div style="min-width:0;flex:1">
          <div class="rp-q">${esc(label)}${m.question_num ? ` · Q${esc(m.question_num)}` : ''}</div>
          <div class="rp-meta">${esc(m.stem.slice(0, 95))}${m.stem.length > 95 ? '…' : ''}</div>
        </div>
        <div class="rp-sim">
          <div class="simbar"><i style="width:${simPct}%"></i></div><span>${simPct}%</span>
          <span class="rp-go" aria-hidden="true">${icon('arrowRight')}</span>
        </div>
      </button>`;
    }).join('')}
  </div></div></section>`;
}

function syncLayoutClasses() {
  const appEl = $('#appRoot');
  if (!appEl) return;
  appEl.classList.toggle('dock-open', Boolean(state.dock.open));
  appEl.classList.toggle('dock-full-mode', Boolean(state.dock.open && state.dock.full));
  appEl.classList.toggle('rail-collapsed', Boolean(state.railCollapsed));
}

/* ------------------------------------------------------------------
   Slide-Over PDF Textbook Viewer Dock
   ------------------------------------------------------------------ */
function renderDock() {
  const d = state.dock;
  const dock = $('#dock');
  const book = d.isSsc ? sscBookById(d.bookId) : bookById(d.bookId);
  if (!d.open || !book) {
    dock.classList.remove('open');
    dock.setAttribute('aria-hidden', 'true');
    syncLayoutClasses();
    return;
  }

  const prPage = printedPageFor(book, d.page);
  const maxPages = Number(book.total_pages || 1);
  const pctZoom = Math.round(d.zoom * 100);
  const pageAspects = (d.aspectHits || []).filter(
    (a) => Number(a.book_id) === Number(d.bookId) && Number(a.pdf_page) === Number(d.page)
  );
  const allAspectHits = d.aspectHits || [];
  const activeBoxes = d.highlights
    ? d.focusedAspect && d.focusedBoxes.length
      ? d.boxes
      : d.boxes
    : [];

  const isFocusedBox = (b) =>
    d.focusedAspect &&
    (d.focusedBoxes || []).some(
      (fb) =>
        Math.abs(fb[0] - b[0]) < 0.01 &&
        Math.abs(fb[1] - b[1]) < 0.01 &&
        Math.abs(fb[2] - b[2]) < 0.01 &&
        Math.abs(fb[3] - b[3]) < 0.01
    );

  const isMobileViewport = window.innerWidth <= 860;
  const baseStageW = isMobileViewport ? Math.max(260, window.innerWidth - 28) : (d.full ? 760 : 590);
  const stageWidth = Math.round(baseStageW * d.zoom);

  dock.innerHTML = `
    <div class="dock-head">
      <div class="dock-book">
        <div class="dock-title">${esc(book.title)}</div>
        <div class="dock-sub">Printed p. ${esc(prPage)} · PDF p. ${d.page} of ${maxPages} · offset ${book.page_offset >= 0 ? '+' + book.page_offset : book.page_offset}</div>
      </div>
      <div class="dock-actions">
        <button class="icon-btn" data-action="dock-full" title="${d.full ? 'Exit focus' : 'Full-width focus'}" aria-label="Toggle focus width">${icon(d.full ? 'minimize' : 'maximize')}</button>
        <button class="icon-btn" data-action="dock-close" title="Close viewer" aria-label="Close viewer">${icon('x')}</button>
      </div>
    </div>
    <div class="viewer-bar">
      <button class="vbtn" data-action="page-prev" ${d.page <= 1 ? 'disabled' : ''} aria-label="Previous PDF page">${icon('left')}</button>
      <label class="page-jump" title="Enter PDF page number">PDF <input id="pageInput" type="number" min="1" max="${maxPages}" value="${d.page}" aria-label="PDF page number"></label>
      <button class="vbtn" data-action="page-next" ${d.page >= maxPages ? 'disabled' : ''} aria-label="Next PDF page">${icon('right')}</button>
      <span class="vr"></span>
      <button class="vbtn" data-action="zoom-out" ${d.zoom <= 0.7 ? 'disabled' : ''} aria-label="Zoom out">${icon('minus')}</button>
      <span class="zoomval">${pctZoom}%</span>
      <button class="vbtn" data-action="zoom-in" ${d.zoom >= 1.7 ? 'disabled' : ''} aria-label="Zoom in">${icon('plus')}</button>
      <span class="vr"></span>
      <button class="tool-toggle ${d.highlights ? 'on' : ''}" data-action="toggle-highlights" aria-pressed="${d.highlights}">${icon('highlight')}Highlights</button>
    </div>
    ${allAspectHits.length ? `
      <div class="viewer-aspects">
        <span class="viewer-aspects-label">Question aspects</span>
        <button class="va-pill ${!d.focusedAspect ? 'on' : ''}" data-action="dock-all-aspects">All (${(d.boxes || []).length})</button>
        ${allAspectHits.map((ah, i) => {
          const isOn = d.focusedAspect === ah.label && Number(ah.pdf_page) === Number(d.page);
          return `<button class="va-pill ${isOn ? 'on' : ''}" data-action="dock-aspect" data-aspect-idx="${i}">
            ${esc(ah.label)} · p. ${esc(ah.printed_page || ah.pdf_page)}
          </button>`;
        }).join('')}
      </div>` : ''}
    <div class="viewer-canvas" id="viewerCanvas">
      <div class="pdf-stage loading" id="pdfStage" style="width:${stageWidth}px">
        <img class="pdf-img" id="dockPdfImg" src="${d.isSsc ? `/api/ssc/books/${book.id}/page/${d.page}/render?dpi=155` : `/api/books/${book.id}/page/${d.page}/render?dpi=165`}" alt="Page ${d.page} of ${esc(book.title)}">
        <div class="pdf-hl-layer">
          ${activeBoxes.map((b, bi) => {
            const focused = isFocusedBox(b) || (!d.focusedAspect && bi === 0);
            const cls = d.focusedAspect ? (isFocusedBox(b) ? 'hl-rect focused' : 'hl-rect') : 'hl-rect';
            return `<div class="${cls}" ${focused ? 'data-hl-focus="1"' : ''} style="left:${(b[0] * 100).toFixed(2)}%;top:${(b[1] * 100).toFixed(2)}%;width:${((b[2] - b[0]) * 100).toFixed(2)}%;height:${((b[3] - b[1]) * 100).toFixed(2)}%"></div>`;
          }).join('')}
        </div>
      </div>
    </div>
    ${d.isSsc ? '' : `
    <div class="dock-foot">
      <div class="foot-title">${icon('grid')}Also asked from PDF p. ${d.page} (Book p. ${esc(prPage)})</div>
      <div class="page-pyqs" id="dockPagePyqs">
        ${d.pagePyqs === null ? `<span class="page-pyq-empty">Checking questions on this page…</span>` : d.pagePyqs.length ? d.pagePyqs.map((pq) => `
          <button class="page-pyq ${Number(d.sourceQ) === Number(pq.question_id) ? 'active' : ''}" data-action="page-pyq" data-qid="${pq.question_id}">
            <i></i>${pq.year ? esc(pq.year) + ' · ' : ''}Q${esc(pq.question_num || pq.question_id)} · ${Math.round((pq.confidence || 0) * 100)}%
          </button>`).join('') : `<span class="page-pyq-empty">No other traced PYQ maps to this page.</span>`}
      </div>
    </div>`}
  `;

  dock.classList.add('open');
  dock.setAttribute('aria-hidden', 'false');
  syncLayoutClasses();

  const img = $('#dockPdfImg');
  const stage = $('#pdfStage');
  if (img && stage) {
    const finishLoad = () => {
      stage.classList.remove('loading');
      if (state.dock.shouldScrollHl) {
        state.dock.shouldScrollHl = false;
        scrollHighlightIntoView();
      }
    };
    if (img.complete && img.naturalWidth > 0) finishLoad();
    else img.onload = finishLoad;
  }
}

function scrollHighlightIntoView() {
  const canvas = $('#viewerCanvas');
  const hl = $('.hl-rect[data-hl-focus="1"]') || $('.hl-rect');
  if (!canvas || !hl) return;
  requestAnimationFrame(() => {
    const hlRect = hl.getBoundingClientRect();
    const cvRect = canvas.getBoundingClientRect();
    const targetTop = canvas.scrollTop + (hlRect.top - cvRect.top) - canvas.clientHeight * 0.28;
    canvas.scrollTo({ top: Math.max(0, targetTop), behavior: 'smooth' });
  });
}

async function loadDockPagePyqs(bookId, pdfPage) {
  state.dock.pagePyqs = null;
  try {
    const res = await api(`/api/books/${bookId}/page/${pdfPage}`);
    if (Number(state.dock.bookId) === Number(bookId) && Number(state.dock.page) === Number(pdfPage)) {
      state.dock.pagePyqs = res.mapped_questions || [];
      const wrap = $('#dockPagePyqs');
      if (wrap) {
        wrap.innerHTML = state.dock.pagePyqs.length
          ? state.dock.pagePyqs.map((pq) => `
              <button class="page-pyq ${Number(state.dock.sourceQ) === Number(pq.question_id) ? 'active' : ''}" data-action="page-pyq" data-qid="${pq.question_id}">
                <i></i>${pq.year ? esc(pq.year) + ' · ' : ''}Q${esc(pq.question_num || pq.question_id)} · ${Math.round((pq.confidence || 0) * 100)}%
              </button>`).join('')
          : `<span class="page-pyq-empty">No other traced PYQ maps to this page.</span>`;
      }
    }
  } catch (_) {
    state.dock.pagePyqs = [];
  }
}

function flattenAspectHitsForDetail(detail) {
  const out = [];
  if (!detail) return out;
  const subs = (detail.intel && detail.intel.subtasks) || [];
  subs.forEach((st) => {
    (st.hits || []).forEach((h) => {
      if (h.book_id && h.pdf_page) {
        out.push({
          label: st.label,
          book_id: Number(h.book_id),
          pdf_page: Number(h.pdf_page),
          printed_page: h.printed_page,
          boxes: h.highlight_boxes || [],
        });
      }
    });
  });
  return out;
}

function boxesForPageFromDetail(detail, bookId, pdfPage) {
  if (!detail) return [];
  const maps = detail.mappings || [];
  const found = maps.find((m) => Number(m.book_id) === Number(bookId) && Number(m.pdf_page) === Number(pdfPage));
  if (found && (found.highlight_boxes || []).length) return found.highlight_boxes;
  // Also merge boxes from part_breakdown if any exist for that page
  const pBoxes = [];
  maps.forEach((m) => {
    (m.part_breakdown || []).forEach((pb) => {
      if (Number(pb.book_id) === Number(bookId) && Number(pb.pdf_page) === Number(pdfPage)) {
        (pb.highlight_boxes || []).forEach((b) => pBoxes.push(b));
      }
    });
  });
  return pBoxes;
}

function openDock(opts) {
  const d = state.dock;
  d.isSsc = Boolean(opts.isSsc);
  if (opts.bookId !== undefined) d.bookId = Number(opts.bookId);
  const book = d.isSsc ? sscBookById(d.bookId) : bookById(d.bookId);
  const maxP = book ? Number(book.total_pages || 1) : 9999;
  if (opts.page !== undefined) d.page = clamp(Number(opts.page) || 1, 1, maxP);
  d.sourceQ = opts.sourceQ !== undefined ? opts.sourceQ : d.sourceQ;
  d.sourceRank = opts.sourceRank !== undefined ? opts.sourceRank : d.sourceRank;
  d.boxes = opts.boxes !== undefined ? opts.boxes : [];
  d.focusedAspect = opts.focusedAspect || null;
  d.focusedBoxes = opts.focusedBoxes || [];
  d.aspectHits = opts.aspectHits !== undefined ? opts.aspectHits : [];
  d.shouldScrollHl = Boolean((d.boxes && d.boxes.length) || (d.focusedBoxes && d.focusedBoxes.length));
  d.open = true;
  renderDock();
  if (book && !d.isSsc) loadDockPagePyqs(book.id, d.page);
}

function closeDock() {
  state.dock.open = false;
  renderDock();
}

function openSource(qid, rank) {
  const detail = state.detailCache[qid];
  if (!detail) return;
  const m = (detail.mappings || [])[rank];
  if (!m || !m.book_id) return;
  openDock({
    bookId: m.book_id,
    page: m.pdf_page,
    boxes: m.highlight_boxes || boxesForPageFromDetail(detail, m.book_id, m.pdf_page),
    sourceQ: qid,
    sourceRank: rank,
    focusedAspect: null,
    focusedBoxes: [],
    aspectHits: flattenAspectHitsForDetail(detail),
  });
}

function openAspect(qid, subtaskIdx) {
  const detail = state.detailCache[qid];
  if (!detail) return;
  const sub = ((detail.intel && detail.intel.subtasks) || [])[subtaskIdx];
  if (!sub || !(sub.hits || []).length) return;
  const hit = sub.hits[0];
  const allOnPage = boxesForPageFromDetail(detail, hit.book_id, hit.pdf_page);
  const merged = [...allOnPage, ...(hit.highlight_boxes || [])];
  openDock({
    bookId: hit.book_id,
    page: hit.pdf_page,
    boxes: allOnPage.length ? allOnPage : (hit.highlight_boxes || []),
    sourceQ: qid,
    sourceRank: 0,
    focusedAspect: sub.label,
    focusedBoxes: hit.highlight_boxes || [],
    aspectHits: flattenAspectHitsForDetail(detail),
  });
}

function openBookPage(bookId, pdfPage, opts = {}) {
  openDock({
    bookId,
    page: pdfPage,
    boxes: opts.boxes || [],
    sourceQ: opts.sourceQ || null,
    sourceRank: opts.sourceRank ?? null,
    focusedAspect: null,
    focusedBoxes: [],
    aspectHits: opts.aspectHits || [],
    isSsc: Boolean(opts.isSsc),
  });
}

/* ------------------------------------------------------------------
   Textbook Explorer View (Heatmap + Chapters + Page Offset)
   ------------------------------------------------------------------ */
/* ------------------------------------------------------------------
   Dedicated Quick Lookup View (Paste Text / Screenshot OCR -> Save to PYQs)
   ------------------------------------------------------------------ */
function quickLookupView() {
  const lk = state.lookup;
  return `<section class="view">
    <div class="ql-head">
      <div>
        <h2>Quick Question Lookup</h2>
        <p>Enter any question or drop a screenshot — check indexed books for exact citations, highlights, and add it to your PYQ list.</p>
      </div>
      ${state.books.length > 1 ? `
        <label class="field">
          <select id="lookupBookSelect" aria-label="Search target textbook">
            <option value="all" ${lk.bookId === 'all' ? 'selected' : ''}>All indexed textbooks (${state.books.length})</option>
            ${state.books.map((b) => `<option value="${b.id}" ${String(lk.bookId) === String(b.id) ? 'selected' : ''}>${esc(b.title)}</option>`).join('')}
          </select>
          <span class="chev">${icon('chevron')}</span>
        </label>` : ''}
    </div>

    <div class="ql-grid">
      <div class="card ql-panel">
        <div class="ql-tabs">
          <button class="tab ${lk.tab === 'paste' ? 'on' : ''}" data-action="lookup-tab" data-tab="paste">${icon('file')}Paste question</button>
          <button class="tab ${lk.tab === 'image' ? 'on' : ''}" data-action="lookup-tab" data-tab="image">${icon('image')}Screenshot OCR</button>
        </div>
        ${lk.tab === 'paste' ? `
          <textarea class="lookup-textarea" id="lookupText" style="min-height:150px" placeholder="Paste any clinical vignette, subjective prompt, or MCQ…">${esc(lk.text)}</textarea>
          <div class="ql-actions">
            <button class="btn btn-primary" data-action="lookup-find" ${lk.loading ? 'disabled' : ''}>${icon('search')}${lk.loading ? 'Searching books…' : 'Find source'}</button>
            ${lk.text || lk.result ? `<button class="btn btn-ghost btn-sm" data-action="lookup-clear">Clear</button>` : ''}
            <span class="lookup-hint">${icon('info')}Traces across ${state.books.length} textbook${state.books.length === 1 ? '' : 's'}</span>
          </div>
        ` : `
          <div class="dropzone" data-drop="lookup" style="padding:32px 18px" role="button" tabindex="0" data-action="pick-lookup">
            <div class="dz-icon">${icon('image')}</div>
            <div class="dz-title">${lk.ocrName ? esc(lk.ocrName) : 'Drop a question screenshot here'}</div>
            <div class="dz-sub">OCR extracts text automatically · click to browse</div>
          </div>
          <input type="file" id="lookupFile" accept="image/*" hidden>
          ${lk.ocrText ? `<div class="ocr-box">
            <div class="ocr-head">${icon('scan')}Extracted text · ${esc(lk.ocrName)}</div>
            <div class="ocr-text">${esc(lk.ocrText)}</div>
          </div>` : ''}
          <div class="ql-actions">
            ${lk.ocrText ? `<button class="btn btn-primary" data-action="lookup-find" ${lk.loading ? 'disabled' : ''}>${icon('search')}Re-trace extracted text</button>` : ''}
            ${lk.ocrText || lk.result ? `<button class="btn btn-ghost btn-sm" data-action="lookup-clear">Clear</button>` : ''}
          </div>
        `}
      </div>

      <div id="lookupResult">
        ${lk.loading ? `<div class="card ql-panel">${lookupSkeleton()}</div>` : lk.result ? `<div class="card ql-panel">${lookupResultHTML(lk.result)}</div>` : `<div class="ql-result-empty">
          ${icon('bookOpen')}
          <div><b>Ready to trace</b><br>Your matched textbook citations, page highlights, and previous PYQ repeats will appear here.</div>
        </div>`}
      </div>
    </div>
  </section>`;
}

/* ------------------------------------------------------------------
   Exam Insights (Analytics) View
   ------------------------------------------------------------------ */
async function ensureAnalyticsLoaded(force = false) {
  if (state.analytics && !force) return;
  try {
    state.analytics = await api('/api/analytics');
    if (state.view === 'analytics') renderView();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

function analyticsView() {
  const an = state.analytics;
  if (!an) {
    return `<section class="view"><div class="sk-detail"><div class="sk-card"><div class="sk sk-block"></div><div class="sk sk-line w60"></div></div></div></section>`;
  }
  const counts = an.counts || {};
  const totalQ = Number(counts.questions || state.questions.length || 0);
  const matchedQ = Number(counts.matched || 0);
  const coveragePct = totalQ ? Math.round((matchedQ / totalQ) * 100) : 0;
  const totalMarks = state.questions.reduce((acc, q) => acc + qMarksNum(q), 0);
  const papers = an.paper_breakdown || [];
  const maxPaperMarks = Math.max(1, ...papers.map((p) => p.total_marks || p.question_count || 0));
  const domains = an.domain_breakdown || [];
  const maxDomainMarks = Math.max(1, ...domains.map((d) => d.total_marks || d.question_count || 0));
  const clusters = an.repeat_clusters || [];
  const bookYield = an.book_yield || [];

  const exactCnt = state.questions.filter((q) => certaintyPct(q) >= 90).length;
  const paraCnt = state.questions.filter((q) => certaintyPct(q) >= 75 && certaintyPct(q) < 90).length;
  const uncQs = state.questions.filter((q) => statusOf(q) === 'uncertain');
  const notInCnt = state.questions.filter((q) => statusOf(q) === 'notinbooks').length;
  const untrCnt = state.questions.filter((q) => statusOf(q) === 'untraced').length;

  return `<section class="view">
    <div class="metric-grid">
      <div class="card metric"><div class="m-label">${icon('book')}Indexed library</div><div class="m-val">${counts.books || 0}<small> books</small></div><div class="m-sub">${(counts.pages || 0).toLocaleString()} pages · ${counts.ocr_pages || 0} OCR</div></div>
      <div class="card metric"><div class="m-label">${icon('grid')}Question bank</div><div class="m-val">${totalQ}<small> PYQs</small></div><div class="m-sub">${papers.length} exam papers</div></div>
      <div class="card metric"><div class="m-label">${icon('chart')}Total marks</div><div class="m-val">${Math.round(totalMarks)}</div><div class="m-sub">across indexed questions</div></div>
      <div class="card metric"><div class="m-label">${icon('target')}Library coverage</div><div class="m-val">${coveragePct}<small>%</small></div><div class="m-sub">${matchedQ} of ${totalQ} traced</div></div>
      <div class="card metric"><div class="m-label">${icon('repeat')}Repeat topics</div><div class="m-val">${clusters.length}</div><div class="m-sub">asked 2+ times</div></div>
    </div>

    <div class="an-grid">
      <div class="card an-card">
        <h3>${icon('chart')}Paper-by-paper weightage</h3>
        <div class="sub">Distribution across indexed question papers.</div>
        <div class="bar-list">
          ${papers.map((p) => {
            const val = p.total_marks || p.question_count || 0;
            return `<div class="bar-row" style="cursor:default">
              <span class="bar-name">${esc(p.paper_label)}</span>
              <span class="bar-track"><i style="width:${Math.round((val / maxPaperMarks) * 100)}%"></i></span>
              <span class="bar-val"><b>${Math.round(p.total_marks || 0)}</b>m · ${p.question_count}Q</span>
            </div>`;
          }).join('')}
        </div>
      </div>

      <div class="card an-card">
        <h3>${icon('target')}Clinical domain weightage</h3>
        <div class="sub">Click any domain to filter the Question Bank.</div>
        <div class="bar-list">
          ${domains.slice(0, 8).map((d) => {
            const val = d.total_marks || d.question_count || 0;
            return `<button class="bar-row" data-action="filter-domain" data-domain="${esc(d.domain)}">
              <span class="bar-name">${esc(d.domain)}</span>
              <span class="bar-track"><i style="width:${Math.round((val / maxDomainMarks) * 100)}%"></i></span>
              <span class="bar-val"><b>${Math.round(d.total_marks || 0)}</b>m · ${d.question_count}Q</span>
            </button>`;
          }).join('')}
        </div>
      </div>
    </div>

    <div class="book-cov">
      ${bookYield.map((b) => {
        const bk = bookById(b.id) || {};
        const off = Number(bk.page_offset || 0);
        return `
        <div class="card cov-card">
          <div class="cov-top">
            <div class="cov-badge" style="background:${bookColor(b.id)}">${esc(bookShortTitle(b.title).slice(0, 2).toUpperCase())}</div>
            <div>
              <div class="cov-name">${esc(b.title)}</div>
              <div class="cov-meta">${(b.total_pages || 0).toLocaleString()} pages · ${b.unique_pages_hit || 0} pages cited</div>
            </div>
          </div>
          <div class="cov-bar"><i style="width:${totalQ ? Math.round(((b.total_hits || 0) / totalQ) * 100) : 0}%;background:${bookColor(b.id)}"></i></div>
          <div class="cov-stats"><span><b>${b.primary_hits || 0}</b> primary · ${b.total_hits || 0} total matches</span><span><b>${Math.round(b.marks_yield || 0)}</b> marks yield</span></div>
          ${isAdmin() ? `
            <div class="cov-offset">
              <span>Printed = PDF ${off >= 0 ? '+' + off : off}</span>
              <span class="offset-ctrl">
                <button data-action="offset" data-book="${b.id}" data-dir="-1" aria-label="Decrease offset">${icon('minus')}</button>
                <input id="offsetInput_${b.id}" class="offset-input-box" data-book="${b.id}" type="number" value="${off}" aria-label="Page offset">
                <button data-action="offset" data-book="${b.id}" data-dir="1" aria-label="Increase offset">${icon('plus')}</button>
              </span>
            </div>` : ''}
        </div>`;
      }).join('')}
    </div>

    <div class="an-grid" style="margin-bottom:0">
      <div class="card an-card">
        <h3>${icon('repeat')}Most repeated concepts</h3>
        <div class="sub">Click a topic to jump directly to its latest exam question.</div>
        ${clusters.length ? `
          <table class="lead-table">
            <thead><tr><th>Topic / Sample stem</th><th>Count</th><th>Marks</th><th></th></tr></thead>
            <tbody>
              ${clusters.slice(0, 10).map((c) => {
                const latest = (c.questions && c.questions[0]) || {};
                return `<tr data-action="jump-repeat" data-qid="${latest.question_id}">
                  <td class="lead-topic">${esc(c.representative_stem.slice(0, 88))}${c.representative_stem.length > 88 ? '…' : ''}
                    <span>${(c.years || []).join(', ')}${c.source ? ` · ${esc(bookShortTitle(c.source.book_title))} p.${esc(c.source.printed_page || c.source.pdf_page)}` : ''}</span>
                  </td>
                  <td class="lead-num">${c.count}×</td>
                  <td class="lead-marks">${c.total_marks || '—'}</td>
                  <td>${icon('arrowRight')}</td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>` : `<div class="repeat-empty">No repeat clusters found across current papers.</div>`}
      </div>

      <div class="card an-card">
        <h3>${icon('checkCircle')}Match quality</h3>
        <div class="sub">Certainty distribution across the question bank.</div>
        <div class="bar-list">
          ${[
            { label: 'Exact match (90–100%)', n: exactCnt },
            { label: 'Paraphrased (75–89%)', n: paraCnt },
            { label: 'Uncertain (<75%)', n: uncQs.length },
            { label: 'Not in books', n: notInCnt },
            { label: 'Untraced', n: untrCnt },
          ].map((r) => `<div class="bar-row" style="cursor:default">
            <span class="bar-name">${r.label}</span>
            <span class="bar-track"><i style="width:${totalQ ? Math.round((r.n / totalQ) * 100) : 0}%"></i></span>
            <span class="bar-val"><b>${r.n}</b> Q</span>
          </div>`).join('')}
        </div>

        ${isAdmin() ? `
          <div class="batch-card">
            <div class="batch-icon">${icon('sparkles')}</div>
            <div class="batch-main">
              <h3>Upgrade uncertain matches with AI</h3>
              <p>${uncQs.length ? `${uncQs.length} question${uncQs.length === 1 ? '' : 's'} below 75% certainty can be deep-traced automatically.` : 'All traceable uncertain matches have already been evaluated.'}</p>
            </div>
            <button class="btn btn-primary btn-sm" data-action="batch-upgrade" ${!uncQs.length || !state.aiStatus.enabled || state.batchRunning ? 'disabled' : ''}>
              ${state.batchRunning ? 'Running…' : !state.aiStatus.enabled ? 'AI Unavailable' : uncQs.length ? `Upgrade ${Math.min(40, uncQs.length)} with AI` : 'Up to date'}
            </button>
          </div>` : ''}
      </div>
    </div>
  </section>`;
}

/* ------------------------------------------------------------------
   Local-Only SSC CGL Study Studio (Complete Notes, Tricks, Quiz & Cards)
   ------------------------------------------------------------------ */
function formatSscRich(text) {
  return esc(String(text || '')).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
}

function getFilteredSscNotes() {
  const f = state.ssc.filters;
  const q = (f.search || '').trim().toLowerCase();
  return (state.ssc.notes || []).filter((n) => {
    if (f.bookId !== 'all' && Number(n.ssc_book_id) !== Number(f.bookId)) return false;
    if (f.mastery !== 'all' && n.mastery !== f.mastery) return false;
    if (q) {
      const hay = `${n.title} ${n.subject} ${n.page_spec} ${n.summary} ${n.book_title}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

async function ensureSscStudioLoaded(force = false) {
  if (!state.auth.sscEnabled) return;
  if (state.ssc.loaded && !force) return;
  state.ssc.loading = true;
  if (state.view === 'ssc') renderView();
  try {
    const [booksRes, notesRes] = await Promise.all([
      api('/api/ssc/books'),
      api('/api/ssc/notes'),
    ]);
    state.ssc.books = (booksRes && booksRes.books) || [];
    state.ssc.booksDir = (booksRes && booksRes.ssc_books_dir) || '';
    state.ssc.notes = notesRes || [];
    if (!state.ssc.gen.bookId && state.ssc.books.length) {
      state.ssc.gen.bookId = String(state.ssc.books[0].id);
    }
    if (!state.ssc.selectedNoteId || !state.ssc.notes.some((x) => Number(x.id) === Number(state.ssc.selectedNoteId))) {
      state.ssc.selectedNoteId = state.ssc.notes[0] ? state.ssc.notes[0].id : null;
    }
    state.ssc.loaded = true;
    renderNav();
    if (state.ssc.selectedNoteId) {
      await loadSscNoteDetail(state.ssc.selectedNoteId);
    }
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  } finally {
    state.ssc.loading = false;
    if (state.view === 'ssc') renderView();
  }
}

async function loadSscNoteDetail(noteId, force = false) {
  noteId = Number(noteId);
  if (!noteId) return;
  if (!force && state.ssc.detailCache[noteId]) {
    if (state.view === 'ssc') renderView();
    return;
  }
  try {
    const detail = await api(`/api/ssc/notes/${noteId}`);
    state.ssc.detailCache[noteId] = detail;
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
  if (state.view === 'ssc') renderView();
}

async function uploadSscBookFile(file) {
  if (!file) return;
  state.ssc.uploading = true;
  if (state.view === 'ssc') renderView();
  try {
    const fd = new FormData();
    fd.append('file', file);
    const created = await api('/api/ssc/books/upload', { method: 'POST', body: fd });
    const booksRes = await api('/api/ssc/books');
    state.ssc.books = (booksRes && booksRes.books) || [];
    if (created && created.id) {
      state.ssc.gen.bookId = String(created.id);
    }
    toast(`Added SSC book: ${esc(created.title || file.name)} (${created.total_pages || '?'} pages).`, { icon: 'book' });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  } finally {
    state.ssc.uploading = false;
    if (state.view === 'ssc') renderView();
  }
}

async function adjustSscBookOffset(bookId, nextOffset) {
  try {
    const updated = await api(`/api/ssc/books/${bookId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ page_offset: Number(nextOffset) || 0 }),
    });
    const idx = state.ssc.books.findIndex((b) => Number(b.id) === Number(bookId));
    if (idx !== -1) state.ssc.books[idx] = updated;
    if (state.view === 'ssc') renderView();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function deleteSelectedSscBook(bookId) {
  const b = sscBookById(bookId);
  if (!b) return;
  if (!confirm(`Remove "${b.title}" and its generated SSC notes from your local workspace?`)) return;
  try {
    await api(`/api/ssc/books/${bookId}`, { method: 'DELETE' });
    state.ssc.books = state.ssc.books.filter((x) => Number(x.id) !== Number(bookId));
    state.ssc.notes = state.ssc.notes.filter((n) => Number(n.ssc_book_id) !== Number(bookId));
    state.ssc.gen.bookId = state.ssc.books[0] ? String(state.ssc.books[0].id) : '';
    state.ssc.selectedNoteId = state.ssc.notes[0] ? state.ssc.notes[0].id : null;
    toast('Removed SSC book.', { icon: 'trash' });
    if (state.view === 'ssc') renderView();
    renderNav();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function generateSscNotesNow() {
  const g = state.ssc.gen;
  const bid = Number(g.bookId);
  if (!bid) {
    toast('Upload or select an SSC textbook PDF first.', { kind: 'warn', icon: 'alert' });
    return;
  }
  if (!g.pageSpec.trim()) {
    toast('Enter page numbers (for example: 42-45 or 12, 14).', { kind: 'warn', icon: 'alert' });
    return;
  }
  g.generating = true;
  renderView();
  try {
    const created = await api('/api/ssc/notes/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ssc_book_id: bid,
        page_spec: g.pageSpec.trim(),
        use_printed_pages: Boolean(g.usePrinted),
        extra_focus: g.extraFocus.trim(),
      }),
    });
    state.ssc.detailCache[created.id] = created;
    const notesList = await api('/api/ssc/notes');
    state.ssc.notes = notesList || [];
    state.ssc.selectedNoteId = created.id;
    state.ssc.subtab = 'notes';
    state.ssc.cardIdx = 0;
    state.ssc.cardFlipped = false;
    state.ssc.cardHint = false;
    g.pageSpec = '';
    g.extraFocus = '';
    toast('Complete SSC CGL notes & memory tricks saved!', { icon: 'sparkles' });
    renderNav();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert', duration: 5200 });
  } finally {
    g.generating = false;
    if (state.view === 'ssc') renderView();
  }
}

async function patchSscNoteField(noteId, body, quiet = false) {
  const updated = await api(`/api/ssc/notes/${noteId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  state.ssc.detailCache[noteId] = updated;
  const idx = state.ssc.notes.findIndex((n) => Number(n.id) === Number(noteId));
  if (idx !== -1) {
    state.ssc.notes[idx] = {
      ...state.ssc.notes[idx],
      title: updated.title,
      subject: updated.subject,
      summary: updated.summary,
      mastery: updated.mastery,
      pinned: updated.pinned,
      updated_at: updated.updated_at,
    };
  }
  if (!quiet) toast('Saved permanently to local database.', { icon: 'checkCircle' });
  if (state.view === 'ssc') renderView();
}

function startEditSscNote(note) {
  state.ssc.editing = {
    noteId: note.id,
    title: String(note.title || ''),
    subject: String(note.subject || ''),
    summary: String(note.summary || ''),
    sections: (note.notes_sections || []).map((s) => ({
      heading: String(s.heading || ''),
      pointsText: (s.key_points || []).join('\n'),
      highlighted_terms: s.highlighted_terms || [],
    })),
    oneLinersText: (note.one_liners || []).join('\n'),
    tricksText: (note.memory_tricks || [])
      .map((t) => `${t.target || 'Trick'} | ${t.trick_type || 'Mnemonic'} | ${t.mnemonic || ''} | ${t.explanation || ''}`)
      .join('\n'),
    saving: false,
  };
  renderView();
}

async function saveSscNoteEdits() {
  const ed = state.ssc.editing;
  if (!ed || ed.saving) return;
  ed.saving = true;
  renderView();
  try {
    const cleanSections = ed.sections
      .map((s) => ({
        heading: s.heading.trim() || 'Key Points',
        key_points: s.pointsText.split('\n').map((x) => x.trim()).filter(Boolean),
        highlighted_terms: s.highlighted_terms || [],
      }))
      .filter((s) => s.key_points.length > 0);
    const cleanLiners = ed.oneLinersText.split('\n').map((x) => x.trim()).filter(Boolean);
    const cleanTricks = ed.tricksText
      .split('\n')
      .map((ln) => ln.trim())
      .filter(Boolean)
      .map((ln) => {
        const parts = ln.split('|').map((p) => p.trim());
        if (parts.length >= 3) {
          return { target: parts[0], trick_type: parts[1] || 'Trick', mnemonic: parts[2], explanation: parts.slice(3).join(' · ') };
        }
        return { target: 'Memory Hook', trick_type: 'Trick', mnemonic: ln, explanation: '' };
      });
    await patchSscNoteField(ed.noteId, {
      title: ed.title.trim() || 'Study Note',
      subject: ed.subject.trim(),
      summary: ed.summary.trim(),
      notes_sections: cleanSections,
      one_liners: cleanLiners,
      memory_tricks: cleanTricks,
    });
    state.ssc.editing = null;
  } catch (err) {
    ed.saving = false;
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
  renderView();
}

async function deleteCurrentSscNote(noteId) {
  if (!confirm('Delete this saved SSC study note permanently?')) return;
  try {
    await api(`/api/ssc/notes/${noteId}`, { method: 'DELETE' });
    delete state.ssc.detailCache[noteId];
    state.ssc.notes = state.ssc.notes.filter((n) => Number(n.id) !== Number(noteId));
    state.ssc.selectedNoteId = state.ssc.notes[0] ? state.ssc.notes[0].id : null;
    if (state.ssc.selectedNoteId) await loadSscNoteDetail(state.ssc.selectedNoteId);
    renderNav();
    renderView();
    toast('Study note deleted.', { icon: 'trash' });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function rateSscFlashcard(noteId, cardId, status) {
  try {
    const updated = await api(`/api/ssc/flashcards/${cardId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    });
    const note = state.ssc.detailCache[noteId];
    if (note && Array.isArray(note.flashcards)) {
      const ci = note.flashcards.findIndex((c) => Number(c.id) === Number(cardId));
      if (ci !== -1) note.flashcards[ci] = updated;
      if (note.flashcards.length > 1) {
        state.ssc.cardIdx = (state.ssc.cardIdx + 1) % note.flashcards.length;
        state.ssc.cardFlipped = false;
        state.ssc.cardHint = false;
      }
      const listRow = state.ssc.notes.find((n) => Number(n.id) === Number(noteId));
      if (listRow) {
        listRow.mastered_cards = note.flashcards.filter((c) => c.status === 'mastered').length;
      }
    }
    renderView();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function addCustomSscFlashcard(noteId) {
  const nc = state.ssc.newCard;
  if (!nc.front.trim() || !nc.back.trim()) {
    toast('Enter both Question/Front and Answer/Back.', { kind: 'warn', icon: 'alert' });
    return;
  }
  try {
    const created = await api(`/api/ssc/notes/${noteId}/flashcards`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(nc),
    });
    const note = state.ssc.detailCache[noteId];
    if (note) {
      note.flashcards = [...(note.flashcards || []), created];
      state.ssc.cardIdx = note.flashcards.length - 1;
      state.ssc.cardFlipped = false;
      state.ssc.cardHint = false;
    }
    const listRow = state.ssc.notes.find((n) => Number(n.id) === Number(noteId));
    if (listRow) listRow.card_count = (listRow.card_count || 0) + 1;
    state.ssc.newCard = { front: '', back: '', hint: '' };
    state.ssc.customCardOpen = false;
    toast('Added flashcard!', { icon: 'plus' });
    renderView();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

function sscNotesListItemsHTML(filteredNotes) {
  const s = state.ssc;
  if (s.loading && !s.notes.length) return `<div class="empty">Loading saved SSC notes…</div>`;
  if (!filteredNotes.length) return `<div class="empty" style="padding:18px 8px">No matching saved notes.<br>Upload a book and enter page numbers above!</div>`;
  return filteredNotes.map((n) => `
    <button class="ssc-note-item ${Number(n.id) === Number(s.selectedNoteId) ? 'active' : ''}" data-action="ssc-select-note" data-id="${n.id}">
      <div class="ssc-note-item-top">
        <span class="chip accent" style="font-size:10px">${esc(n.subject || 'GS')}</span>
        <span style="display:flex;align-items:center;gap:5px">
          ${n.pinned ? `<span title="Pinned">★</span>` : ''}
          <span class="ssc-mastery-dot ${esc(n.mastery)}" title="${esc(n.mastery)}"></span>
        </span>
      </div>
      <div class="ssc-note-item-title">${esc(n.title)}</div>
      <div class="ssc-note-item-meta">
        <span>${esc(n.printed_pages_label || n.page_spec)}</span>
        <span>·</span>
        <span>${esc(bookShortTitle(n.book_title))}</span>
        ${n.card_count ? `<span>· ${n.mastered_cards || 0}/${n.card_count} cards</span>` : ''}
      </div>
    </button>`).join('');
}

function refreshSscListOnly() {
  const filteredNotes = getFilteredSscNotes();
  const listEl = $('.ssc-notes-list');
  if (listEl) listEl.innerHTML = sscNotesListItemsHTML(filteredNotes);
  const headEl = $('#sscSavedCountTitle');
  if (headEl) headEl.innerHTML = `${icon('grid')}Saved Notes (${filteredNotes.length})`;
}

function sscStudioView() {
  const s = state.ssc;
  const selBook = sscBookById(s.gen.bookId);
  const filteredNotes = getFilteredSscNotes();
  const note = s.selectedNoteId ? s.detailCache[s.selectedNoteId] : null;
  const editing = s.editing && Number(s.editing.noteId) === Number(s.selectedNoteId) ? s.editing : null;

  return `
  <section class="view">
    <div class="ssc-shell">
      <aside class="ssc-left">
        <div class="ssc-card">
          <div class="ssc-card-head">
            <h3>${icon('book')}SSC Textbook &amp; Page Range</h3>
            <button class="btn btn-sm btn-soft" data-action="ssc-pick-book" ${s.uploading ? 'disabled' : ''}>
              ${icon('upload')}${s.uploading ? 'Uploading…' : '+ PDF'}
            </button>
            <input type="file" id="sscBookFile" accept="application/pdf" style="display:none">
          </div>

          <div class="ssc-book-row">
            <select id="sscGenBookSelect" aria-label="Select SSC Book">
              ${s.books.length ? s.books.map((b) => `<option value="${b.id}" ${Number(b.id) === Number(s.gen.bookId) ? 'selected' : ''}>${esc(b.title)} (${b.total_pages}p)</option>`).join('') : `<option value="">Upload a book PDF first…</option>`}
            </select>
            ${selBook ? `<button class="icon-btn" data-action="ssc-delete-book" data-book="${selBook.id}" title="Remove selected book">${icon('trash')}</button>` : ''}
          </div>

          ${selBook ? `
            <div class="ssc-meta-row">
              <span>${selBook.total_pages} PDF pages · offset ${selBook.page_offset >= 0 ? '+' + selBook.page_offset : selBook.page_offset}</span>
              <span class="offset-ctrl" style="margin-left:auto">
                <button class="vbtn" data-action="ssc-offset" data-book="${selBook.id}" data-dir="-1" title="Decrease book page offset">${icon('minus')}</button>
                <button class="vbtn" data-action="ssc-offset" data-book="${selBook.id}" data-dir="1" title="Increase book page offset">${icon('plus')}</button>
              </span>
            </div>` : `
            <div class="ssc-meta-row">Drop PDFs into <code>ssc_books/</code> or click <b>+ PDF</b> above.</div>`}

          <div class="ssc-gen-grid">
            <div class="ssc-page-row">
              <input id="sscPageSpecInput" type="text" value="${esc(s.gen.pageSpec)}" placeholder="Pages: e.g. 42-46 or 12, 15" aria-label="Page numbers or range">
              <div class="ssc-mode-seg" role="group" aria-label="Page numbering mode">
                <button type="button" class="${!s.gen.usePrinted ? 'on' : ''}" data-action="ssc-page-mode" data-printed="0" title="Raw PDF page numbers">PDF p.</button>
                <button type="button" class="${s.gen.usePrinted ? 'on' : ''}" data-action="ssc-page-mode" data-printed="1" title="Printed book page numbers (uses offset)">Book p.</button>
              </div>
            </div>
            <input id="sscExtraFocusInput" class="edit-input" type="text" value="${esc(s.gen.extraFocus)}" placeholder="Optional focus (e.g. Chronology tricks, Tier 2 traps…)">
            <button class="btn btn-primary" data-action="ssc-generate" ${s.gen.generating || !selBook ? 'disabled' : ''}>
              ${icon('sparkles')}${s.gen.generating ? 'Reading pages & crafting notes + tricks…' : 'Generate Complete SSC Notes'}
            </button>
          </div>
        </div>

        <div class="ssc-card">
          <div class="ssc-card-head">
            <h3 id="sscSavedCountTitle">${icon('grid')}Saved Notes (${filteredNotes.length})</h3>
          </div>
          <div class="ssc-gen-grid" style="margin-bottom:9px">
            <input id="sscSearchInput" class="edit-input" type="search" value="${esc(s.filters.search)}" placeholder="Search saved topics, tricks, pages…">
            <div style="display:flex;gap:5px;flex-wrap:wrap">
              ${['all', 'learning', 'revising', 'mastered'].map((m) => `
                <button class="va-pill ${s.filters.mastery === m ? 'on' : ''}" data-action="ssc-mastery-filter" data-val="${m}">
                  ${m === 'all' ? 'All' : m[0].toUpperCase() + m.slice(1)}
                </button>`).join('')}
            </div>
          </div>
          <div class="ssc-notes-list">
            ${sscNotesListItemsHTML(filteredNotes)}
          </div>
        </div>
      </aside>

      <div class="ssc-detail">
        ${!s.selectedNoteId ? `
          <div class="ssc-hero" style="text-align:center;padding:38px 24px">
            <div style="color:var(--accent);margin-bottom:8px">${icon('bookOpen')}</div>
            <h2 style="margin:0">Your Local SSC CGL Tier 1 &amp; Tier 2 Study Vault</h2>
            <p class="ssc-hero-summary" style="max-width:560px;margin:10px auto 0">
              Upload any textbook PDF (Lucent, NCERT, Parmar, Blackbook, Pinnacle), type exact page numbers like <b>42-46</b>, and get complete structured notes, Hinglish memory tricks, Tier-2 lookalike traps, Tier-1 one-liners, interactive practice MCQs, and active-recall flashcards—saved permanently on your Mac.
            </p>
          </div>` : !note ? `
          <div class="ssc-hero"><div class="sk sk-line w60"></div><div class="sk sk-block" style="margin-top:12px"></div></div>` :
          editing ? sscEditNoteView(editing) : sscNoteDetailView(note)}
      </div>
    </div>
  </section>`;
}

function sscEditNoteView(ed) {
  return `
  <div class="ssc-hero">
    <div class="ssc-hero-top">
      <div><h2>Edit Saved SSC Note</h2></div>
      <div style="display:flex;gap:8px">
        <button class="btn btn-soft btn-sm" data-action="ssc-cancel-edit" ${ed.saving ? 'disabled' : ''}>Cancel</button>
        <button class="btn btn-primary btn-sm" data-action="ssc-save-edit" ${ed.saving ? 'disabled' : ''}>${ed.saving ? 'Saving…' : 'Save Permanently'}</button>
      </div>
    </div>
    <div class="ssc-gen-grid" style="margin-top:12px">
      <label class="edit-label">Title<input class="edit-input" data-ssc-edit="title" value="${esc(ed.title)}"></label>
      <label class="edit-label">Subject<input class="edit-input" data-ssc-edit="subject" value="${esc(ed.subject)}"></label>
      <label class="edit-label">Executive Summary<textarea class="edit-textarea" rows="3" data-ssc-edit="summary">${esc(ed.summary)}</textarea></label>
      ${ed.sections.map((sec, idx) => `
        <div class="edit-sec-block">
          <input class="edit-input" data-ssc-edit="sec-head" data-sec-idx="${idx}" value="${esc(sec.heading)}" placeholder="Section heading">
          <textarea class="edit-textarea" rows="5" data-ssc-edit="sec-pts" data-sec-idx="${idx}" placeholder="One bullet point per line…">${esc(sec.pointsText)}</textarea>
        </div>`).join('')}
      <label class="edit-label">Memory Tricks (one per line: <code>Target | Type | Mnemonic | Explanation</code>)
        <textarea class="edit-textarea" rows="4" data-ssc-edit="tricks">${esc(ed.tricksText)}</textarea>
      </label>
      <label class="edit-label">Rapid Tier-1 One-Liners (one per line)
        <textarea class="edit-textarea" rows="5" data-ssc-edit="liners">${esc(ed.oneLinersText)}</textarea>
      </label>
    </div>
  </div>`;
}

function sscNoteDetailView(note) {
  const s = state.ssc;
  const tab = s.subtab || 'notes';
  const cards = note.flashcards || [];
  const mcqs = note.practice_mcqs || [];
  const mcAns = s.mcqAnswers[note.id] || {};
  const mcqRight = Object.entries(mcAns).filter(([qi, oi]) => mcqs[qi] && Number(mcqs[qi].correct_index) === Number(oi)).length;

  return `
  <div class="ssc-hero">
    <div class="ssc-hero-top">
      <div style="min-width:0;flex:1">
        <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
          <span class="chip accent">${esc(note.subject || 'GS')}</span>
          <span class="chip">${esc(note.exam_focus || 'Tier 1 + Tier 2')}</span>
          <span class="chip">${esc(bookShortTitle(note.book_title))} · ${esc(note.printed_pages_label || note.page_spec)}</span>
          ${note.model ? `<span class="chip">${esc(note.model)}</span>` : ''}
        </div>
        <h2>${esc(note.title)}</h2>
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
        <button class="btn btn-sm ${note.pinned ? 'btn-primary' : 'btn-soft'}" data-action="ssc-toggle-pin" data-id="${note.id}" title="Pin note">${note.pinned ? '★ Pinned' : '☆ Pin'}</button>
        <button class="btn btn-sm btn-soft" data-action="ssc-edit-note" data-id="${note.id}">${icon('edit')}Edit</button>
        <button class="btn btn-sm btn-soft" data-action="ssc-print">${icon('file')}Print Sheet</button>
        <button class="icon-btn" data-action="ssc-delete-note" data-id="${note.id}" title="Delete note">${icon('trash')}</button>
      </div>
    </div>

    ${note.summary ? `<p class="ssc-hero-summary">${formatSscRich(note.summary)}</p>` : ''}

    <div class="ssc-hero-pages">
      <span style="font-size:11.5px;color:var(--ink-3);font-weight:600">Mastery:</span>
      <div class="ssc-mode-seg">
        ${['learning', 'revising', 'mastered'].map((m) => `
          <button type="button" class="${note.mastery === m ? 'on' : ''}" data-action="ssc-set-mastery" data-id="${note.id}" data-val="${m}">
            ${m[0].toUpperCase() + m.slice(1)}
          </button>`).join('')}
      </div>
      <span style="margin-left:auto;display:flex;gap:5px;flex-wrap:wrap;align-items:center">
        <span style="font-size:11px;color:var(--ink-3)">Open PDF Page:</span>
        ${(note.pdf_pages || []).map((p) => {
          const pr = Number(p) + Number(note.book_page_offset || 0);
          const lbl = pr > 0 ? pr : p;
          return `<button class="va-pill" data-action="ssc-view-page" data-book="${note.ssc_book_id}" data-page="${p}" title="View PDF page ${p}">p. ${lbl}</button>`;
        }).join('')}
      </span>
    </div>
  </div>

  <div class="ssc-subtabs">
    <button class="ssc-subtab ${tab === 'notes' ? 'on' : ''}" data-action="ssc-subtab" data-tab="notes">${icon('file')}Complete Notes (${(note.notes_sections || []).length})</button>
    <button class="ssc-subtab ${tab === 'tricks' ? 'on' : ''}" data-action="ssc-subtab" data-tab="tricks">${icon('zap')}Memory Tricks &amp; Traps (${(note.memory_tricks || []).length})</button>
    <button class="ssc-subtab ${tab === 'quiz' ? 'on' : ''}" data-action="ssc-subtab" data-tab="quiz">${icon('target')}Tier 1 &amp; 2 Quiz (${mcqs.length})</button>
    <button class="ssc-subtab ${tab === 'cards' ? 'on' : ''}" data-action="ssc-subtab" data-tab="cards">${icon('repeat')}Flashcards (${cards.length})</button>
  </div>

  ${tab === 'notes' ? `
    ${(note.notes_sections || []).map((sec) => `
      <div class="ssc-sec-card">
        <h4>${icon('checkCircle')}${esc(sec.heading)}</h4>
        <ul class="ssc-points">
          ${(sec.key_points || []).map((pt) => `<li>${formatSscRich(pt)}</li>`).join('')}
        </ul>
      </div>`).join('')}

    ${(note.tables || []).map((tb) => `
      <div class="ssc-sec-card">
        <h4>${icon('grid')}${esc(tb.title || 'Comparison Table')}</h4>
        <div class="ai-table-wrap">${aiTableHTML(tb)}</div>
      </div>`).join('')}

    ${(note.one_liners || []).length ? `
      <div class="ssc-sec-card">
        <h4>${icon('zap')}Rapid Tier-1 10-Second One-Liners</h4>
        <div class="ssc-oneliners">
          ${note.one_liners.map((ln, i) => `<div class="ssc-oneliner"><b>${i + 1}.</b> ${formatSscRich(ln)}</div>`).join('')}
        </div>
      </div>` : ''}
  ` : ''}

  ${tab === 'tricks' ? `
    ${(note.memory_tricks || []).length ? `
      <div class="ssc-trick-grid">
        ${note.memory_tricks.map((tr) => `
          <div class="ssc-trick-card">
            <span class="ssc-trick-type">${esc(tr.trick_type || 'Memory Trick')}</span>
            <h4 style="font-size:14px;font-weight:670">${esc(tr.target)}</h4>
            <div class="ssc-trick-mnemonic">${formatSscRich(tr.mnemonic)}</div>
            ${tr.explanation ? `<p style="font-size:12.5px;color:var(--ink-2);line-height:1.5">${formatSscRich(tr.explanation)}</p>` : ''}
          </div>`).join('')}
      </div>` : `<div class="ssc-sec-card"><p class="empty">No AI memory tricks saved for this batch—add your own below or edit this note.</p></div>`}

    ${(note.exam_traps || []).length ? `
      <div class="ssc-sec-card">
        <h4>${icon('alert')}SSC Tier-1 &amp; Tier-2 Examiner Confusion Traps</h4>
        <div style="display:flex;flex-direction:column;gap:10px">
          ${note.exam_traps.map((tp) => `
            <div class="ssc-trap-card">
              <div style="font-weight:670;font-size:13.5px">${esc(tp.trap_title)}</div>
              <div class="ssc-trap-vs">
                <div class="ssc-trap-box">${formatSscRich(tp.lookalike_a)}</div>
                <div class="ssc-trap-box">${formatSscRich(tp.lookalike_b)}</div>
              </div>
              <div style="font-size:12.5px;color:var(--accent);font-weight:600">Rule: ${formatSscRich(tp.clarity_rule)}</div>
            </div>`).join('')}
        </div>
      </div>` : ''}

    <div class="ssc-sec-card">
      <h4>${icon('highlight')}My Personal Trick &amp; Extra Shortcut Box</h4>
      <textarea id="sscCustomNoteBox" class="edit-textarea" rows="4" placeholder="Write your own Hinglish trick, extra book line, or weak point to remember…">${esc(note.custom_notes || '')}</textarea>
      <div style="display:flex;justify-content:flex-end;margin-top:8px">
        <button class="btn btn-primary btn-sm" data-action="ssc-save-custom" data-id="${note.id}" ${s.customSaving ? 'disabled' : ''}>
          ${icon('check')}${s.customSaving ? 'Saving…' : 'Save Personal Trick'}
        </button>
      </div>
    </div>
  ` : ''}

  ${tab === 'quiz' ? `
    <div class="ssc-sec-card" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">
      <div><b>Practice Quiz (Tier 1 &amp; Tier 2 Statement Patterns)</b> · Scored <b>${mcqRight} / ${mcqs.length}</b></div>
      <button class="btn btn-sm btn-soft" data-action="ssc-mcq-reset" data-id="${note.id}">${icon('refresh')}Reset Quiz</button>
    </div>
    ${mcqs.length ? mcqs.map((q, qi) => {
      const picked = mcAns[qi];
      const answered = picked !== undefined;
      return `
      <div class="ssc-mcq">
        <div style="display:flex;gap:8px;align-items:center;margin-bottom:6px">
          <span class="chip ${q.tier && q.tier.includes('2') ? 'accent' : ''}">${esc(q.tier || 'Tier 1')}</span>
          <span style="font-size:11.5px;color:var(--ink-3)">Question ${qi + 1}</span>
        </div>
        <div style="font-size:14px;font-weight:620;line-height:1.5;white-space:pre-line">${formatSscRich(q.question)}</div>
        <div class="ssc-mcq-opts">
          ${(q.options || []).map((opt, oi) => {
            let cls = 'ssc-opt';
            if (answered) {
              if (Number(oi) === Number(q.correct_index)) cls += ' correct';
              else if (Number(oi) === Number(picked)) cls += ' wrong';
            }
            return `<button class="${cls}" data-action="ssc-mcq-pick" data-id="${note.id}" data-qidx="${qi}" data-opt="${oi}">${String.fromCharCode(65 + oi)}. ${formatSscRich(opt)}</button>`;
          }).join('')}
        </div>
        ${answered && q.explanation ? `<div style="margin-top:9px;padding:9px 11px;border-radius:8px;background:var(--bg-2);font-size:12.5px;color:var(--ink-2)"><b>Explanation:</b> ${formatSscRich(q.explanation)}</div>` : ''}
      </div>`;
    }).join('') : `<div class="ssc-sec-card"><p class="empty">No practice questions generated for this batch.</p></div>`}
  ` : ''}

  ${tab === 'cards' ? sscFlashcardsTabHTML(note, cards) : ''}
  `;
}

function sscFlashcardsTabHTML(note, cards) {
  const s = state.ssc;
  const idx = cards.length ? clamp(s.cardIdx, 0, cards.length - 1) : 0;
  const card = cards[idx] || null;
  const masteredCnt = cards.filter((c) => c.status === 'mastered').length;

  return `
    <div class="ssc-sec-card" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">
      <div><b>Active Recall Deck</b> · ${masteredCnt}/${cards.length} mastered</div>
      <button class="btn btn-sm btn-soft" data-action="ssc-card-add-toggle">${icon('plus')}Add Custom Flashcard</button>
    </div>

    ${s.customCardOpen ? `
      <div class="ssc-sec-card ssc-gen-grid">
        <input id="sscNewCardFront" class="edit-input" value="${esc(s.newCard.front)}" placeholder="Question / Front…">
        <input id="sscNewCardBack" class="edit-input" value="${esc(s.newCard.back)}" placeholder="Answer / Trick…">
        <input id="sscNewCardHint" class="edit-input" value="${esc(s.newCard.hint)}" placeholder="Optional short hint…">
        <div style="display:flex;gap:8px;justify-content:flex-end">
          <button class="btn btn-sm btn-soft" data-action="ssc-card-add-toggle">Cancel</button>
          <button class="btn btn-sm btn-primary" data-action="ssc-card-add-save" data-id="${note.id}">Save Card</button>
        </div>
      </div>` : ''}

    ${card ? `
      <div class="ssc-flash-stage" data-action="ssc-card-flip" title="Click to flip card">
        <div style="display:flex;gap:6px;align-items:center">
          <span class="chip">${idx + 1} / ${cards.length}</span>
          <span class="chip ${card.status === 'mastered' ? 'accent' : ''}">${esc(card.status)}</span>
        </div>
        <div class="fc-q">${formatSscRich(card.front)}</div>
        ${s.cardHint && card.hint && !s.cardFlipped ? `<div style="font-size:12px;color:var(--warn)">Hint: ${esc(card.hint)}</div>` : ''}
        ${s.cardFlipped ? `<div class="fc-a">${formatSscRich(card.back)}</div>` : `<div style="font-size:11.5px;color:var(--ink-3)">Click anywhere on card to reveal answer</div>`}
      </div>
      <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap">
        <button class="btn btn-sm btn-soft" data-action="ssc-card-nav" data-dir="-1" ${cards.length <= 1 ? 'disabled' : ''}>${icon('left')}Prev</button>
        ${card.hint && !s.cardFlipped ? `<button class="btn btn-sm btn-soft" data-action="ssc-card-hint">Show Hint</button>` : ''}
        <button class="btn btn-sm btn-soft" data-action="ssc-card-rate" data-id="${note.id}" data-cid="${card.id}" data-status="hard" style="color:var(--warn)">Need Revision</button>
        <button class="btn btn-sm btn-primary" data-action="ssc-card-rate" data-id="${note.id}" data-cid="${card.id}" data-status="mastered">${icon('check')}Mastered</button>
        <button class="btn btn-sm btn-soft" data-action="ssc-card-nav" data-dir="1" ${cards.length <= 1 ? 'disabled' : ''}>Next${icon('right')}</button>
      </div>` : `<div class="ssc-sec-card"><p class="empty">No flashcards yet. Click <b>Add Custom Flashcard</b> above.</p></div>`}

    ${note.source_excerpt ? `
      <details class="ssc-sec-card">
        <summary style="cursor:pointer;font-weight:650;font-size:13px">View Saved Textbook Extracted Text (${esc(note.printed_pages_label || note.page_spec)})</summary>
        <pre style="white-space:pre-wrap;font-family:var(--font-ui);font-size:12.5px;line-height:1.55;color:var(--ink-2);margin-top:10px;max-height:360px;overflow:auto">${esc(note.source_excerpt)}</pre>
      </details>` : ''}
  `;
}

/* ------------------------------------------------------------------
   Lightweight Library & Upload Modal (Topbar Folder Action)
   ------------------------------------------------------------------ */
function openLibraryModal() {
  state.libraryOpen = true;
  $('#libraryOverlay').classList.add('open');
  refreshLibraryModal();
}
function closeLibraryModal() {
  state.libraryOpen = false;
  $('#libraryOverlay').classList.remove('open');
}
function refreshLibraryModal() {
  const disk = (state.stats && state.stats.disk) || {};
  const untracedCnt = state.questions.filter((q) => !q.top_match_type).length;
  $('#libraryModal').innerHTML = `
    <div class="modal-head">
      <div><h2>Library PDFs &amp; Folders</h2><p>Drop a new textbook or PYQ PDF, or click Sync in the topbar to scan local folders.</p></div>
      <button class="icon-btn" data-action="close-library" aria-label="Close">${icon('x')}</button>
    </div>
    <div class="lookup-body" style="display:flex;flex-direction:column;gap:14px">
      <div class="folder-row" style="border:1px solid var(--line);border-radius:10px">
        <div class="folder-ic">${icon('book')}</div>
        <div style="min-width:0"><div class="folder-path">${esc(disk.books_dir || 'books_pdfs')}</div></div>
        <span class="folder-meta">${disk.book_pdfs_on_disk ?? state.books.length} Book PDFs</span>
      </div>
      <div class="folder-row" style="border:1px solid var(--line);border-radius:10px">
        <div class="folder-ic">${icon('file')}</div>
        <div style="min-width:0"><div class="folder-path">${esc(disk.pyqs_dir || 'pyq_pdfs')}</div></div>
        <span class="folder-meta">${disk.pyq_pdfs_on_disk ?? state.papers.length} PYQ PDFs</span>
      </div>
      <div class="lib-grid" style="margin-bottom:0">
        <div class="dropzone" data-drop="book" data-action="pick-book" role="button" tabindex="0">
          <div class="dz-icon">${icon('book')}</div>
          <div class="dz-title">Upload textbook PDF</div>
          <div class="dz-sub">Indexed into books_pdfs/</div>
        </div>
        <div class="dropzone" data-drop="paper" data-action="pick-paper" role="button" tabindex="0">
          <div class="dz-icon">${icon('file')}</div>
          <div class="dz-title">Upload PYQ paper PDF</div>
          <div class="dz-sub">Parsed &amp; auto-traced from pyq_pdfs/</div>
        </div>
        <input type="file" id="bookFile" accept="application/pdf" hidden>
        <input type="file" id="paperFile" accept="application/pdf" hidden>
      </div>
      <div style="display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap">
        ${untracedCnt > 0 ? `<button class="btn btn-sm btn-soft" data-action="trace-untraced">${icon('target')}Trace ${untracedCnt} untraced</button>` : ''}
        <button class="btn btn-primary btn-sm" data-action="sync-folders">${icon('refresh')}Sync folders now</button>
      </div>
    </div>`;
}

function lookupSkeleton() {
  return `<div class="lookup-skel">
    <div class="sk sk-line w45" style="height:18px"></div>
    <div class="sk sk-block"></div>
    <div class="sk sk-line w80"></div><div class="sk sk-line w60"></div>
  </div>`;
}

function lookupResultHTML(r) {
  const valid = (r.mappings || []).filter((m) => m.match_type && m.match_type !== 'not_found');
  const top = valid[0] || null;
  if (!top) {
    return `<div class="lookup-empty">${icon('search')}<div><b>No confident match found.</b><br>Try including more clinical keywords or check if that reference book is synced.</div></div>`;
  }
  const pct = Math.round((top.confidence || 0) * 100);
  const intel = r.intel || {};
  const freq = r.frequency || {};
  const repeats = freq.matches || [];
  const terms = [...(intel.anchors || []), ...(intel.keywords || [])];

  return `
    <div class="lr-head">
      <span class="src-cert ${certClass(pct)}" style="height:24px;font-size:11px">${pct}% · ${esc(matchLabel(pct, top.match_type))}</span>
      ${(intel.domains || []).slice(0, 2).map((d) => `<span class="chip">${esc(d)}</span>`).join('')}
      ${state.lookup.saved ? `<span class="chip accent">${icon('check')}Added to Bank</span>` : ''}
    </div>
    <div class="lr-grid">
      <div class="lr-main">
        ${valid.slice(0, 3).map((m, i) => `
          <div class="lr-source">
            <div class="lr-src-top">
              <span class="rank ${i === 0 ? 'top' : ''}">#${i + 1}</span>
              <span>${esc(bookShortTitle(m.book_title))}</span>
              <span class="src-cert ${certClass(Math.round((m.confidence || 0) * 100))}">${Math.round((m.confidence || 0) * 100)}%</span>
            </div>
            <div class="lr-crumb">${esc(m.chunk_breadcrumb || '')} · Book p. ${esc(m.printed_page || m.pdf_page)} (PDF ${m.pdf_page})</div>
            ${m.matched_quote ? `<div class="lr-excerpt">${highlightTerms(m.matched_quote, terms)}</div>` : ''}
          </div>`).join('')}
        <div class="lr-repeats">${repeats.length ? `Seen in <b>${repeats.length}</b> past PYQ${repeats.length > 1 ? 's' : ''}: ${repeats.slice(0, 3).map((x) => `${x.year || ''} Q${x.question_num || x.question_id}`).join(' · ')}` : 'Not seen in earlier indexed papers.'}</div>
        <div class="lr-save">
          <button class="btn btn-primary btn-sm" data-action="save-lookup" ${state.lookup.saved ? 'disabled' : ''}>${icon('plus')}${state.lookup.saved ? 'Added to Question Bank' : 'Add to PYQs list'}</button>
          <button class="btn btn-soft btn-sm" data-action="lookup-open-page" data-book="${top.book_id}" data-page="${top.pdf_page}">${icon('bookOpen')}Open page in viewer</button>
        </div>
      </div>
      <div class="mini-pdf" style="cursor:pointer" data-action="lookup-open-page" data-book="${top.book_id}" data-page="${top.pdf_page}" title="Click to open full textbook page viewer">
        <img src="/api/books/${top.book_id}/page/${top.pdf_page}/render?dpi=145" alt="Textbook preview">
        <div class="pdf-hl-layer">
          ${(top.highlight_boxes || []).map((b) => `<div class="hl-rect" style="left:${(b[0] * 100).toFixed(2)}%;top:${(b[1] * 100).toFixed(2)}%;width:${((b[2] - b[0]) * 100).toFixed(2)}%;height:${((b[3] - b[1]) * 100).toFixed(2)}%"></div>`).join('')}
        </div>
      </div>
    </div>`;
}

async function runTextLookup(text) {
  if (!text || text.trim().length < 5) {
    toast('Enter a question to trace.', { kind: 'warn', icon: 'alert' });
    return;
  }
  state.lookup.text = text;
  state.lookup.loading = true;
  state.lookup.result = null;
  state.lookup.saved = false;
  if (state.view === 'lookup') renderView();
  try {
    const bookIds = state.lookup.bookId && state.lookup.bookId !== 'all' ? [Number(state.lookup.bookId)] : null;
    state.lookup.result = await api('/api/trace/adhoc', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, book_ids: bookIds, save_to_bank: false }),
    });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  } finally {
    state.lookup.loading = false;
    if (state.view === 'lookup') renderView();
  }
}

async function runImageLookup(file) {
  if (!file) return;
  state.lookup.ocrName = file.name;
  state.lookup.loading = true;
  state.lookup.result = null;
  state.lookup.ocrText = '';
  state.lookup.saved = false;
  if (state.view === 'lookup') renderView();
  try {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('save_to_bank', 'false');
    const res = await api('/api/trace/image', { method: 'POST', body: fd });
    state.lookup.ocrText = res.extracted_text || '';
    state.lookup.text = res.extracted_text || '';
    state.lookup.result = res;
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  } finally {
    state.lookup.loading = false;
    if (state.view === 'lookup') renderView();
  }
}

async function saveLookupToBank() {
  const txt = state.lookup.text || state.lookup.ocrText || '';
  if (!txt.trim()) return;
  try {
    const bookIds = state.lookup.bookId && state.lookup.bookId !== 'all' ? [Number(state.lookup.bookId)] : null;
    const res = await api('/api/trace/adhoc', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: txt, book_ids: bookIds, save_to_bank: true }),
    });
    state.lookup.saved = true;
    await reloadLibraryData();
    const newId = res.question && res.question.id;
    if (newId) state.detailCache[newId] = res;
    toast('Added to PYQs list.', {
      icon: 'checkCircle',
      action: newId ? { label: 'View in Bank', fn: () => { state.selectedId = newId; setView('bank'); } } : null,
    });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

/* ------------------------------------------------------------------
   Backend Actions & Data Loading
   ------------------------------------------------------------------ */
async function loadQuestionDetail(qid) {
  if (!qid) return;
  const reqSeq = (state.detailReqSeq += 1);
  if (state.detailCache[qid]) {
    state.detailLoading = false;
    renderBankDetailOnly(qid);
    return;
  }
  state.detailLoading = true;
  renderBankDetailOnly(qid);
  try {
    const detail = await api(`/api/questions/${qid}`);
    state.detailCache[qid] = detail;
    if (reqSeq === state.detailReqSeq && Number(state.selectedId) === Number(qid)) {
      state.detailLoading = false;
      renderBankDetailOnly(qid);
    }
  } catch (err) {
    if (reqSeq === state.detailReqSeq) {
      state.detailLoading = false;
      toast(esc(err.message), { kind: 'bad', icon: 'alert' });
    }
  }
}

function renderBankDetailOnly(qid) {
  if (state.view !== 'bank') return;
  const detailEl = $('#qdetail');
  if (!detailEl) return;
  const summary = state.questions.find((q) => Number(q.id) === Number(qid));
  const detail = state.detailCache[qid];
  if (!summary) return;
  detailEl.innerHTML = state.detailLoading || !detail ? detailSkeleton() : detailHTML(summary, detail);
}

function closeMobileDetail(fromPopState = false) {
  state.mobileDetailOpen = false;
  const bankViewEl = $('.view-bank');
  const bankBody = $('.bank-body');
  if (bankViewEl) bankViewEl.classList.remove('mobile-detail-mode');
  if (bankBody) bankBody.classList.remove('mobile-detail-active');
  if (!fromPopState && window.innerWidth <= 860 && window.history.state && window.history.state.mobileDetail) {
    try { window.history.back(); } catch (_) {}
  }
}

function stepMobileQuestion(dir) {
  const list = getFilteredQuestions();
  if (!list.length) return;
  const idx = list.findIndex((q) => Number(q.id) === Number(state.selectedId));
  const nextIdx = clamp((idx < 0 ? 0 : idx) + Number(dir || 0), 0, list.length - 1);
  if (list[nextIdx]) {
    selectQuestion(list[nextIdx].id, { skipHistoryPush: true });
    const det = $('#qdetail');
    if (det) det.scrollTop = 0;
  }
}

function selectQuestion(qid, opts = {}) {
  qid = Number(qid);
  if (!qid) return;
  state.selectedId = qid;
  const wasOpen = state.mobileDetailOpen;
  state.mobileDetailOpen = true;
  if (window.innerWidth <= 860) {
    const bankViewEl = $('.view-bank');
    const bankBody = $('.bank-body');
    if (bankViewEl) bankViewEl.classList.add('mobile-detail-mode');
    if (bankBody) bankBody.classList.add('mobile-detail-active');
    if (!wasOpen && !opts.skipHistoryPush) {
      try { window.history.pushState({ mobileDetail: true, qid }, ''); } catch (_) {}
    }
  }
  $$('.qitem').forEach((el) => {
    const isAct = Number(el.dataset.qid) === qid;
    el.classList.toggle('active', isAct);
    el.setAttribute('aria-pressed', String(isAct));
  });
  const active = $('.qitem.active');
  if (active) active.scrollIntoView({ block: 'nearest' });
  loadQuestionDetail(qid);
}

async function traceSingleQuestion(qid, useDeepAI = false) {
  qid = Number(qid);
  if (useDeepAI) state.deepLoading[qid] = true;
  else state.tracing[qid] = true;
  renderBankDetailOnly(qid);

  try {
    const endpoint = useDeepAI ? `/api/questions/${qid}/ai-deep-trace` : `/api/questions/${qid}/trace`;
    const detail = await api(endpoint, { method: 'POST' });
    state.detailCache[qid] = detail;
    await refreshQuestionSummary(qid, detail);
    const top = (detail.mappings || [])[0];
    if (top && top.match_type !== 'not_found') {
      toast(
        `${useDeepAI ? 'AI Deep Find complete' : 'Re-traced'} — <b>${esc(bookShortTitle(top.book_title))} p. ${esc(top.printed_page || top.pdf_page)}</b> (${Math.round(top.confidence * 100)}%)`,
        { icon: useDeepAI ? 'sparkles' : 'refresh' }
      );
      if (state.dock.open && Number(state.dock.sourceQ) === qid) {
        openSource(qid, 0);
      }
    } else {
      toast('No matching passage found in indexed books.', { kind: 'warn', icon: 'alert' });
    }
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  } finally {
    state.deepLoading[qid] = false;
    state.tracing[qid] = false;
    renderBankDetailOnly(qid);
    refreshBankListOnly();
    renderRail();
  }
}

async function refreshQuestionSummary(qid, detail) {
  const idx = state.questions.findIndex((q) => Number(q.id) === Number(qid));
  if (idx === -1 || !detail) return;
  const top = (detail.mappings || [])[0] || null;
  const copy = { ...state.questions[idx] };
  copy.top_book_id = top ? top.book_id : null;
  copy.top_book_title = top ? top.book_title : null;
  copy.top_pdf_page = top ? top.pdf_page : null;
  copy.top_printed_page = top ? top.printed_page : null;
  copy.top_match_type = top ? top.match_type : null;
  copy.top_confidence = top ? top.confidence : 0;
  copy.top_verified_status = top ? top.verified_status : 'unreviewed';
  copy.top_ai_enhanced = top ? (top.ai_enhanced ? 1 : 0) : 0;
  if (detail.intel && detail.intel.domains) copy.domains = detail.intel.domains;
  copy._hay = buildQuestionSearchHay(copy);
  state.questions[idx] = copy;
  state.qVersion += 1;
}

async function verifyPrimaryMapping(qid, mid, val) {
  try {
    await api(`/api/mappings/${mid}/verify`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: val }),
    });
    const d = state.detailCache[qid];
    if (d && (d.mappings || []).length) {
      d.mappings[0].verified_status = val;
    }
    const qi = state.questions.findIndex((q) => Number(q.id) === Number(qid));
    if (qi !== -1) state.questions[qi].top_verified_status = val;
    toast(val === 'confirmed' ? 'Source confirmed.' : 'Flagged as wrong — try Re-trace or Deep Find.', {
      icon: val === 'confirmed' ? 'checkCircle' : 'alert',
      kind: val === 'confirmed' ? '' : 'warn',
    });
    renderBankDetailOnly(qid);
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function generateExamAnswer(qid, refresh = false) {
  qid = Number(qid);
  if (state.answerLoading[qid]) return;
  delete state.editingAnswer[qid];
  state.answerLoading[qid] = true;
  renderBankDetailOnly(qid);
  try {
    const note = await api(`/api/questions/${qid}/ai-answer?refresh=${refresh ? 'true' : 'false'}`, { method: 'POST' });
    if (state.detailCache[qid]) {
      state.detailCache[qid].ai_note = note;
    }
    toast('Exam-oriented answer ready.', { icon: 'sparkles' });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert', duration: 4800 });
  } finally {
    state.answerLoading[qid] = false;
    renderBankDetailOnly(qid);
  }
}

function startEditAnswer(qid) {
  qid = Number(qid);
  if (state.editingAnswer[qid]) {
    delete state.editingAnswer[qid];
    renderBankDetailOnly(qid);
    return;
  }
  const note = state.detailCache[qid]?.ai_note || {};
  const rawSecs = Array.isArray(note.sections) && note.sections.length
    ? note.sections
    : [{ heading: 'Key Points', bullets: [], citations: [] }];
  state.editingAnswer[qid] = {
    summary: String(note.summary || ''),
    sections: rawSecs.map((sec) => ({
      heading: String(sec.heading || ''),
      bulletsText: Array.isArray(sec.bullets) ? sec.bullets.join('\n') : '',
      citations: sec.citations || [],
    })),
    pearlsText: Array.isArray(note.pearls) ? note.pearls.join('\n') : '',
    saving: false,
  };
  renderBankDetailOnly(qid);
}

function cancelEditAnswer(qid) {
  delete state.editingAnswer[Number(qid)];
  renderBankDetailOnly(Number(qid));
}

function addEditAnswerSection(qid) {
  const draft = state.editingAnswer[Number(qid)];
  if (!draft) return;
  draft.sections.push({ heading: '', bulletsText: '', citations: [] });
  renderBankDetailOnly(Number(qid));
}

function removeEditAnswerSection(qid, secIdx) {
  const draft = state.editingAnswer[Number(qid)];
  if (!draft || draft.sections.length <= 1) return;
  draft.sections.splice(Number(secIdx), 1);
  renderBankDetailOnly(Number(qid));
}

async function saveEditAnswer(qid) {
  qid = Number(qid);
  const draft = state.editingAnswer[qid];
  if (!draft || draft.saving) return;
  draft.saving = true;
  renderBankDetailOnly(qid);
  try {
    const sectionsPayload = draft.sections
      .map((s) => ({
        heading: s.heading.trim() || 'Key Points',
        bullets: s.bulletsText.split('\n').map((l) => l.trim()).filter(Boolean),
        citations: s.citations || [],
      }))
      .filter((s) => s.bullets.length > 0 || s.heading);
    const pearlsPayload = draft.pearlsText.split('\n').map((l) => l.trim()).filter(Boolean);
    const updatedNote = await api(`/api/questions/${qid}/ai-answer`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        summary: draft.summary.trim(),
        sections: sectionsPayload,
        pearls: pearlsPayload,
      }),
    });
    state.lastWriteAt = Date.now();
    if (state.detailCache[qid]) {
      state.detailCache[qid].ai_note = updatedNote;
    }
    delete state.editingAnswer[qid];
    toast('Saved exam answer permanently.', { icon: 'checkCircle' });
  } catch (err) {
    draft.saving = false;
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  } finally {
    renderBankDetailOnly(qid);
  }
}

function startEditSource(qid, mid) {
  qid = Number(qid);
  mid = Number(mid);
  if (state.editingSource[mid]) {
    delete state.editingSource[mid];
    renderBankDetailOnly(qid);
    return;
  }
  const detail = state.detailCache[qid];
  const m = (detail?.mappings || []).find((x) => Number(x.id) === mid);
  if (!m) return;
  state.sourcesExpanded[qid] = true;
  state.editingSource[mid] = {
    book_id: Number(m.book_id || (state.books[0] ? state.books[0].id : 0)),
    printed_page: String(m.printed_page || m.pdf_page || ''),
    matched_quote: String(m.matched_quote || ''),
    explanation: String(m.explanation || ''),
    saving: false,
  };
  renderBankDetailOnly(qid);
}

function cancelEditSource(qid, mid) {
  delete state.editingSource[Number(mid)];
  renderBankDetailOnly(Number(qid));
}

async function saveEditSource(qid, mid) {
  qid = Number(qid);
  mid = Number(mid);
  const draft = state.editingSource[mid];
  if (!draft || draft.saving) return;
  draft.saving = true;
  renderBankDetailOnly(qid);
  try {
    const updatedDetail = await api(`/api/mappings/${mid}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        book_id: Number(draft.book_id),
        printed_page: draft.printed_page.trim(),
        matched_quote: draft.matched_quote.trim(),
        explanation: draft.explanation.trim(),
      }),
    });
    state.lastWriteAt = Date.now();
    state.detailCache[qid] = updatedDetail;
    delete state.editingSource[mid];
    await refreshQuestionSummary(qid, updatedDetail);
    refreshBankListOnly();
    toast('Textbook source updated & saved permanently.', { icon: 'checkCircle' });
    if (state.dock.open && Number(state.dock.sourceQ) === qid) {
      const mIdx = (updatedDetail.mappings || []).findIndex((x) => Number(x.id) === mid);
      openSource(qid, mIdx >= 0 ? mIdx : 0);
    }
  } catch (err) {
    draft.saving = false;
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  } finally {
    renderBankDetailOnly(qid);
  }
}

function openLightboxFromAction(el) {
  const qid = Number(el.dataset.qid);
  const vIdx = Number(el.dataset.vidx);
  const srcType = el.dataset.visualSrc || 'detail';
  const detail = state.detailCache[qid];
  if (!detail) return;
  let vis = null;
  if (srcType === 'mapping') {
    const mid = Number(el.dataset.mid);
    const m = (detail.mappings || []).find((x) => Number(x.id) === mid);
    vis = m && m.visuals ? m.visuals[vIdx] : null;
  } else {
    vis = detail.visuals ? detail.visuals[vIdx] : null;
  }
  if (!vis) return;
  state.lightbox = vis;
  renderLightboxModal();
  const ov = $('#lightboxOverlay');
  if (ov) ov.classList.add('open');
}

function closeLightbox() {
  state.lightbox = null;
  const ov = $('#lightboxOverlay');
  if (ov) ov.classList.remove('open');
}

function renderLightboxModal() {
  const modal = $('#lightboxModal');
  const v = state.lightbox;
  if (!modal || !v) return;
  const hiResUrl = String(v.image_url || '').replace(/dpi=\d+/, 'dpi=240');
  modal.innerHTML = `
    <div class="modal-head">
      <div>
        <h2>${esc(v.title || 'Textbook Visual')}</h2>
        <p>${esc(bookShortTitle(v.book_title))} · Book p. ${esc(v.printed_page || v.pdf_page)} (PDF p. ${v.pdf_page})</p>
      </div>
      <button class="btn btn-sm btn-soft" data-action="lightbox-open-page" data-book="${v.book_id}" data-page="${v.pdf_page}">${icon('bookOpen')}Open PDF page</button>
      <button class="icon-btn" data-action="close-lightbox" aria-label="Close zoom viewer">${icon('x')}</button>
    </div>
    <div class="lightbox-body">
      <div class="lightbox-img-stage">
        <img src="${esc(hiResUrl)}" alt="${esc(v.title)}">
      </div>
      ${v.table_data && v.table_data.headers && v.table_data.rows && v.table_data.rows.length ? `
        <div class="lightbox-table">${aiTableHTML(v.table_data)}</div>` : ''}
    </div>
  `;
}

async function updateBookOffset(bookId, newOffset) {
  const b = bookById(bookId);
  if (!b) return;
  newOffset = clamp(Number(newOffset) || 0, -250, 250);
  try {
    const updated = await api(`/api/books/${bookId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ page_offset: newOffset }),
    });
    Object.assign(b, updated);
    delete state.heatmapCache[bookId];
    renderView();
    if (state.dock.open && Number(state.dock.bookId) === Number(bookId)) renderDock();
    toast(`Page offset updated to ${newOffset >= 0 ? '+' + newOffset : newOffset}.`, { icon: 'target' });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function triggerSyncFolders() {
  try {
    await api('/api/sync?auto_trace=true&force_retrace=false', { method: 'POST' });
    state.job.running = true;
    state.job.message = 'Starting folder sync…';
    renderJobUI();
    startJobPolling();
    toast('Folder sync started in the background.', { icon: 'refresh' });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function triggerTraceUntraced() {
  try {
    await api('/api/questions/trace-all?only_untraced=true', { method: 'POST' });
    state.job.running = true;
    state.job.message = 'Tracing untraced questions…';
    renderJobUI();
    startJobPolling();
    toast('Tracing untraced questions…', { icon: 'target' });
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function triggerBatchUpgrade() {
  state.batchRunning = true;
  renderView();
  try {
    const res = await api('/api/ai/batch-enhance', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode: 'uncertain', max_confidence: 0.75, limit: 40 }),
    });
    if (!res.started) {
      state.batchRunning = false;
      toast(esc(res.message || 'Nothing to upgrade.'), { icon: 'checkCircle' });
      renderView();
      return;
    }
    state.job.running = true;
    state.job.message = `AI-enhancing ${res.count} uncertain questions…`;
    renderJobUI();
    startJobPolling();
    toast(`Upgrading ${res.count} uncertain matches with AI…`, { icon: 'sparkles' });
  } catch (err) {
    state.batchRunning = false;
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
    renderView();
  }
}

async function uploadPdfFile(kind, file) {
  if (!file) return;
  const endpoint = kind === 'book' ? '/api/books/upload' : '/api/pyqs/upload';
  const fd = new FormData();
  fd.append('file', file);
  fd.append('subject', '');
  try {
    const res = await api(endpoint, { method: 'POST', body: fd });
    toast(`Uploaded <b>${esc(res.filename)}</b> — indexing started.`, { icon: 'upload' });
    if (res.background) {
      state.job.running = true;
      state.job.message = `Processing ${res.filename}…`;
      renderJobUI();
      startJobPolling();
    } else {
      await reloadLibraryData();
    }
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function removeBook(bookId) {
  const b = bookById(bookId);
  if (!b || !confirm(`Remove "${b.title}" from the search index? (PDF file on disk stays intact.)`)) return;
  try {
    await api(`/api/books/${bookId}`, { method: 'DELETE' });
    if (state.dock.open && Number(state.dock.bookId) === Number(bookId)) closeDock();
    toast(`Removed ${esc(b.title)} from index.`, { kind: 'warn', icon: 'trash' });
    await reloadLibraryData();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function removePaper(paperId) {
  if (!confirm('Remove this PYQ paper and its questions from the index? (PDF file on disk stays intact.)')) return;
  try {
    await api(`/api/pyqs/${paperId}`, { method: 'DELETE' });
    toast('Paper removed from bank.', { kind: 'warn', icon: 'trash' });
    await reloadLibraryData();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

async function reloadLibraryData() {
  const [stats, books, papers, questions, aiStatus] = await Promise.all([
    api('/api/stats'),
    api('/api/books'),
    api('/api/pyqs'),
    api('/api/questions?limit=5000'),
    api('/api/ai/status').catch(() => state.aiStatus),
  ]);
  state.stats = stats;
  if (stats && typeof stats.revision === 'number') state.lastRevision = stats.revision;
  state.books = books || [];
  state.papers = papers || [];
  state.questions = (questions || []).map((q) => ({ ...q, _hay: buildQuestionSearchHay(q) }));
  state.qVersion += 1;
  state.bankLimit = 80;
  state.aiStatus = aiStatus;
  state.detailCache = {};
  state.heatmapCache = {};
  state.analytics = null;
  state.batchRunning = false;

  if (stats && stats.job) {
    state.job = stats.job;
    if (stats.job.running) startJobPolling();
  }
  if (!state.selectedId || !state.questions.some((q) => Number(q.id) === Number(state.selectedId))) {
    state.selectedId = state.questions[0] ? state.questions[0].id : null;
  }
  renderView();
  if (state.libraryOpen) refreshLibraryModal();
  if (state.view === 'bank' && state.selectedId) loadQuestionDetail(state.selectedId);
  if (state.view === 'analytics') ensureAnalyticsLoaded(true);
}

document.addEventListener('click', (e) => {
  const pop = $('#taskPop');
  if (state.taskPanelOpen && !e.target.closest('#taskPop') && !e.target.closest('#taskBtn')) {
    state.taskPanelOpen = false;
    pop.classList.remove('open');
  }
  if (e.target === $('#libraryOverlay')) {
    closeLibraryModal();
    return;
  }
  if (e.target === $('#lightboxOverlay')) {
    closeLightbox();
    return;
  }

  const navBtn = e.target.closest('[data-nav]');
  if (navBtn) {
    setView(navBtn.dataset.nav);
    return;
  }

  const actionEl = e.target.closest('[data-action]');
  if (actionEl) {
    const a = actionEl.dataset.action;
    if (a === 'nav') { setView(actionEl.dataset.nav); return; }
    if (a === 'toggle-rail') { state.railCollapsed = !state.railCollapsed; syncLayoutClasses(); return; }
    if (a === 'toggle-theme') { toggleTheme(); return; }
    if (a === 'toggle-tasks') {
      state.taskPanelOpen = !state.taskPanelOpen;
      pop.classList.toggle('open', state.taskPanelOpen);
      return;
    }
    if (a === 'go-lookup') { setView('lookup'); return; }
    if (a === 'open-library') { openLibraryModal(); return; }
    if (a === 'close-library') { closeLibraryModal(); return; }
    if (a === 'open-lightbox') { e.stopPropagation(); openLightboxFromAction(actionEl); return; }
    if (a === 'close-lightbox') { closeLightbox(); return; }
    if (a === 'lightbox-open-page') {
      const bid = Number(actionEl.dataset.book);
      const pdfPage = Number(actionEl.dataset.page);
      closeLightbox();
      const detail = state.detailCache[state.selectedId];
      openBookPage(bid, pdfPage, {
        sourceQ: state.selectedId,
        boxes: boxesForPageFromDetail(detail, bid, pdfPage),
        aspectHits: flattenAspectHitsForDetail(detail),
      });
      return;
    }
    if (a === 'toggle-mobile-filters') {
      state.mobileFiltersOpen = !state.mobileFiltersOpen;
      const tb = $('.toolbar');
      if (tb) tb.classList.toggle('filters-open', state.mobileFiltersOpen);
      actionEl.classList.toggle('active', state.mobileFiltersOpen || activeBankFilterCount() > 0);
      actionEl.setAttribute('aria-expanded', String(state.mobileFiltersOpen));
      return;
    }
    if (a === 'mobile-back') { closeMobileDetail(); return; }
    if (a === 'mobile-step') { stepMobileQuestion(Number(actionEl.dataset.dir)); return; }
    if (a === 'lookup-tab') { state.lookup.tab = actionEl.dataset.tab; renderView(); return; }
    if (a === 'lookup-clear') {
      state.lookup = { ...state.lookup, text: '', ocrText: '', ocrName: '', result: null, saved: false };
      renderView();
      return;
    }
    if (a === 'lookup-find') { runTextLookup($('#lookupText') ? $('#lookupText').value : state.lookup.text); return; }
    if (a === 'pick-lookup') { const f = $('#lookupFile'); if (f) f.click(); return; }
    if (a === 'save-lookup') { saveLookupToBank(); return; }
    if (a === 'lookup-open-page') {
      openBookPage(Number(actionEl.dataset.book), Number(actionEl.dataset.page), {
        boxes: (state.lookup.result?.mappings?.[0]?.highlight_boxes) || [],
      });
      return;
    }

    if (a === 'load-more-qs') { appendMoreQitems(); return; }
    if (a === 'clear-filters') {
      state.bank = { search: '', paper: 'all', status: 'all', domain: 'all', repeated: false, sort: 'paper' };
      state.bankLimit = 80;
      state.mobileDetailOpen = false;
      renderView();
      return;
    }
    if (a === 'concept') {
      state.bank.search = actionEl.dataset.concept || '';
      state.mobileDetailOpen = false;
      renderView();
      return;
    }
    if (a === 'toggle-sources') {
      const qid = Number(actionEl.dataset.qid);
      state.sourcesExpanded[qid] = !state.sourcesExpanded[qid];
      const card = actionEl.closest('.sources-card');
      if (card) {
        card.classList.toggle('expanded', state.sourcesExpanded[qid]);
        actionEl.setAttribute('aria-expanded', String(Boolean(state.sourcesExpanded[qid])));
      }
      return;
    }
    if (a === 'open-source') {
      e.stopPropagation();
      openSource(Number(actionEl.dataset.qid), Number(actionEl.dataset.rank));
      return;
    }
    if (a === 'open-aspect') {
      openAspect(Number(actionEl.dataset.qid), Number(actionEl.dataset.subtaskIdx));
      return;
    }
    if (a === 'toggle-passage') {
      e.stopPropagation();
      const src = actionEl.closest('.source');
      if (src) src.classList.toggle('open');
      return;
    }
    if (a === 'generate-answer') {
      generateExamAnswer(Number(actionEl.dataset.qid), actionEl.dataset.refresh === '1');
      return;
    }
    if (a === 'edit-answer') {
      startEditAnswer(Number(actionEl.dataset.qid));
      return;
    }
    if (a === 'cancel-edit-answer') {
      cancelEditAnswer(Number(actionEl.dataset.qid));
      return;
    }
    if (a === 'save-edit-answer') {
      saveEditAnswer(Number(actionEl.dataset.qid));
      return;
    }
    if (a === 'add-edit-section') {
      addEditAnswerSection(Number(actionEl.dataset.qid));
      return;
    }
    if (a === 'remove-edit-section') {
      removeEditAnswerSection(Number(actionEl.dataset.qid), Number(actionEl.dataset.secIdx));
      return;
    }
    if (a === 'edit-source') {
      e.stopPropagation();
      startEditSource(Number(actionEl.dataset.qid), Number(actionEl.dataset.mid));
      return;
    }
    if (a === 'cancel-edit-source') {
      e.stopPropagation();
      cancelEditSource(Number(actionEl.dataset.qid), Number(actionEl.dataset.mid));
      return;
    }
    if (a === 'save-edit-source') {
      e.stopPropagation();
      saveEditSource(Number(actionEl.dataset.qid), Number(actionEl.dataset.mid));
      return;
    }
    if (a === 'cite') {
      const bid = Number(actionEl.dataset.book);
      const pdfPage = Number(actionEl.dataset.page);
      const detail = state.detailCache[state.selectedId];
      openBookPage(bid, pdfPage, {
        sourceQ: state.selectedId,
        boxes: boxesForPageFromDetail(detail, bid, pdfPage),
        aspectHits: flattenAspectHitsForDetail(detail),
      });
      return;
    }
    if (a === 'jump-repeat') {
      const targetId = Number(actionEl.dataset.qid);
      state.bank.search = '';
      state.bank.paper = 'all';
      state.bank.status = 'all';
      state.bank.domain = 'all';
      state.bank.repeated = false;
      state.selectedId = targetId;
      state.mobileDetailOpen = true;
      setView('bank');
      loadQuestionDetail(targetId);
      return;
    }
    if (a === 'verify') {
      verifyPrimaryMapping(Number(actionEl.dataset.qid), Number(actionEl.dataset.mid), actionEl.dataset.val);
      return;
    }
    if (a === 'trace' || a === 'retrace') {
      traceSingleQuestion(Number(actionEl.dataset.qid), false);
      return;
    }
    if (a === 'deepfind') {
      traceSingleQuestion(Number(actionEl.dataset.qid), true);
      return;
    }

    if (a === 'dock-close') { closeDock(); return; }
    if (a === 'dock-full') { state.dock.full = !state.dock.full; $('#dock').classList.toggle('full', state.dock.full); renderDock(); return; }
    if (a === 'page-prev' || a === 'page-next') {
      const dir = a === 'page-next' ? 1 : -1;
      const newP = state.dock.page + dir;
      const detail = !state.dock.isSsc && state.dock.sourceQ ? state.detailCache[state.dock.sourceQ] : null;
      openBookPage(state.dock.bookId, newP, {
        sourceQ: state.dock.sourceQ,
        boxes: detail ? boxesForPageFromDetail(detail, state.dock.bookId, newP) : [],
        aspectHits: state.dock.aspectHits,
        isSsc: state.dock.isSsc,
      });
      return;
    }
    if (a === 'zoom-in' || a === 'zoom-out') {
      const delta = a === 'zoom-in' ? 0.15 : -0.15;
      state.dock.zoom = clamp(Number((state.dock.zoom + delta).toFixed(2)), 0.7, 1.7);
      renderDock();
      return;
    }
    if (a === 'toggle-highlights') {
      state.dock.highlights = !state.dock.highlights;
      renderDock();
      return;
    }
    if (a === 'dock-all-aspects') {
      state.dock.focusedAspect = null;
      state.dock.focusedBoxes = [];
      state.dock.shouldScrollHl = true;
      renderDock();
      return;
    }
    if (a === 'dock-aspect') {
      const hit = state.dock.aspectHits[Number(actionEl.dataset.aspectIdx)];
      if (!hit) return;
      const detail = state.dock.sourceQ ? state.detailCache[state.dock.sourceQ] : null;
      const pageBoxes = boxesForPageFromDetail(detail, hit.book_id, hit.pdf_page);
      openDock({
        bookId: hit.book_id,
        page: hit.pdf_page,
        boxes: pageBoxes.length ? pageBoxes : hit.boxes,
        sourceQ: state.dock.sourceQ,
        sourceRank: 0,
        focusedAspect: hit.label,
        focusedBoxes: hit.boxes,
        aspectHits: state.dock.aspectHits,
      });
      return;
    }
    if (a === 'page-pyq') {
      const qid = Number(actionEl.dataset.qid);
      state.selectedId = qid;
      state.mobileDetailOpen = true;
      setView('bank');
      loadQuestionDetail(qid);
      return;
    }

    if (a === 'book-tab') { state.selectedBookId = Number(actionEl.dataset.book); renderView(); ensureSelectedBookHeatmap(); return; }
    if (a === 'offset') {
      const bid = Number(actionEl.dataset.book);
      const b = bookById(bid);
      if (b) updateBookOffset(bid, Number(b.page_offset || 0) + Number(actionEl.dataset.dir));
      return;
    }
    if (a === 'chapter-sort') { state.bookSort = actionEl.dataset.sort; renderView(); return; }
    if (a === 'heat' || a === 'chapter') {
      openBookPage(Number(actionEl.dataset.book), Number(actionEl.dataset.page));
      return;
    }
    if (a === 'filter-domain') {
      state.bank.domain = actionEl.dataset.domain || 'all';
      setView('bank');
      return;
    }
    if (a === 'batch-upgrade') { triggerBatchUpgrade(); return; }
    if (a === 'sync-folders') { triggerSyncFolders(); return; }
    if (a === 'trace-untraced') { triggerTraceUntraced(); return; }
    if (a === 'pick-book') { const el = $('#bookFile'); if (el) el.click(); return; }
    if (a === 'pick-paper') { const el = $('#paperFile'); if (el) el.click(); return; }
    if (a === 'remove-book') { removeBook(Number(actionEl.dataset.book)); return; }
    if (a === 'remove-paper') { removePaper(Number(actionEl.dataset.paper)); return; }

    /* Local-only SSC CGL Study Studio Actions */
    if (a === 'ssc-pick-book') { const el = $('#sscBookFile'); if (el) el.click(); return; }
    if (a === 'ssc-offset') {
      const bid = Number(actionEl.dataset.book);
      const b = sscBookById(bid);
      if (b) adjustSscBookOffset(bid, Number(b.page_offset || 0) + Number(actionEl.dataset.dir));
      return;
    }
    if (a === 'ssc-delete-book') { deleteSelectedSscBook(Number(actionEl.dataset.book)); return; }
    if (a === 'ssc-page-mode') { state.ssc.gen.usePrinted = actionEl.dataset.printed === '1'; renderView(); return; }
    if (a === 'ssc-generate') { generateSscNotesNow(); return; }
    if (a === 'ssc-mastery-filter') { state.ssc.filters.mastery = actionEl.dataset.val || 'all'; renderView(); return; }
    if (a === 'ssc-select-note') {
      const nid = Number(actionEl.dataset.id);
      state.ssc.selectedNoteId = nid;
      state.ssc.editing = null;
      state.ssc.cardIdx = 0;
      state.ssc.cardFlipped = false;
      state.ssc.cardHint = false;
      loadSscNoteDetail(nid);
      return;
    }
    if (a === 'ssc-subtab') { state.ssc.subtab = actionEl.dataset.tab || 'notes'; renderView(); return; }
    if (a === 'ssc-view-page') {
      openBookPage(Number(actionEl.dataset.book), Number(actionEl.dataset.page), { isSsc: true });
      return;
    }
    if (a === 'ssc-toggle-pin') {
      const nid = Number(actionEl.dataset.id);
      const n = state.ssc.detailCache[nid];
      if (n) patchSscNoteField(nid, { pinned: !n.pinned }, true);
      return;
    }
    if (a === 'ssc-set-mastery') {
      patchSscNoteField(Number(actionEl.dataset.id), { mastery: actionEl.dataset.val });
      return;
    }
    if (a === 'ssc-edit-note') {
      const n = state.ssc.detailCache[Number(actionEl.dataset.id)];
      if (n) startEditSscNote(n);
      return;
    }
    if (a === 'ssc-cancel-edit') { state.ssc.editing = null; renderView(); return; }
    if (a === 'ssc-save-edit') { saveSscNoteEdits(); return; }
    if (a === 'ssc-delete-note') { deleteCurrentSscNote(Number(actionEl.dataset.id)); return; }
    if (a === 'ssc-print') { window.print(); return; }
    if (a === 'ssc-save-custom') {
      const nid = Number(actionEl.dataset.id);
      const box = $('#sscCustomNoteBox');
      if (box) {
        state.ssc.customSaving = true;
        renderView();
        patchSscNoteField(nid, { custom_notes: box.value })
          .catch((err) => toast(esc(err.message), { kind: 'bad', icon: 'alert' }))
          .finally(() => { state.ssc.customSaving = false; renderView(); });
      }
      return;
    }
    if (a === 'ssc-mcq-pick') {
      const nid = Number(actionEl.dataset.id);
      const qi = Number(actionEl.dataset.qidx);
      const oi = Number(actionEl.dataset.opt);
      if (!state.ssc.mcqAnswers[nid]) state.ssc.mcqAnswers[nid] = {};
      state.ssc.mcqAnswers[nid][qi] = oi;
      renderView();
      return;
    }
    if (a === 'ssc-mcq-reset') { delete state.ssc.mcqAnswers[Number(actionEl.dataset.id)]; renderView(); return; }
    if (a === 'ssc-card-flip') { state.ssc.cardFlipped = !state.ssc.cardFlipped; renderView(); return; }
    if (a === 'ssc-card-hint') { state.ssc.cardHint = true; renderView(); return; }
    if (a === 'ssc-card-nav') {
      const note = state.ssc.detailCache[state.ssc.selectedNoteId];
      const len = (note && note.flashcards && note.flashcards.length) || 0;
      if (len > 1) {
        state.ssc.cardIdx = (state.ssc.cardIdx + Number(actionEl.dataset.dir) + len) % len;
        state.ssc.cardFlipped = false;
        state.ssc.cardHint = false;
        renderView();
      }
      return;
    }
    if (a === 'ssc-card-rate') {
      rateSscFlashcard(Number(actionEl.dataset.id), Number(actionEl.dataset.cid), actionEl.dataset.status);
      return;
    }
    if (a === 'ssc-card-add-toggle') { state.ssc.customCardOpen = !state.ssc.customCardOpen; renderView(); return; }
    if (a === 'ssc-card-add-save') { addCustomSscFlashcard(Number(actionEl.dataset.id)); return; }
  }

  const qItemEl = e.target.closest('.qitem');
  if (qItemEl) {
    selectQuestion(qItemEl.dataset.qid);
    return;
  }

  const srcCard = e.target.closest('.source');
  if (srcCard && !srcCard.classList.contains('editing') && !e.target.closest('button, input, textarea, select, label, details, summary, .src-vis-thumb, .vis-img-wrap')) {
    openSource(Number(srcCard.dataset.qid), Number(srcCard.dataset.sourceIdx));
  }
});

let _searchTimer = null;
document.addEventListener('input', (e) => {
  if (e.target.id === 'bankSearch') {
    state.bank.search = e.target.value;
    state.bankLimit = 80;
    clearTimeout(_searchTimer);
    _searchTimer = setTimeout(() => { refreshBankListOnly(); }, 120);
  }
  if (e.target.id === 'lookupText') {
    state.lookup.text = e.target.value;
  }
  const editQid = e.target.dataset && e.target.dataset.editQid;
  if (editQid && state.editingAnswer[editQid]) {
    const draft = state.editingAnswer[editQid];
    const fld = e.target.dataset.editField;
    if (fld === 'summary') draft.summary = e.target.value;
    else if (fld === 'pearls') draft.pearlsText = e.target.value;
    else if (fld === 'heading' || fld === 'bullets') {
      const si = Number(e.target.dataset.secIdx);
      if (draft.sections[si]) {
        if (fld === 'heading') draft.sections[si].heading = e.target.value;
        else draft.sections[si].bulletsText = e.target.value;
      }
    }
  }
  const srcMid = e.target.dataset && e.target.dataset.srcMid;
  if (srcMid && state.editingSource[srcMid]) {
    const sf = e.target.dataset.srcField;
    if (sf && sf !== 'book_id') state.editingSource[srcMid][sf] = e.target.value;
  }
  if (e.target.id === 'sscPageSpecInput') { state.ssc.gen.pageSpec = e.target.value; }
  if (e.target.id === 'sscExtraFocusInput') { state.ssc.gen.extraFocus = e.target.value; }
  if (e.target.id === 'sscSearchInput') { state.ssc.filters.search = e.target.value; refreshSscListOnly(); }
  if (e.target.id === 'sscNewCardFront') { state.ssc.newCard.front = e.target.value; }
  if (e.target.id === 'sscNewCardBack') { state.ssc.newCard.back = e.target.value; }
  if (e.target.id === 'sscNewCardHint') { state.ssc.newCard.hint = e.target.value; }
  const sscField = e.target.dataset && e.target.dataset.sscEdit;
  if (sscField && state.ssc.editing) {
    const ed = state.ssc.editing;
    if (sscField === 'title') ed.title = e.target.value;
    else if (sscField === 'subject') ed.subject = e.target.value;
    else if (sscField === 'summary') ed.summary = e.target.value;
    else if (sscField === 'tricks') ed.tricksText = e.target.value;
    else if (sscField === 'liners') ed.oneLinersText = e.target.value;
    else if (sscField === 'sec-head' || sscField === 'sec-pts') {
      const si = Number(e.target.dataset.secIdx);
      if (ed.sections[si]) {
        if (sscField === 'sec-head') ed.sections[si].heading = e.target.value;
        else ed.sections[si].pointsText = e.target.value;
      }
    }
  }
});

document.addEventListener('change', (e) => {
  if (e.target.id === 'paperFilter') { state.bank.paper = e.target.value; state.bankLimit = 80; state.mobileDetailOpen = false; renderView(); }
  if (e.target.id === 'statusFilter') { state.bank.status = e.target.value; state.bankLimit = 80; state.mobileDetailOpen = false; renderView(); }
  if (e.target.id === 'domainFilter') { state.bank.domain = e.target.value; state.bankLimit = 80; state.mobileDetailOpen = false; renderView(); }
  if (e.target.id === 'sortSelect') { state.bank.sort = e.target.value; state.bankLimit = 80; renderView(); }
  if (e.target.id === 'repeatedToggle') { state.bank.repeated = e.target.checked; state.bankLimit = 80; state.mobileDetailOpen = false; renderView(); }
  const srcMid = e.target.dataset && e.target.dataset.srcMid;
  if (srcMid && state.editingSource[srcMid] && e.target.dataset.srcField === 'book_id') {
    state.editingSource[srcMid].book_id = Number(e.target.value);
  }
  if (e.target.id === 'lookupBookSelect') { state.lookup.bookId = e.target.value; }
  if (e.target.classList.contains('offset-input-box')) {
    updateBookOffset(Number(e.target.dataset.book), parseInt(e.target.value, 10) || 0);
  }
  if (e.target.id === 'pageInput') {
    const newP = parseInt(e.target.value, 10) || 1;
    const detail = !state.dock.isSsc && state.dock.sourceQ ? state.detailCache[state.dock.sourceQ] : null;
    openBookPage(state.dock.bookId, newP, {
      sourceQ: state.dock.sourceQ,
      boxes: detail ? boxesForPageFromDetail(detail, state.dock.bookId, newP) : [],
      aspectHits: state.dock.aspectHits,
      isSsc: state.dock.isSsc,
    });
  }
  if (e.target.id === 'sscGenBookSelect') { state.ssc.gen.bookId = e.target.value; renderView(); }
  if (e.target.id === 'sscBookFile' && e.target.files[0]) {
    uploadSscBookFile(e.target.files[0]);
    e.target.value = '';
  }
  if (e.target.id === 'bookFile' && e.target.files[0]) {
    uploadPdfFile('book', e.target.files[0]);
    e.target.value = '';
  }
  if (e.target.id === 'paperFile' && e.target.files[0]) {
    uploadPdfFile('paper', e.target.files[0]);
    e.target.value = '';
  }
  if (e.target.id === 'lookupFile' && e.target.files[0]) {
    runImageLookup(e.target.files[0]);
    e.target.value = '';
  }
});

/* Drag & Drop */
['dragenter', 'dragover'].forEach((ev) =>
  document.addEventListener(ev, (e) => {
    const dz = e.target.closest('.dropzone');
    if (dz) {
      e.preventDefault();
      dz.classList.add('drag');
    }
  })
);
['dragleave', 'drop'].forEach((ev) =>
  document.addEventListener(ev, (e) => {
    const dz = e.target.closest('.dropzone');
    if (dz) {
      e.preventDefault();
      dz.classList.remove('drag');
      if (ev === 'drop' && e.dataTransfer && e.dataTransfer.files[0]) {
        const mode = dz.dataset.drop;
        if (mode === 'lookup') runImageLookup(e.dataTransfer.files[0]);
        else uploadPdfFile(mode, e.dataTransfer.files[0]);
      }
    }
  })
);

/* Heatmap Hover Tooltips */
document.addEventListener('mouseover', (e) => {
  const cell = e.target.closest('.heat-cell');
  const tip = $('#tooltip');
  if (!cell || !tip) return;
  tip.textContent = cell.dataset.tip || '';
  const r = cell.getBoundingClientRect();
  tip.style.left = `${Math.max(8, Math.min(window.innerWidth - 220, r.left - 20))}px`;
  tip.style.top = `${Math.max(8, r.top - 42)}px`;
  tip.classList.add('show');
});
document.addEventListener('mouseout', (e) => {
  if (e.target.closest('.heat-cell')) {
    const tip = $('#tooltip');
    if (tip) tip.classList.remove('show');
  }
});

/* Keyboard Shortcuts */
document.addEventListener('keydown', (e) => {
  const tag = (document.activeElement && document.activeElement.tagName) || '';
  const typing = ['INPUT', 'TEXTAREA', 'SELECT'].includes(tag);

  if (e.key === 'Escape') {
    if (state.lightbox) { closeLightbox(); return; }
    if (state.libraryOpen) { closeLibraryModal(); return; }
    if (state.taskPanelOpen) { state.taskPanelOpen = false; $('#taskPop').classList.remove('open'); return; }
    if (state.dock.open) { closeDock(); return; }
  }
  if (e.key === '/' && !typing && !state.libraryOpen && !state.lightbox) {
    e.preventDefault();
    setView('lookup');
    return;
  }
  if (!typing && state.view === 'bank' && !state.libraryOpen && !state.lightbox) {
    if (e.key === 'j' || e.key === 'ArrowDown' || e.key === 'k' || e.key === 'ArrowUp') {
      const list = getFilteredQuestions();
      if (!list.length) return;
      e.preventDefault();
      const idx = list.findIndex((q) => Number(q.id) === Number(state.selectedId));
      const nextIdx =
        e.key === 'j' || e.key === 'ArrowDown'
          ? clamp(idx + 1, 0, list.length - 1)
          : clamp(idx - 1, 0, list.length - 1);
      selectQuestion(list[nextIdx].id);
    }
  }
});

function renderAuthGate() {
  const ov = $('#authOverlay');
  const modal = $('#authModal');
  if (!ov || !modal) return;
  const locked = state.auth.required && !state.auth.unlocked;
  ov.classList.toggle('open', locked);
  if (!locked) return;
  modal.innerHTML = `
    <div class="auth-card">
      <div class="auth-badge">${icon('lock')}</div>
      <h2>PYQ Source Tracer</h2>
      <p>Enter the shared study passcode to browse textbooks, visual flowcharts, and curated exam notes.</p>
      <form id="authUnlockForm" class="auth-form">
        <input id="passcodeInput" class="edit-input" type="password" autocomplete="current-password" placeholder="Enter workspace passcode…" ${state.auth.busy ? 'disabled' : ''} required>
        ${state.auth.error ? `<div class="auth-error">${icon('alert')}<span>${esc(state.auth.error)}</span></div>` : ''}
        <button class="btn btn-primary" type="submit" ${state.auth.busy ? 'disabled' : ''}>${state.auth.busy ? 'Checking…' : 'Unlock Workspace'}</button>
      </form>
      <div class="auth-note">Editors can study, view textbook highlights, and curate AI answers &amp; sources permanently.</div>
    </div>
  `;
  setTimeout(() => {
    const inp = $('#passcodeInput');
    if (inp) inp.focus();
  }, 50);
}

async function submitUnlock(passcode) {
  if (state.auth.busy) return;
  state.auth.busy = true;
  state.auth.error = '';
  renderAuthGate();
  try {
    const res = await api('/api/auth/unlock', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ passcode }),
    });
    state.auth.unlocked = true;
    state.auth.role = res.role || 'editor';
    try {
      const st = await api('/api/auth/status');
      state.auth.sscEnabled = Boolean(st.ssc_studio_enabled);
    } catch (_) {}
    state.auth.busy = false;
    renderAuthGate();
    await bootstrapAuthorizedApp();
  } catch (err) {
    state.auth.busy = false;
    state.auth.error = err.message || 'Incorrect passcode';
    renderAuthGate();
  }
}

function stopRevisionPolling() {
  if (state.revTimer) {
    clearInterval(state.revTimer);
    state.revTimer = null;
  }
}

function startRevisionPolling() {
  stopRevisionPolling();
  state.revTimer = setInterval(async () => {
    if (document.visibilityState !== 'visible') return;
    if (state.auth.required && !state.auth.unlocked) return;
    try {
      const res = await api(`/api/events/revision?since=${state.lastRevision}`);
      if (typeof res.revision === 'number' && res.revision > state.lastRevision) {
        state.lastRevision = res.revision;
        const changed = res.changed_question_ids || [];
        let activeReloaded = false;
        for (const qid of changed) {
          delete state.detailCache[qid];
          if (Number(state.selectedId) === Number(qid)) {
            const isActivelyEditing =
              Boolean(state.editingAnswer[qid]) ||
              Object.keys(state.editingSource).length > 0;
            if (!isActivelyEditing) {
              activeReloaded = true;
              const fresh = await api(`/api/questions/${qid}`);
              state.detailCache[qid] = fresh;
              await refreshQuestionSummary(qid, fresh);
              renderBankDetailOnly(qid);
              refreshBankListOnly();
            }
          }
        }
        if (activeReloaded && Date.now() - state.lastWriteAt > 2500) {
          toast('Synced updated note from shared session.', { icon: 'refresh', duration: 2400 });
        }
      }
    } catch (_) {
      // Transient network hiccup — next visible tick recovers silently
    }
  }, 4000);
}

async function bootstrapAuthorizedApp() {
  state.booting = true;
  renderView();
  try {
    await reloadLibraryData();
    startRevisionPolling();
  } catch (err) {
    toast(`Could not load library: ${esc(err.message)}`, { kind: 'bad', icon: 'alert', duration: 6000 });
  } finally {
    state.booting = false;
    renderView();
    if (state.view === 'bank' && state.selectedId) {
      loadQuestionDetail(state.selectedId);
    }
  }
}

/* ------------------------------------------------------------------
   Boot
   ------------------------------------------------------------------ */
document.addEventListener('submit', (e) => {
  if (e.target.id === 'authUnlockForm') {
    e.preventDefault();
    const val = $('#passcodeInput') ? $('#passcodeInput').value : '';
    submitUnlock(val);
  }
});

async function initApp() {
  renderTheme();
  renderView();
  try {
    const auth = await api('/api/auth/status');
    state.auth = {
      ...state.auth,
      checked: true,
      required: Boolean(auth.auth_required),
      unlocked: Boolean(auth.unlocked),
      role: auth.role || 'admin',
      has_admin_login: Boolean(auth.has_admin_login),
      sscEnabled: Boolean(auth.ssc_studio_enabled),
      error: '',
    };
  } catch (_) {
    state.auth.checked = true;
  }
  renderAuthGate();
  if (state.auth.required && !state.auth.unlocked) {
    state.booting = false;
    renderView();
    return;
  }
  await bootstrapAuthorizedApp();
}

window.addEventListener('popstate', () => {
  if (state.lightbox) { closeLightbox(); return; }
  if (state.dock.open) { closeDock(); return; }
  if (window.innerWidth <= 860 && state.mobileDetailOpen) {
    closeMobileDetail(true);
  }
});

let _resizeTimer = null;
window.addEventListener('resize', () => {
  if (!state.dock.open) return;
  clearTimeout(_resizeTimer);
  _resizeTimer = setTimeout(() => { renderDock(); }, 140);
});

document.addEventListener('DOMContentLoaded', initApp);
