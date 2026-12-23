'use strict';

/* ==================================================================
   Golden Hour — Frontend Application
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
  home: '<path d="M4 11 12 4l8 7"/><path d="M6 9.5V20h12V9.5"/><path d="M10 20v-5h4v5"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M16.6 16.6 21 21"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon: '<path d="M20.5 13.2A8.5 8.5 0 1 1 10.8 3.5a6.8 6.8 0 0 0 9.7 9.7z"/>',
  book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
  chart: '<path d="M3 3v18h18"/><path d="M7 16v-5M12 16V7M17 16v-8"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  grid: '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="3.5" cy="6" r="1"/><circle cx="3.5" cy="12" r="1"/><circle cx="3.5" cy="18" r="1"/>',
  chat: '<path d="M21 12a8 8 0 0 1-8 8H4l2-3.200A8 8 0 1 1 21 12z"/><path d="M9.500 10h7M9.500 14h4"/>',
  send: '<path d="M12 19V5M6 11l6-6 6 6"/>',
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
  flame: '<path d="M12 22c4 0 7-3 7-7 0-3.2-2-5.4-3.3-7.2-.6-.8-1.4-2-1.7-3.3-.2-.8-1.2-1-1.7-.4-1.2 1.4-2.1 2.9-2.3 4.4-.5-.5-.9-1.1-1.1-1.7-.2-.7-1.1-.9-1.5-.3C6.1 8.5 5 11.4 5 15c0 4 3 7 7 7z"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5 9-5z"/><path d="m3 12 9 5 9-5"/><path d="m3 16 9 5 9-5"/>',
  heart: '<path d="M19.5 12.6 12 20l-7.5-7.4A5 5 0 0 1 12 5.9a5 5 0 0 1 7.5 6.7z"/>',
  activity: '<path d="M3 12h4l2.5-6 4 12 2.5-6H21"/>',
  shield: '<path d="M12 3 5 6v6c0 4.5 3 8 7 9 4-1 7-4.5 7-9V6l-7-3z"/><path d="M12 8.5v7M8.5 12h7"/>',
  bone: '<path d="M17 10c.7-.7 1.690 0 2.500 0a2.500 2.500 0 1 0 0-5 .5.5 0 0 1-.5-.5 2.500 2.500 0 1 0-5 0c0 .81.7 1.800 0 2.500l-7 7c-.7.7-1.690 0-2.500 0a2.500 2.500 0 0 0 0 5c.28 0 .5.22.5.5a2.500 2.500 0 1 0 5 0c0-.81-.7-1.800 0-2.500z"/>',
  brain: '<path d="M9.5 4a3 3 0 0 0-3 3v.2A3 3 0 0 0 5 12.5 3 3 0 0 0 6.5 18a3 3 0 0 0 5.5 1.5V4.5A2.5 2.5 0 0 0 9.5 4z"/><path d="M14.5 4a3 3 0 0 1 3 3v.2a3 3 0 0 1 1.5 5.3 3 3 0 0 1-1.5 5.5 3 3 0 0 1-5.5 1.5V4.5A2.5 2.5 0 0 1 14.5 4z"/>',
  wind: '<path d="M9.6 4.6A2 2 0 1 1 11 8H2M12.6 19.4A2 2 0 1 0 14 16H2M17.7 7.7a2.5 2.5 0 1 1 1.8 4.3H2"/>',
  droplet: '<path d="M12 3s6 6.7 6 11a6 6 0 0 1-12 0c0-4.3 6-11 6-11z"/>',
  eye: '<path d="M2 12s3.8-7 10-7 10 7 10 7-3.8 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
  bug: '<rect x="8" y="7" width="8" height="12" rx="4"/><path d="m19 7-3 2M5 7l3 2M19 19l-3-2M5 19l3-2M20 13h-4M4 13h4M10 4l1 2M14 4l-1 2"/>',
  compass: '<circle cx="12" cy="12" r="9"/><polygon points="16.2 7.8 14.1 14.1 7.8 16.2 9.9 9.9 16.2 7.8"/>',
  stethoscope: '<path d="M6 3v6a4 4 0 0 0 8 0V3M6 3H4M14 3h-2M10 13v2a5 5 0 0 0 10 0v-2"/><circle cx="20" cy="11" r="2"/>',
  baby: '<circle cx="12" cy="12" r="9"/><path d="M9 10h.01M15 10h.01M9.5 15a3.5 3.5 0 0 0 5 0M12 3a2.5 2.5 0 0 0 0 4"/>',
  lungs: '<path d="M12 3v7.5M10 12l2-1.500 2 1.500"/><path d="M9.300 8.300c-.1-1.200-1.500-1.500-2.300-.4C4.900 10.700 3 14.700 3 18c0 1.900 1.300 2.800 3 2.400l2.300-.6c1-.3 1.700-1 1.700-2.100V12"/><path d="M14.700 8.300c.1-1.200 1.500-1.500 2.300-.4 2.100 2.800 4 6.800 4 10.100 0 1.900-1.300 2.800-3 2.400l-2.300-.6c-1-.3-1.700-1-1.700-2.100V12"/>',
  kidney: '<path d="M14.800 4.200C10.500 2.700 6 6.300 6 12s4.500 9.300 8.800 7.800c2.900-1 3.200-3.900 1.900-5.300-.8-.8-1.200-1.600-1.200-2.500s.4-1.700 1.200-2.500c1.300-1.400 1-4.300-1.900-5.300z"/><path d="M15.500 12H20v7"/>',
  stomach: '<path d="M9 3v4.500C9 10 4 11 4 15.500 4 18.800 6.700 21 10 21c5.500 0 10-4.300 10-9.700C20 8 18.300 6 16 6c-1.600 0-3 1-3 2.700V3"/><path d="M4.500 13.500C7.500 16 11 16.500 14 14"/>',
  flask: '<path d="M10 3v6.200L4.800 19a1.400 1.400 0 0 0 1.200 2h12a1.400 1.400 0 0 0 1.200-2L14 9.200V3M8.500 3h7M7.200 15.500h9.600"/>',
  ear: '<path d="M6 8.500a6.500 6.500 0 1 1 13 0c0 6-6 6-6 10a3.500 3.500 0 0 1-7 0"/><path d="M15 8.500a2.500 2.500 0 0 0-5 0v1a2 2 0 1 1 0 4"/>',
  hand: '<path d="M18 11V6a2 2 0 0 0-4 0M14 10V4a2 2 0 0 0-4 0v2M10 10.500V6a2 2 0 0 0-4 0v8"/><path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.800 0-4.500-.9-6-2.300l-3.600-3.600a2 2 0 0 1 2.800-2.800L7 15"/>',
  thermometer: '<path d="M14 14.500V5a2 2 0 0 0-4 0v9.500a4 4 0 1 0 4 0z"/><path d="M12 9v8.500"/>',
  ambulance: '<path d="M14 18V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v10a1 1 0 0 0 1 1h2M9 18h6M19 18h2a1 1 0 0 0 1-1v-3.500l-3.500-1.500L17 8.500h-3M8 8.500v5M5.500 11h5"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
  pill: '<path d="M10.500 20.500l10-10a4.950 4.950 0 1 0-7-7l-10 10a4.950 4.950 0 1 0 7 7z"/><path d="M8.500 8.500l7 7"/>',
  venus: '<circle cx="12" cy="9" r="6"/><path d="M12 15v7M9 19h6"/>',
  blood: '<path d="M12 3s6 6.700 6 11a6 6 0 0 1-12 0c0-4.300 6-11 6-11z"/><path d="M12 11.500v5M9.500 14h5"/>',
};
function icon(name, cls = '') {
  const p = ICONS[name] || ICONS.info;
  return `<svg class="ic ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
}

const state = {
  view: 'home',
  theme: localStorage.getItem('pyq-theme') || 'day',
  booting: true,
  railCollapsed: false,
  lightbox: null,
  quizModal: {
    open: false,
    qid: null,
    phase: 'setup', // 'setup' | 'loading' | 'playing' | 'results'
    count: 5,
    difficulty: 'mixed',
    quiz: null,
    activeQuestions: [],
    idx: 0,
    answers: {},
    isRetryMissed: false,
    error: '',
    reviewOpen: false,
  },
  mobileDetailOpen: false,
  bankMode: 'chapters', // 'chapters' | 'list'
  selectedChapterKey: null,
  selectedSubtopic: 'all',
  chapterSearch: '',
  chapterSort: 'yield', // 'yield' | 'repeated' | 'alpha'
  bank: { search: '', paper: 'all', status: 'all', domain: 'all', repeated: false, sort: 'paper', study: 'all' },
  bankLimit: 80,
  qVersion: 0,
  _filteredCache: { key: '', items: [] },
  _chaptersCache: { key: '', chapters: [] },
  selectedId: null,
  detailReqSeq: 0,
  detailLoading: false,
  detailCache: {},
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
  filterPopOpen: false,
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
  learn: { units: null, loading: false, error: '', unit: '', key: '', topic: null, search: '', showAllQs: false },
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
  const cleaned = String(title)
    .split(':')[0]
    .split('(')[0]
    .replace(/\bConcepts\s+and\s+Clinical\s+Practice\b.*/i, '')
    .replace(/\bWith\s+Bookmarks\b.*/i, '')
    .replace(/,\s*\d+(?:st|nd|rd|th)\s+edition\b.*/i, '')
    .replace(/\s+/g, ' ')
    .trim();
  if (cleaned.length <= 30) return cleaned || 'Textbook';
  const cut = cleaned.slice(0, 30);
  const lastSpace = cut.lastIndexOf(' ');
  return (lastSpace > 10 ? cut.slice(0, lastSpace) : cut).trim() + '…';
}
function bookPillTitle(title) {
  const s = bookShortTitle(title);
  if (s.length <= 18) return s;
  const firstWord = s.split(' ')[0];
  if (firstWord && firstWord.length >= 4 && firstWord.includes("'")) {
    return firstWord;
  }
  return s;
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
function certaintyPct(q) {
  if (!q.top_match_type || q.top_match_type === 'not_found') return 0;
  return Math.round((Number(q.top_confidence) || 0) * 100);
}
function qPaperKey(q) {
  if (!q.paper_id) return 'saved';
  return String(q.paper_id);
}
function qPaperLabel(q) {
  if (!q.paper_id) return 'Saved lookup';
  // "DNB Jun 2025 P-IV" style ids are readable labels; the official papers only have serial numbers.
  if (/[a-z]{3}.*\d{4}/i.test(q.external_id || '')) return String(q.external_id);
  const label = [q.exam_name, q.year, q.paper_name].filter(Boolean).join(' ');
  return `${label || q.paper_filename || `Paper ${q.paper_id}`}${q.question_num ? ` · Q${q.question_num}` : ''}`;
}
function paperTitle(q) {
  if (!q.paper_id) return 'Saved lookups';
  return prettyPaperName([q.paper_name, q.year].filter(Boolean).join(' · '), q.paper_name) || q.paper_filename || `Paper ${q.paper_id}`;
}
function prettyPaperName(label, name) {
  // Imported question banks carry a raw file name and span many years.
  return /^\S+-\S+-\S+/.test(name || '') ? String(name).replace(/-/g, ' ') : label;
}
function qMarksNum(q) {
  if (q.marks !== null && q.marks !== undefined && !Number.isNaN(Number(q.marks))) return Number(q.marks);
  const m = String(q.marks_label || '').match(/\d+(?:\.\d+)?/);
  return m ? Number(m[0]) : 0;
}
function qMarksDisplay(q) {
  if (q.marks_label) return `${q.marks_label} mark${String(q.marks_label) === '1' ? '' : 's'}`;
  if (q.marks) return `${q.marks} marks`;
  return q.question_type === 'mcq' ? 'MCQ' : 'Subjective';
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
  { id: 'home', label: 'Home', icon: 'home', href: '#/', title: 'Home' },
  { id: 'learn', label: 'Learn', icon: 'bookOpen', href: '#/learn', title: 'Learn' },
  { id: 'bank', label: 'Questions', icon: 'grid', href: '#/questions', title: 'Questions' },
  { id: 'lookup', label: 'Find', wide: ' source', icon: 'scan', href: '#/find', title: 'Find source' },
];

function activeNavItems() {
  return NAV;
}

function renderNav() {
  $('#mainNav').innerHTML = activeNavItems().map(
    (n) => `
    <a class="nav-item ${state.view === n.id ? 'active' : ''}" href="${n.href}" title="${n.title}" ${state.view === n.id ? 'aria-current="page"' : ''}>
      ${icon(n.icon)}<span class="nav-label-text">${n.label}${n.wide ? `<span class="nav-wide">${n.wide}</span>` : ''}</span>
    </a>`
  ).join('');
}

function bankTopbarCopy() {
  if (state.booting || !state.questions.length) {
    return { title: 'Questions', sub: '' };
  }
  if (state.bankMode === 'chapters' && state.selectedChapterKey) {
    const ch = buildChapterGroups().find((g) => g.key === state.selectedChapterKey);
    if (ch) {
      const parts = [`${ch.total} question${ch.total === 1 ? '' : 's'}`];
      if (ch.repeatQuestions) parts.push(`${ch.repeatQuestions} repeated`);
      if (ch.subtopicCount) parts.push(`${ch.subtopicCount} topics`);
      return { title: ch.chapterName, sub: parts.join(' · ') };
    }
  }
  if (state.bankMode === 'list') {
    const filtered = getFilteredQuestions();
    const repCnt = filtered.filter((q) => Number(q.repeat_count || 1) >= 2).length;
    return {
      title: 'All Questions',
      sub: `${filtered.length} question${filtered.length === 1 ? '' : 's'}${repCnt ? ` · ${repCnt} repeated` : ''}`,
    };
  }
  const chapters = getFilteredChapters();
  const totalQs = chapters.reduce((acc, g) => acc + g.total, 0);
  const totalRep = chapters.reduce((acc, g) => acc + g.repeatQuestions, 0);
  const unitCnt = chapters.filter((g) => !g.isUnmapped).length;
  return {
    title: 'Questions',
    sub: `${unitCnt} subject${unitCnt === 1 ? '' : 's'} · ${totalQs} question${totalQs === 1 ? '' : 's'}${totalRep ? ` · ${totalRep} repeated` : ''}`,
  };
}

function currentFilterCount() {
  if (state.view !== 'bank') return 0;
  if (state.bankMode === 'chapters' && !state.selectedChapterKey) {
    return activeChapterFilterCount();
  }
  let c = activeBankFilterCount();
  if (state.bank.sort !== 'paper') c += 1;
  return c;
}

function renderFilterPopover() {
  const pop = $('#filterPop');
  const bd = $('#filterBackdrop');
  const body = $('#filterPopBody');
  const titleEl = $('#filterPopTitle');
  const btn = $('#navFilterBtn');
  if (!pop || !body) return;

  const isBank = state.view === 'bank';
  const show = Boolean(isBank && state.filterPopOpen);
  pop.classList.toggle('open', show);
  if (bd) bd.classList.toggle('open', show);
  if (btn) {
    btn.setAttribute('aria-expanded', String(show));
    btn.classList.toggle('active', show || (isBank && currentFilterCount() > 0));
  }
  if (!show) return;

  const isChaptersHub = state.bankMode === 'chapters' && !state.selectedChapterKey;
  const activeChapter = state.bankMode === 'chapters' && state.selectedChapterKey;

  if (isChaptersHub) {
    if (titleEl) titleEl.textContent = 'Sort subjects';
    const cnt = activeChapterFilterCount();
    body.innerHTML = `
      <div class="fp-group">
        <label class="fp-label" for="chapterSortSelect">Sort by</label>
        <div class="field fp-field"><select id="chapterSortSelect" aria-label="Sort subjects">
          <option value="yield" ${state.chapterSort === 'yield' ? 'selected' : ''}>Most questions</option>
          <option value="repeated" ${state.chapterSort === 'repeated' ? 'selected' : ''}>Most repeated</option>
          <option value="alpha" ${state.chapterSort === 'alpha' ? 'selected' : ''}>A – Z</option>
        </select><span class="chev">${icon('chevron')}</span></div>
      </div>
      <div class="fp-foot">
        <button class="btn btn-sm btn-ghost" data-action="clear-chapter-filters" ${cnt === 0 ? 'disabled' : ''}>Reset</button>
        <button class="btn btn-sm btn-primary" data-action="close-nav-filters">Done</button>
      </div>`;
    return;
  }

  if (titleEl) titleEl.textContent = activeChapter ? 'Filter Chapter Questions' : 'Filter & Sort Questions';
  const cnt = activeBankFilterCount() + (state.bank.sort !== 'paper' ? 1 : 0);
  body.innerHTML = `
    <div class="fp-group">
      <label class="fp-label" for="paperFilter">Exam paper</label>
      <div class="field fp-field"><select id="paperFilter" aria-label="Filter by paper"><option value="all">All papers</option>${paperFilterOptions()}</select><span class="chev">${icon('chevron')}</span></div>
    </div>
    <div class="fp-grid-2">
      <div class="fp-group">
        <label class="fp-label" for="statusFilter">Match status</label>
        <div class="field fp-field"><select id="statusFilter" aria-label="Filter by status">
          <option value="all" ${state.bank.status === 'all' ? 'selected' : ''}>All statuses</option>
          <option value="matched" ${state.bank.status === 'matched' ? 'selected' : ''}>Matched</option>
          <option value="uncertain" ${state.bank.status === 'uncertain' ? 'selected' : ''}>Uncertain</option>
          <option value="notinbooks" ${state.bank.status === 'notinbooks' ? 'selected' : ''}>Not in Books</option>
          <option value="untraced" ${state.bank.status === 'untraced' ? 'selected' : ''}>Untraced</option>
        </select><span class="chev">${icon('chevron')}</span></div>
      </div>
      <div class="fp-group">
        <label class="fp-label" for="sortSelect">Sort by</label>
        <div class="field fp-field"><select id="sortSelect" aria-label="Sort questions">
          <option value="paper" ${state.bank.sort === 'paper' ? 'selected' : ''}>Paper order</option>
          <option value="repeated" ${state.bank.sort === 'repeated' ? 'selected' : ''}>Most repeated</option>
          <option value="marks" ${state.bank.sort === 'marks' ? 'selected' : ''}>Highest marks</option>
          <option value="certainty" ${state.bank.sort === 'certainty' ? 'selected' : ''}>Certainty</option>
        </select><span class="chev">${icon('chevron')}</span></div>
      </div>
    </div>
    ${!activeChapter ? `
    <div class="fp-group">
      <label class="fp-label" for="domainFilter">Clinical domain</label>
      <div class="field fp-field"><select id="domainFilter" aria-label="Filter by clinical domain"><option value="all">All domains</option>${domainOptions()}</select><span class="chev">${icon('chevron')}</span></div>
    </div>` : ''}
    <div class="fp-foot">
      <button class="btn btn-sm btn-ghost" data-action="clear-filters" ${cnt === 0 ? 'disabled' : ''}>Reset</button>
      <button class="btn btn-sm btn-primary" data-action="close-nav-filters">Done</button>
    </div>`;
}

function closeFilterPopover() {
  state.filterPopOpen = false;
  renderFilterPopover();
}

function renderTopbar() {
  const items = activeNavItems();
  const n = items.find((x) => x.id === state.view) || items[0];
  if (state.view === 'bank') {
    const copy = bankTopbarCopy();
    $('#topTitle').textContent = copy.title;
    $('#topSub').textContent = copy.sub;
  } else {
    // Phones have no sidebar, so Home carries the app name there.
    const learn = state.view === 'learn' ? learnTopbarCopy() : null;
    $('#topTitle').textContent = learn ? learn.title
      : state.view === 'health' ? 'Library health'
      : n.id === 'home' && window.innerWidth <= 860 ? 'Golden Hour' : n.title;
    $('#topSub').textContent = learn ? learn.sub : '';
  }
  const fBtn = $('#navFilterBtn');
  const fBadge = $('#navFilterBadge');
  const isBank = state.view === 'bank';
  if (fBtn) {
    const cnt = currentFilterCount();
    fBtn.style.display = isBank ? '' : 'none';
    fBtn.classList.toggle('active', isBank && (cnt > 0 || state.filterPopOpen));
    if (fBadge) {
      fBadge.style.display = cnt > 0 ? '' : 'none';
      fBadge.textContent = String(cnt);
    }
  }
  if (!isBank && state.filterPopOpen) {
    state.filterPopOpen = false;
  }
  renderFilterPopover();
  const admin = isAdmin();
  const tBtn = $('#taskBtn');
  if (tBtn) tBtn.style.display = admin ? '' : 'none';
}

function renderRail() {
  const p = progressOf(state.questions);
  const card = $('#railCard');
  if (card) card.style.visibility = p.total ? '' : 'hidden';
  $('#railCov').textContent = `${p.pct}%`;
  $('#railCovBar').style.width = `${p.pct}%`;
  const streak = studyStreak();
  $('#railCovSub').textContent = `${p.done} of ${p.total} done${streak ? ` · ${streak} day streak` : ''}`;

  const foot = $('#manageFoot');
  const ai = state.aiStatus;
  if (foot) foot.textContent = ai && ai.enabled ? `AI answers on · ${ai.primary_model || ai.primary_provider}` : 'AI answers off: no API key set';
}

function renderJobUI() {
  const j = state.job || {};
  const running = Boolean(j.running);
  const dot = $('#taskDot');
  if (dot) dot.style.display = running ? '' : 'none';
  const live = $('#taskPopLive');
  if (live) live.className = running ? 'live' : 'live idle';

  const pct = j.total > 0 ? Math.min(100, Math.round((j.progress / j.total) * 100)) : running ? 35 : 100;
  const rowHtml = running || j.last_error || (j.message && j.message !== 'Ready')
    ? `<div class="task-row">
        <div class="task-top">
          <span class="task-name">${esc(j.phase && j.phase !== 'idle' ? j.phase.toUpperCase() : 'Background job')}</span>
          <span class="task-state ${running ? 'running' : 'done'}">${running ? 'Running' : j.last_error ? 'Error' : 'Done'}</span>
        </div>
        <div class="task-step">${esc(j.last_error || j.message || 'Ready')}</div>
        ${running ? `<div class="task-bar"><i style="width:${pct}%"></i></div>` : ''}
      </div>`
    : '';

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
      ? `Sync folders (${untraced} new)`
      : 'Sync folders';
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
  if (!NAV.some((n) => n.id === v) && !(v === 'health' && isAdmin())) v = 'home';
  state.view = v;
  renderView();
  $('#viewRoot').scrollTop = 0;
  afterViewChange();
}

function renderView() {
  renderNav();
  renderTopbar();
  renderRail();
  renderJobUI();
  commitRoute();
  syncLayoutClasses();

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
  else if (state.view === 'learn') root.innerHTML = learnView();
  else if (state.view === 'lookup') root.innerHTML = quickLookupView();
  else if (state.view === 'health' && isAdmin()) root.innerHTML = healthView();
  else root.innerHTML = homeView();
  updateReadBar(state.view === 'bank' ? $('#qdetail') || root : root);
  renderDoubt();
}

// `area` groups the subjects on the Learn page; `tone` is the colour of the subject's icon.
const CURRICULUM_UNITS = [
  { key: 'resuscitation', name: 'Resuscitation & Airway', icon: 'activity', area: 'core', tone: 'red', match: ['resuscitation', 'resuscitative procedures', 'analgesia, anesthesia'] },
  { key: 'presentations', name: 'Signs & Presentations', icon: 'stethoscope', area: 'core', tone: 'teal', match: ['signs, symptoms'] },
  { key: 'trauma', name: 'Trauma & Wound Care', icon: 'shield', area: 'core', tone: 'amber', match: ['wound management', 'general concepts and system injuries', 'soft tissue injuries', 'section 21 trauma'] },
  { key: 'toxicology', name: 'Toxicology', icon: 'flask', area: 'core', tone: 'violet', match: ['toxicology'] },
  { key: 'env', name: 'Environmental Injuries', icon: 'thermometer', area: 'core', tone: 'blue', match: ['environment', 'enviroment'] },
  { key: 'systems', name: 'EMS, Disaster & Systems', icon: 'ambulance', area: 'core', tone: 'teal', match: ['prehospital', 'disaster', 'e-chapters', 'e section'] },
  { key: 'cardio', name: 'Cardiovascular & Vascular', icon: 'heart', area: 'body', tone: 'red', match: ['cardiovascular', 'cardiac system', 'vascular system'] },
  { key: 'pulmonary', name: 'Pulmonary', icon: 'lungs', area: 'body', tone: 'blue', match: ['pulmonary'] },
  { key: 'neuro', name: 'Neurology', icon: 'brain', area: 'body', tone: 'violet', match: ['neurolog'] },
  { key: 'gi', name: 'Gastrointestinal', icon: 'stomach', area: 'body', tone: 'amber', match: ['gastrointestinal'] },
  { key: 'renal', name: 'Renal & Genitourinary', icon: 'kidney', area: 'body', tone: 'teal', match: ['renal and genitourinary', 'genitourinary and gynecologic'] },
  { key: 'endocrine', name: 'Endocrine & Metabolism', icon: 'zap', area: 'body', tone: 'amber', match: ['endocrine', 'metabolism and endocrinology'] },
  { key: 'infectious', name: 'Infectious Diseases', icon: 'bug', area: 'body', tone: 'teal', match: ['infectious disease'] },
  { key: 'heme', name: 'Haematology & Oncology', icon: 'blood', area: 'body', tone: 'red', match: ['hematolog', 'oncolog'] },
  { key: 'ortho', name: 'Orthopaedics & MSK', icon: 'bone', area: 'body', tone: 'blue', match: ['orthopedic', 'musculoskeletal'] },
  { key: 'eent', name: 'EENT & Head/Neck', icon: 'ear', area: 'body', tone: 'violet', match: ['eye, ear, nose', 'head and neck'] },
  { key: 'derm', name: 'Dermatology & Immunology', icon: 'hand', area: 'body', tone: 'amber', match: ['dermatology', 'immunologic and inflammatory'] },
  { key: 'pediatrics', name: 'Paediatrics', icon: 'baby', area: 'people', tone: 'blue', match: ['pediatric'] },
  { key: 'obgyn', name: 'Obstetrics & Gynaecology', icon: 'venus', area: 'people', tone: 'red', match: ['obstetrics', 'pregnant'] },
  { key: 'behavioral', name: 'Behavioural & Special Care', icon: 'users', area: 'people', tone: 'violet', match: ['psychosocial', 'abuse and assault', 'behavioral', 'geriatric', 'special clinical', 'special situations', 'underserved'] },
];

const _UNIT_BY_KEY = new Map(CURRICULUM_UNITS.map((u) => [u.key, u]));

function resolveUnitForQuestion(q) {
  const topic = topicOfQuestion(q);
  if (topic) return topic.unit;
  if (!q || q.top_match_type === 'not_found' || !q.section_title) return 'unmapped';
  const s = String(q.section_title).trim().toLowerCase();
  if (!s || s === 'preface' || s === 'cover' || s === 'contents' || s === 'copyright' || s === 'index') {
    return 'unmapped';
  }
  for (const u of CURRICULUM_UNITS) {
    if (u.match.some((k) => s.includes(k))) return u.key;
  }
  return 'unmapped';
}
function qSubtopicKey(q) {
  const topic = topicOfQuestion(q);
  return topic ? `s:${topic.key}` : 'other';
}
function buildChapterGroups() {
  const cacheKey = `${state.qVersion}|${state.bank.paper}|${state.bank.status}|${state.bank.domain}`;
  if (state._chaptersCache && state._chaptersCache.key === cacheKey) {
    return state._chaptersCache.chapters;
  }
  const b = state.bank;
  const map = new Map();
  state.questions.forEach((q) => {
    if (b.paper !== 'all' && qPaperKey(q) !== b.paper) return;
    if (b.status !== 'all' && statusOf(q) !== b.status) return;
    if (b.domain !== 'all' && !(q.domains || []).includes(b.domain)) return;
    const key = resolveUnitForQuestion(q);
    let grp = map.get(key);
    if (!grp) {
      const isUnmapped = key === 'unmapped';
      const meta = _UNIT_BY_KEY.get(key);
      grp = {
        key,
        isUnmapped,
        chapterName: isUnmapped ? 'Unmapped / Other' : meta.name,
        icon: isUnmapped ? 'file' : meta.icon,
        tone: isUnmapped ? 'none' : meta.tone,
        questions: [],
        subtopics: new Map(),
        repeatQuestions: 0,
        maxRepeat: 1,
        matchedCount: 0,
        _hay: '',
      };
      map.set(key, grp);
    }
    grp.questions.push(q);
    const rc = Number(q.repeat_count || 1);
    if (rc >= 2) grp.repeatQuestions += 1;
    if (rc > grp.maxRepeat) grp.maxRepeat = rc;
    if (q.top_match_type && q.top_match_type !== 'not_found') grp.matchedCount += 1;

    const skey = qSubtopicKey(q);
    if (!grp.subtopics.has(skey)) {
      const topic = topicOfQuestion(q);
      grp.subtopics.set(skey, { key: skey, name: topic ? topic.title : 'Other', count: 0 });
    }
    grp.subtopics.get(skey).count += 1;
  });

  const chapters = [...map.values()].map((g) => {
    g.total = g.questions.length;
    g.subtopicList = [...g.subtopics.values()].sort((a, z) => z.count - a.count || a.name.localeCompare(z.name));
    g.subtopicCount = g.isUnmapped ? 0 : g.subtopicList.filter((s) => s.key !== 'other').length;
    g._hay = [
      g.chapterName,
      ...g.subtopicList.map((s) => s.name),
      ...g.questions.map((q) => q.stem),
    ].join(' ').toLowerCase();
    return g;
  });
  state._chaptersCache = { key: cacheKey, chapters };
  return chapters;
}
function getFilteredChapters() {
  let list = buildChapterGroups().slice();
  if (state.chapterSearch.trim()) {
    const s = state.chapterSearch.trim().toLowerCase();
    list = list.filter((g) => g._hay.includes(s));
  }
  if (state.chapterSort === 'repeated') {
    list.sort((a, z) => (a.isUnmapped - z.isUnmapped) || z.repeatQuestions - a.repeatQuestions || z.total - a.total);
  } else if (state.chapterSort === 'alpha') {
    list.sort((a, z) => (a.isUnmapped - z.isUnmapped) || a.chapterName.localeCompare(z.chapterName));
  } else {
    list.sort((a, z) => (a.isUnmapped - z.isUnmapped) || z.total - a.total || z.repeatQuestions - a.repeatQuestions);
  }
  return list;
}
function askedBadgeHTML(repeatCount) {
  const rc = Math.max(1, Number(repeatCount || 1));
  if (rc >= 5) {
    return `<span class="asked-pill high" title="Asked ${rc} times across papers">${icon('flame')}Asked ${rc}×</span>`;
  }
  if (rc >= 2) {
    return `<span class="asked-pill mid" title="Asked ${rc} times across papers">${icon('repeat')}Asked ${rc}×</span>`;
  }
  return `<span class="asked-pill once" title="Asked once in current bank">Asked 1×</span>`;
}
function buildQuestionSearchHay(q) {
  return [
    q.stem,
    q.question_num,
    qPaperLabel(q),
    ...(q.domains || []),
    q.top_book_title || '',
    q.chapter_title || '',
    q.section_title || '',
    q.top_printed_page ? `p. ${q.top_printed_page} ${q.top_printed_page}` : '',
    q.top_pdf_page ? `pdf ${q.top_pdf_page}` : '',
  ].join(' ').toLowerCase();
}

/* ------------------------------------------------------------------
   Question Bank View
   ------------------------------------------------------------------ */
function getFilteredQuestions() {
  const b = state.bank;
  const chKey = state.bankMode === 'chapters' ? (state.selectedChapterKey || '') : '';
  const subKey = state.bankMode === 'chapters' && state.selectedChapterKey ? (state.selectedSubtopic || 'all') : 'all';
  const cacheKey = `${state.qVersion}|${state.bankMode}|${chKey}|${subKey}|${b.search}|${b.paper}|${b.status}|${b.domain}|${b.repeated}|${b.sort}|${b.study}`;
  if (state._filteredCache && state._filteredCache.key === cacheKey) {
    return state._filteredCache.items;
  }

  let list = state.questions.slice();
  if (state.bankMode === 'chapters' && state.selectedChapterKey) {
    list = list.filter((q) => resolveUnitForQuestion(q) === state.selectedChapterKey);
    if (subKey !== 'all') {
      list = list.filter((q) => qSubtopicKey(q) === subKey);
    }
  }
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
  if (b.study !== 'all') {
    list = list.filter((q) => (markOf(q.id) || 'todo') === b.study);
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
    if (!seen.has(k)) seen.set(k, paperTitle(q));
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
  const rc = Number(q.repeat_count || 1);
  const { text, ask } = splitStem(q.stem);

  return `<button class="qitem ${active}" data-qid="${q.id}" aria-pressed="${Boolean(active)}">
    <div class="qitem-top">
      <span class="qpaper">${esc(qPaperLabel(q))}</span>
      <span class="qmarks">${esc(qMarksDisplay(q))}</span>
    </div>
    <div class="qtitle-sm">${esc(ask)}</div>
    ${text ? `<div class="qcase-sm">${esc(text)}</div>` : ''}
    <div class="qitem-foot">
      ${rc >= 2 ? askedBadgeHTML(rc) : ''}
      ${q.has_answer ? `<span class="has-ans">${icon('check')}Answer</span>` : ''}
      <span class="mark-slot" data-mark-slot="${q.id}">${markDotHTML(q.id)}</span>
    </div>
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
      : `<div class="list-foot"><span><kbd>↑</kbd><kbd>↓</kbd> move</span><span><kbd>d</kbd> done</span><span><kbd>r</kbd> revise</span></div>`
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
      : `<div class="list-foot"><span><kbd>↑</kbd><kbd>↓</kbd> move</span><span><kbd>d</kbd> done</span><span><kbd>r</kbd> revise</span></div>`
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

function unitCardHTML(g) {
  const p = progressOf(g.questions);
  const metaParts = [`${g.total} question${g.total === 1 ? '' : 's'}`];
  if (g.repeatQuestions > 0) metaParts.push(`${g.repeatQuestions} repeated`);

  return `<button class="unit-card tone-${g.tone}${g.isUnmapped ? ' unmapped' : ''}" data-action="open-chapter" data-chkey="${esc(g.key)}">
    ${progressRingHTML(p.pct, 48, 3, `<span class="tone-ic">${icon(g.icon || 'layers')}</span>`)}
    <div class="unit-copy">
      <div class="unit-name">${esc(g.chapterName)}</div>
      <div class="unit-meta">${esc(metaParts.join(' · '))}</div>
    </div>
    ${p.done ? `<span class="unit-done">${p.done} done</span>` : ''}
    <span class="unit-chev" aria-hidden="true">${icon('right')}</span>
  </button>`;
}

function chaptersGridHTML(chapters) {
  if (!chapters.length) {
    return `<div class="empty-list chap-empty">${icon('search')}<div>No subject matches your search.</div><button class="btn btn-sm" data-action="clear-chapter-filters">Clear filters</button></div>`;
  }
  return `<div class="unit-grid">${chapters.map((g) => unitCardHTML(g)).join('')}</div>`;
}

function bankModeSwitchHTML(compact = false) {
  return `<div class="mode-seg${compact ? ' compact' : ''}" role="tablist" aria-label="Question bank view mode">
    <button class="mode-seg-btn${state.bankMode === 'chapters' ? ' on' : ''}" data-action="bank-mode" data-mode="chapters" role="tab" aria-selected="${state.bankMode === 'chapters'}">${icon('layers')}<span>Subjects</span></button>
    <button class="mode-seg-btn${state.bankMode === 'list' ? ' on' : ''}" data-action="bank-mode" data-mode="list" role="tab" aria-selected="${state.bankMode === 'list'}">${icon('grid')}<span class="lbl-full">All Questions</span><span class="lbl-short">All</span></button>
  </div>`;
}

function activeChapterFilterCount() {
  let c = 0;
  if (state.chapterSort !== 'yield') c += 1;
  return c;
}

function activeFilterChipsHTML(mode) {
  const chips = [];
  if (mode === 'chapters') {
    if (state.chapterSort === 'repeated') chips.push({ key: 'ch-sort', label: 'Most repeated' });
    else if (state.chapterSort === 'alpha') chips.push({ key: 'ch-sort', label: 'A – Z' });
  } else {
    if (state.bank.paper !== 'all') {
      const sample = state.questions.find((q) => qPaperKey(q) === state.bank.paper);
      chips.push({ key: 'paper', label: sample ? paperTitle(sample) : 'Paper' });
    }
    if (state.bank.status !== 'all') {
      const names = { matched: 'Matched', uncertain: 'Uncertain', notinbooks: 'Not in Books', untraced: 'Untraced' };
      chips.push({ key: 'status', label: names[state.bank.status] || state.bank.status });
    }
    if (state.bank.domain !== 'all' && !(state.bankMode === 'chapters' && state.selectedChapterKey)) {
      chips.push({ key: 'domain', label: state.bank.domain });
    }
    if (state.bank.sort !== 'paper') {
      const sn = { repeated: 'Most repeated', marks: 'Highest marks', certainty: 'Certainty' };
      chips.push({ key: 'sort', label: sn[state.bank.sort] || state.bank.sort });
    }
  }
  if (!chips.length) return '';
  return `<div class="active-chips" aria-label="Active filters">
    ${chips.map((c) => `<button class="af-chip" data-action="remove-filter-chip" data-fkey="${esc(c.key)}" title="Remove filter">${esc(c.label)}${icon('x')}</button>`).join('')}
  </div>`;
}

function chaptersHubHTML() {
  const chapters = getFilteredChapters();
  return `<section class="view view-chapters">
    <div class="clean-bar">
      ${bankModeSwitchHTML(true)}
      <label class="search clean-search">${icon('search')}<input id="chapterSearch" type="search" placeholder="Find a subject" value="${esc(state.chapterSearch)}" aria-label="Search subjects"></label>
    </div>
    ${activeFilterChipsHTML('chapters')}
    <div id="chapGridWrap" class="chap-grid-wrap">
      ${chaptersGridHTML(chapters)}
    </div>
  </section>`;
}

function refreshChaptersOnly() {
  const chapters = getFilteredChapters();
  const wrap = $('#chapGridWrap');
  if (wrap) wrap.innerHTML = chaptersGridHTML(chapters);
  renderTopbar();
}

function bankView() {
  if (state.bankMode === 'chapters' && !state.selectedChapterKey) {
    return chaptersHubHTML();
  }
  const filtered = getFilteredQuestions();
  const activeChapter = state.bankMode === 'chapters' && state.selectedChapterKey
    ? buildChapterGroups().find((g) => g.key === state.selectedChapterKey) || null
    : null;
  const orderedChaps = activeChapter ? getFilteredChapters() : [];
  const chPos = activeChapter ? orderedChaps.findIndex((g) => g.key === activeChapter.key) : -1;
  const prevChap = chPos > 0 ? orderedChaps[chPos - 1] : null;
  const nextChap = chPos >= 0 && chPos < orderedChaps.length - 1 ? orderedChaps[chPos + 1] : null;

  let selectedSummary = filtered.find((q) => Number(q.id) === Number(state.selectedId)) || filtered[0] || null;
  if (selectedSummary && Number(state.selectedId) !== Number(selectedSummary.id)) {
    state.selectedId = selectedSummary.id;
    loadQuestionDetail(selectedSummary.id);
  } else if (selectedSummary && !state.detailCache[selectedSummary.id] && !state.detailLoading) {
    loadQuestionDetail(selectedSummary.id);
  }
  const detail = selectedSummary ? state.detailCache[selectedSummary.id] : null;
  const fCnt = activeBankFilterCount();

  return `<section class="view view-bank${state.mobileDetailOpen ? ' mobile-detail-mode' : ''}">
    ${activeChapter ? `
      <div class="clean-bar chap-merged-bar" role="search">
        <button class="btn btn-ghost chap-back-btn" data-do="up" data-href="#/questions">${icon('left')}<span class="cb-lbl">Subjects</span></button>
        <label class="search clean-search">${icon('search')}<input id="bankSearch" type="search" placeholder="Search in subject" value="${esc(state.bank.search)}" aria-label="Search questions in this subject"></label>
        <span class="clean-count" id="bankCount"><b>${filtered.length}</b> shown</span>
        <div class="chap-step-btns">
          <button class="icon-btn chap-step" data-action="step-chapter" data-chkey="${prevChap ? esc(prevChap.key) : ''}" ${!prevChap ? 'disabled' : ''} title="${prevChap ? `Previous: ${esc(prevChap.chapterName)}` : 'First subject'}" aria-label="Previous subject">${icon('left')}</button>
          <button class="icon-btn chap-step" data-action="step-chapter" data-chkey="${nextChap ? esc(nextChap.key) : ''}" ${!nextChap ? 'disabled' : ''} title="${nextChap ? `Next: ${esc(nextChap.chapterName)}` : 'Last subject'}" aria-label="Next subject">${icon('right')}</button>
        </div>
      </div>` : `
      <div class="clean-bar bank-clean-bar" role="search">
        ${bankModeSwitchHTML(true)}
        <label class="search clean-search">${icon('search')}<input id="bankSearch" type="search" placeholder="Search questions" value="${esc(state.bank.search)}" aria-label="Search questions"></label>
        <span class="clean-count" id="bankCount"><b>${filtered.length}</b> of ${state.questions.length}</span>
      </div>`}
    <div class="refine-row">
      ${activeChapter && activeChapter.subtopicList.length > 1 ? `
        <label class="field topic-field"><select id="topicSelect" aria-label="Topic">
          <option value="all">All ${activeChapter.subtopicList.length} topics</option>
          ${activeChapter.subtopicList.map((t) => `<option value="${esc(t.key)}" ${state.selectedSubtopic === t.key ? 'selected' : ''}>${esc(t.name)} (${t.count})</option>`).join('')}
        </select><span class="chev">${icon('chevron')}</span></label>` : ''}
      <div class="subtopic-bar" id="studyChips" role="group" aria-label="Show">${studyChipsInnerHTML()}</div>
    </div>
    ${activeFilterChipsHTML('questions')}
    <div class="bank-body${state.mobileDetailOpen ? ' mobile-detail-active' : ''}">
      <div class="qlist" id="qlist" aria-label="Question list">
        ${qlistWindowHTML(filtered)}
      </div>
      <div class="qdetail" id="qdetail">
        ${!selectedSummary ? `<div class="empty-list" style="margin-top:20px">${icon('grid')}<div>${state.questions.length ? 'No question to show here.' : 'No question papers yet.'}</div></div>` : state.detailLoading || !detail ? detailSkeleton() : detailHTML(selectedSummary, detail)}
      </div>
    </div>
  </section>`;
}

function refreshBankListOnly() {
  const filtered = getFilteredQuestions();
  const listEl = $('#qlist');
  const cntEl = $('#bankCount');
  const inChap = state.bankMode === 'chapters' && Boolean(state.selectedChapterKey);
  if (cntEl) cntEl.innerHTML = inChap ? `<b>${filtered.length}</b> shown` : `<b>${filtered.length}</b> of ${state.questions.length}`;
  if (listEl) {
    listEl.innerHTML = qlistWindowHTML(filtered);
    listEl.scrollTop = 0;
    wireBankListScroll();
  }
  renderTopbar();
}

function detailHTML(summary, detail) {
  const q = detail.question;
  const freq = detail.frequency || {};
  const rc = Math.max(Number(summary.repeat_count || 1), Number(freq.total_occurrences || 1));

  const filteredList = getFilteredQuestions();
  const listPos = filteredList.findIndex((item) => Number(item.id) === Number(q.id));
  const hasPrev = listPos > 0;
  const hasNext = listPos >= 0 && listPos < filteredList.length - 1;

  const optEntries = Object.entries(q.options || {});
  const { text, ask } = splitStem(q.stem);

  return `<div class="detail-grid">
    <div class="mobile-detail-bar">
      <button class="btn btn-ghost" data-action="mobile-back">${icon('left')}${state.bankMode === 'chapters' && state.selectedChapterKey ? 'Chapter' : 'Questions'}</button>
      <span class="mdb-pos">${listPos >= 0 ? `${listPos + 1} of ${filteredList.length}` : ''}</span>
    </div>
    <header class="card qhero">
      <div class="qbadges">
        <span class="qmeta">${esc(qPaperLabel(summary))} · ${esc(qMarksDisplay(q))}</span>
        ${rc >= 2 ? askedBadgeHTML(rc) : ''}
        <div class="mark-group">${markButtonsHTML(q.id)}</div>
      </div>
      ${text ? `<p class="qcase">${esc(text)}</p>` : ''}
      <h1 class="qtitle">${esc(partsOnLines(ask))}</h1>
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
    </header>

    ${storedAnswerHTML(summary, detail)}
    ${historySectionHTML(freq)}
    <div class="action-bar">
      <button class="icon-btn" data-action="mobile-step" data-dir="-1" ${!hasPrev ? 'disabled' : ''} aria-label="Previous question">${icon('left')}</button>
      ${markButtonsHTML(q.id)}
      ${doubtContext() ? `<button class="icon-btn ask" data-do="doubt-open" aria-label="Ask a doubt">${icon('chat')}</button>` : ''}
      <button class="icon-btn" data-action="mobile-step" data-dir="1" ${!hasNext ? 'disabled' : ''} aria-label="Next question">${icon('right')}</button>
    </div>
  </div>`;
}

/* Every earlier time this concept was asked */
function historySectionHTML(freq) {
  const items = (freq.matches || [])
    .map((m) => state.questions.find((q) => Number(q.id) === Number(m.question_id)))
    .filter(Boolean)
    .sort((a, z) => (z.year || 0) - (a.year || 0));
  if (!items.length) return '';
  return `<details class="card history-card">
    <summary><span class="card-title">${icon('repeat')}Also asked in</span><span class="sources-summary">${esc([...new Set(items.map((q) => q.year).filter(Boolean))].join(', '))}</span>${icon('chevron')}</summary>
    <div class="rows">${items.map((q) => questionLinkHTML(q)).join('')}</div>
  </details>`;
}

function formatRichInline(raw) {
  let s = esc(raw || '');
  // Convert **bold** safely after HTML-escaping
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/\s*-&gt;\s*/g, ' → ');
  // Subtle inline textbook citation chip: [Rosen p. 1652] / [Tintinalli p. 812] / [p. 1432]
  s = s.replace(/\[((?:(?:Rosen|Tintinalli)?(?:&#39;|’)?s?\s*pp?\.?\s*(?:e\d+|\d+)(?:[-–]e?\d+)?(?:\s*,\s*(?:e\d+|\d+)(?:[-–]e?\d+)?)*(?:\s*[,;]\s*)?)+)\]/gi, '<span class="inl-cite">$1</span>');
  // Subtle AI / Guideline supplement badge
  s = s.replace(/\[(AI|Guideline|Updated Guideline|AI Note|AI Supplement)\]/gi, '<span class="inl-ai">$1</span>');
  // Guideline with its year, [ESC 2025], and [Std]: standard teaching found in neither book
  s = s.replace(/\[((?:[A-Z][\w./&;-]*\s){1,4}\d{4})\]/g, '<span class="inl-ai">$1</span>');
  s = s.replace(/\[Std\]/g, '<span class="inl-cite" title="Standard teaching">Std</span>');
  return s;
}

function decisionTreeHTML(tree) {
  if (!tree || !Array.isArray(tree.nodes) || tree.nodes.length < 2) return '';
  const nodeMap = new Map(tree.nodes.map((n) => [String(n.id), n]));
  const rendered = new Set();

  function branchDepthHint(nd) {
    if (!nd) return 0;
    const brs = Array.isArray(nd.branches) ? nd.branches : [];
    return brs.length ? 1 : 0;
  }

  function renderNode(nd, depth = 0) {
    if (!nd || depth > 8) return '';
    const nid = String(nd.id);
    if (rendered.has(nid)) {
      return `<div class="dt-ref"><span class="dt-ref-arrow" aria-hidden="true">→</span><span>${esc(nd.label)}</span></div>`;
    }
    rendered.add(nid);
    const kind = nd.kind || 'action';
    const rawBranches = Array.isArray(nd.branches) ? nd.branches : [];
    const validBranches = rawBranches
      .map((br) => ({ br, target: nodeMap.get(String(br.to)) }))
      .filter((x) => Boolean(x.target));
    const kindLabel = kind === 'start' ? 'Start' : kind === 'decision' ? 'Decision' : kind === 'endpoint' ? 'Goal' : '';

    let childrenHTML = '';
    if (validBranches.length >= 2) {
      // Put concise exit/leaf branches before deeper subtrees so the main spine reads straight down
      const ordered = validBranches.slice().sort((a, z) => {
        const aLeaf = rendered.has(String(a.target.id)) ? 0 : (branchDepthHint(a.target) ? 2 : 1);
        const zLeaf = rendered.has(String(z.target.id)) ? 0 : (branchDepthHint(z.target) ? 2 : 1);
        return aLeaf - zLeaf;
      });
      childrenHTML = `<div class="dt-branches">
        ${ordered.map(({ br, target }) => {
          const isRef = rendered.has(String(target.id));
          const isCompactLeaf = !isRef && !(Array.isArray(target.branches) && target.branches.length);
          const condTxt = esc(br.cond || 'Next');
          if (isRef) {
            return `<div class="dt-branch dt-branch-inline">
              <span class="dt-cond">${condTxt}</span>
              <span class="dt-ref-arrow" aria-hidden="true">→</span>
              <span class="dt-ref-lbl">${esc(target.label)}</span>
            </div>`;
          }
          return `<div class="dt-branch${isCompactLeaf ? ' dt-branch-leaf' : ''}">
            <div class="dt-cond-row"><span class="dt-cond">${condTxt}</span></div>
            ${renderNode(target, depth + 1)}
          </div>`;
        }).join('')}
      </div>`;
    } else if (validBranches.length === 1) {
      const { br, target } = validBranches[0];
      childrenHTML = `<div class="dt-connector">${br.cond ? `<span class="dt-cond-inline">${esc(br.cond)}</span>` : '<span class="dt-arrow-down" aria-hidden="true">↓</span>'}</div>${renderNode(target, depth + 1)}`;
    }

    return `<div class="dt-subtree">
      <div class="dt-node dt-${esc(kind)}">
        <div class="dt-node-head">
          ${kindLabel ? `<span class="dt-kind">${esc(kindLabel)}</span>` : ''}
          <span class="dt-label">${esc(nd.label)}</span>
        </div>
        ${nd.detail ? `<div class="dt-detail">${formatRichInline(nd.detail)}</div>` : ''}
      </div>
      ${childrenHTML}
    </div>`;
  }

  const root = tree.nodes[0];
  let html = renderNode(root, 0);
  const orphans = tree.nodes.filter((n) => !rendered.has(String(n.id)));
  if (orphans.length) {
    html += `<div class="dt-orphans">${orphans.map((n) => renderNode(n, 0)).join('')}</div>`;
  }
  return `<div class="dt-wrap">
    <div class="fc-header">${icon('diagram')}<span>${esc(tree.title || 'Clinical Decision Pathway')}</span></div>
    <div class="dt-canvas">${html}</div>
  </div>`;
}

function timelineHTML(tl) {
  if (!tl || !Array.isArray(tl.phases) || !tl.phases.length) return '';
  return `<div class="tl-wrap">
    <div class="fc-header">${icon('clock')}<span>${esc(tl.title || 'Protocol Timeline')}</span></div>
    <div class="tl-list">
      ${tl.phases.map((ph) => `
        <div class="tl-item">
          <div class="tl-dot" aria-hidden="true"></div>
          <div class="tl-card">
            <div class="tl-top">
              ${ph.time ? `<span class="tl-time">${esc(ph.time)}</span>` : ''}
              ${ph.title ? `<span class="tl-title">${esc(ph.title)}</span>` : ''}
            </div>
            <ul>${(ph.actions || []).map((a) => `<li>${formatRichInline(a)}</li>`).join('')}</ul>
          </div>
        </div>
      `).join('')}
    </div>
  </div>`;
}

function drugCardsHTML(drugs) {
  if (!Array.isArray(drugs) || !drugs.length) return '';
  return `<div class="drug-wrap">
    <div class="fc-header">${icon('zap')}<span>Drugs and doses</span></div>
    <div class="drug-grid">
      ${drugs.map((d) => `
        <div class="drug-card">
          <div class="drug-top">
            <span class="drug-name">${esc(d.drug)}</span>
            ${d.route ? `<span class="drug-route">${esc(d.route)}</span>` : ''}
          </div>
          ${d.dose ? `<div class="drug-dose">${esc(d.dose)}</div>` : ''}
          ${d.role ? `<div class="drug-role">${formatRichInline(d.role)}</div>` : ''}
          ${d.caution ? `<div class="drug-caution">${icon('alert')}<span>${formatRichInline(d.caution)}</span></div>` : ''}
          ${d.source_tag ? `<div class="drug-src">${esc(d.source_tag)}</div>` : ''}
        </div>
      `).join('')}
    </div>
  </div>`;
}

function scoringHTML(sc) {
  if (!sc || !sc.name || !Array.isArray(sc.items) || !sc.items.length) return '';
  return `<div class="score-card">
    <div class="score-head">
      <span class="score-title">${icon('checkCircle')}${esc(sc.name)}</span>
      ${sc.cutoff ? `<span class="score-cutoff">${esc(sc.cutoff)}</span>` : ''}
    </div>
    <div class="score-rows">
      ${sc.items.map((it) => `
        <div class="score-row">
          <span class="score-crit">${formatRichInline(it.criterion)}</span>
          ${it.points ? `<span class="score-pts">${esc(it.points)}</span>` : ''}
        </div>
      `).join('')}
    </div>
  </div>`;
}

function mnemonicsHTML(items) {
  if (!Array.isArray(items) || !items.length) return '';
  return `<div class="recall-block">
    <div class="fc-header">${icon('sparkles')}<span>Mnemonics</span></div>
    <div class="mnem-grid">
      ${items.map((m) => `
        <div class="mnem-card">
          <div class="mnem-title">${esc(m.title || 'Mnemonic')}</div>
          <div class="mnem-hook">${esc(m.hook)}</div>
          ${m.breakdown ? `<div class="mnem-break">${formatRichInline(m.breakdown)}</div>` : ''}
        </div>
      `).join('')}
    </div>
  </div>`;
}

function trapsHTML(items) {
  if (!Array.isArray(items) || !items.length) return '';
  return `<div class="recall-block">
    <div class="fc-header warn">${icon('alert')}<span>Exam traps</span></div>
    <div class="trap-list">
      ${items.map((t) => `
        <div class="trap-card">
          ${t.trap ? `<div class="trap-wrong"><b>Trap:</b> ${formatRichInline(t.trap)}</div>` : ''}
          ${t.truth ? `<div class="trap-right"><b>Fact:</b> ${formatRichInline(t.truth)}</div>` : ''}
        </div>
      `).join('')}
    </div>
  </div>`;
}

function aiTableHTML(tbl) {
  if (!tbl || !Array.isArray(tbl.headers) || !tbl.headers.length || !Array.isArray(tbl.rows) || !tbl.rows.length) {
    return '';
  }
  const cites = tbl.citations || [];
  return `<div class="ai-table-block">
    ${tbl.title || cites.length ? `<div class="ai-table-head">
      ${tbl.title ? `<span class="ai-table-title">${esc(tbl.title)}</span>` : ''}
      ${cites.length ? `<div class="ai-table-cites">${cites.map((c) => `
        <span class="cite static">${icon('bookOpen')}p. ${esc(c.printed_page || c.pdf_page)}</span>
      `).join('')}</div>` : ''}
    </div>` : ''}
    <div class="ai-table-wrap">
      <table class="ai-table${tbl.headers.length > 3 && !tbl.compact ? ' wide' : ''}${tbl.compact ? ' compact' : ''}">
        <thead><tr>${tbl.headers.map((h) => `<th>${esc(h)}</th>`).join('')}</tr></thead>
        <tbody>
          ${tbl.rows.map((row) => `<tr>${row.map((cell, i) => `<td data-label="${esc(tbl.headers[i] || '')}">${cell ? `<span>${formatRichInline(cell)}</span>` : ''}</td>`).join('')}</tr>`).join('')}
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
          ${st.detail ? `<div class="fc-detail">${formatRichInline(st.detail)}</div>` : ''}
        </div>
        ${idx < steps.length - 1 ? `<div class="fc-arrow" aria-hidden="true"><svg viewBox="0 0 20 18" width="16" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 1v14M5 10l5 5 5-5"/></svg></div>` : ''}
      `).join('')}
    </div>
  </div>`;
}

function crumbText(m) {
  // The breadcrumb starts with the full book title, which the card already shows.
  const parts = String(m.chunk_breadcrumb || m.section_title || '').split(/\s*>\s*/).filter(Boolean);
  if (parts.length > 1 && m.book_title && parts[0].slice(0, 12) === String(m.book_title).slice(0, 12)) parts.shift();
  return parts.join(' › ');
}

function syncLayoutClasses() {
  const appEl = $('#appRoot');
  if (!appEl) return;
  appEl.classList.toggle('dock-open', Boolean(state.dock.open));
  appEl.classList.toggle('dock-full-mode', Boolean(state.dock.open && state.dock.full));
  appEl.classList.toggle('rail-collapsed', Boolean(state.railCollapsed));
  appEl.classList.toggle('reading', isReading());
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
   Dedicated Quick Lookup View (Paste Text / Screenshot OCR -> Save to PYQs)
   ------------------------------------------------------------------ */
function quickLookupView() {
  const lk = state.lookup;
  return `<section class="view">
    <div class="ql-head">
      <p>Paste a question or add a screenshot to find the textbook page it comes from.</p>
    </div>

    <div class="ql-grid">
      <div class="card ql-panel">
        <div class="ql-tabs">
          <button class="tab ${lk.tab === 'paste' ? 'on' : ''}" data-action="lookup-tab" data-tab="paste">${icon('file')}Paste question</button>
          <button class="tab ${lk.tab === 'image' ? 'on' : ''}" data-action="lookup-tab" data-tab="image">${icon('image')}Screenshot</button>
        </div>
        ${lk.tab === 'paste' ? `
          <textarea class="lookup-textarea" id="lookupText" style="min-height:150px" placeholder="Paste a question" aria-label="Question text">${esc(lk.text)}</textarea>
          <div class="ql-actions">
            <button class="btn btn-primary" data-action="lookup-find" ${lk.loading ? 'disabled' : ''}>${icon('search')}${lk.loading ? 'Searching books…' : 'Find source'}</button>
            ${lk.text || lk.result ? `<button class="btn btn-ghost btn-sm" data-action="lookup-clear">Clear</button>` : ''}
          </div>
        ` : `
          <div class="dropzone" data-drop="lookup" style="padding:32px 18px" role="button" tabindex="0" data-action="pick-lookup">
            <div class="dz-icon">${icon('image')}</div>
            <div class="dz-title">${lk.ocrName ? esc(lk.ocrName) : 'Add a screenshot of the question'}</div>
            <div class="dz-sub">Tap to choose, or drop an image here</div>
          </div>
          <input type="file" id="lookupFile" accept="image/*" hidden>
          ${lk.ocrText ? `<div class="ocr-box">
            <div class="ocr-head">${icon('scan')}Extracted text · ${esc(lk.ocrName)}</div>
            <div class="ocr-text">${esc(lk.ocrText)}</div>
          </div>` : ''}
          <div class="ql-actions">
            ${lk.ocrText ? `<button class="btn btn-primary" data-action="lookup-find" ${lk.loading ? 'disabled' : ''}>${icon('search')}Search again</button>` : ''}
            ${lk.ocrText || lk.result ? `<button class="btn btn-ghost btn-sm" data-action="lookup-clear">Clear</button>` : ''}
          </div>
        `}
      </div>

      <div id="lookupResult">
        ${lk.loading ? `<div class="card ql-panel">${lookupSkeleton()}</div>` : lk.result ? `<div class="card ql-panel">${lookupResultHTML(lk.result)}</div>` : `<div class="ql-result-empty">
          ${icon('bookOpen')}
          <div>The matching book, page and passage will show here.</div>
        </div>`}
      </div>
    </div>
  </section>`;
}

/* ------------------------------------------------------------------
   Library health (admin only, opened from Manage library)
   ------------------------------------------------------------------ */
async function ensureAnalyticsLoaded(force = false) {
  if (state.analytics && !force) return;
  try {
    state.analytics = await api('/api/analytics');
    if (state.view === 'health' || state.view === 'home') renderView();
  } catch (err) {
    toast(esc(err.message), { kind: 'bad', icon: 'alert' });
  }
}

function healthView() {
  const an = state.analytics;
  if (!an) {
    return `<section class="view"><div class="sk-detail"><div class="sk-card"><div class="sk sk-block"></div><div class="sk sk-line w60"></div></div></div></section>`;
  }
  const counts = an.counts || {};
  const totalQ = Number(counts.questions || state.questions.length || 0);
  const matchedQ = Number(counts.matched || 0);
  const coveragePct = totalQ ? Math.round((matchedQ / totalQ) * 100) : 0;
  const papers = an.paper_breakdown || [];
  const maxPaperMarks = Math.max(1, ...papers.map((p) => p.total_marks || p.question_count || 0));
  const bookYield = an.book_yield || [];

  const exactCnt = state.questions.filter((q) => certaintyPct(q) >= 90).length;
  const paraCnt = state.questions.filter((q) => certaintyPct(q) >= 75 && certaintyPct(q) < 90).length;
  const uncQs = state.questions.filter((q) => statusOf(q) === 'uncertain');
  const notInCnt = state.questions.filter((q) => statusOf(q) === 'notinbooks').length;
  const untrCnt = state.questions.filter((q) => statusOf(q) === 'untraced').length;

  return `<section class="view view-health">
    ${libraryHealthHTML({ counts, papers, maxPaperMarks, bookYield, totalQ, matchedQ, coveragePct, exactCnt, paraCnt, uncQs, notInCnt, untrCnt })}
  </section>`;
}

/* Admin-only: indexing and match quality, kept out of the students' way */
function libraryHealthHTML({ counts, papers, maxPaperMarks, bookYield, totalQ, matchedQ, coveragePct, exactCnt, paraCnt, uncQs, notInCnt, untrCnt }) {
  return `
    <div class="metric-grid">
      <div class="card metric"><div class="m-label">${icon('book')}Indexed library</div><div class="m-val">${counts.books || 0}<small> books</small></div><div class="m-sub">${(counts.pages || 0).toLocaleString()} pages · ${counts.ocr_pages || 0} OCR</div></div>
      <div class="card metric"><div class="m-label">${icon('grid')}Question bank</div><div class="m-val">${totalQ}<small> PYQs</small></div><div class="m-sub">${papers.length} exam papers</div></div>
      <div class="card metric"><div class="m-label">${icon('target')}Library coverage</div><div class="m-val">${coveragePct}<small>%</small></div><div class="m-sub">${matchedQ} of ${totalQ} traced</div></div>
    </div>

    <div class="an-grid">
      <div class="card an-card">
        <h3>${icon('chart')}Papers</h3>
        <div class="bar-list">
          ${papers.map((p) => {
            const val = p.total_marks || p.question_count || 0;
            return `<div class="bar-row">
              <span class="bar-name">${esc(prettyPaperName(p.paper_label, p.paper_label))}</span>
              <span class="bar-track"><i style="width:${Math.round((val / maxPaperMarks) * 100)}%"></i></span>
              <span class="bar-val"><b>${Math.round(p.total_marks || 0)}</b>m · ${p.question_count}Q</span>
            </div>`;
          }).join('')}
        </div>
      </div>

      <div class="card an-card">
        <h3>${icon('checkCircle')}Match quality</h3>
        <div class="bar-list">
          ${[
            { label: 'Exact match (90–100%)', n: exactCnt },
            { label: 'Paraphrased (75–89%)', n: paraCnt },
            { label: 'Uncertain (<75%)', n: uncQs.length },
            { label: 'Not in books', n: notInCnt },
            { label: 'Untraced', n: untrCnt },
          ].map((r) => `<div class="bar-row">
            <span class="bar-name">${r.label}</span>
            <span class="bar-track"><i style="width:${totalQ ? Math.round((r.n / totalQ) * 100) : 0}%"></i></span>
            <span class="bar-val"><b>${r.n}</b> Q</span>
          </div>`).join('')}
        </div>

          <div class="batch-card">
            <div class="batch-icon">${icon('sparkles')}</div>
            <div class="batch-main">
              <h3>Upgrade uncertain matches with AI</h3>
              <p>${uncQs.length ? `${uncQs.length} question${uncQs.length === 1 ? '' : 's'} below 75% certainty can be deep-traced automatically.` : 'All traceable uncertain matches have already been evaluated.'}</p>
            </div>
            <button class="btn btn-primary btn-sm" data-action="batch-upgrade" ${!uncQs.length || !state.aiStatus.enabled || state.batchRunning ? 'disabled' : ''}>
              ${state.batchRunning ? 'Running…' : !state.aiStatus.enabled ? 'AI Unavailable' : uncQs.length ? `Upgrade ${Math.min(40, uncQs.length)} with AI` : 'Up to date'}
            </button>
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
    </div>`;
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
      <div><h2>Library files</h2><p>Add a textbook or question paper, or sync the folders below.</p></div>
      <button class="icon-btn" data-action="close-library" aria-label="Close">${icon('x')}</button>
    </div>
    <div class="lookup-body" style="display:flex;flex-direction:column;gap:14px">
      <a class="folder-row" href="#/health" style="border:1px solid var(--line);border-radius:10px">
        <div class="folder-ic">${icon('chart')}</div>
        <div style="min-width:0"><div class="folder-path">Library health</div></div>
        ${icon('right')}
      </a>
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
      ${(intel.domains || []).slice(0, 2).map((d) => `<span class="chip accent">${esc(d)}</span>`).join('')}
      ${state.lookup.saved ? `<span class="chip accent">${icon('check')}Added to Bank</span>` : ''}
    </div>
    <div class="lr-main">
      ${valid.slice(0, 3).map((m, i) => `
        <div class="lr-source">
          <div class="lr-src-top">
            <span class="rank ${i === 0 ? 'top' : ''}">#${i + 1}</span>
            <span>${esc(bookShortTitle(m.book_title))}</span>
            <span class="pill">p. ${esc(m.printed_page || m.pdf_page)}</span>
          </div>
          <div class="lr-crumb">${esc(crumbText(m))}</div>
          ${m.matched_quote ? `<div class="lr-excerpt">${esc(m.matched_quote)}</div>` : ''}
        </div>`).join('')}
      <div class="lr-save">
        <button class="btn btn-primary btn-sm" data-action="save-lookup" ${state.lookup.saved ? 'disabled' : ''}>${icon('plus')}${state.lookup.saved ? 'Added to Questions' : 'Add to Questions'}</button>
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
    toast('Added to Questions.', {
      icon: 'checkCircle',
      action: newId ? { label: 'Open', fn: () => { window.location.hash = questionsHref('all', { q: newId }); } } : null,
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
  rememberQuestion(qid);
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
  if (detailEl.dataset.qid !== String(qid)) {
    detailEl.dataset.qid = String(qid);
    detailEl.scrollTop = 0;
  }
  updateReadBar(detailEl);
  renderDoubt();
}

let _rowOffset = 0;
function selectedRowOffset(listEl) {
  const row = listEl.querySelector(`.qitem[data-qid="${state.selectedId}"]`);
  return row ? row.getBoundingClientRect().top - listEl.getBoundingClientRect().top : null;
}
function showMobileDetail(on) {
  const listEl = $('#qlist');
  const wasHidden = Boolean($('.view-bank.mobile-detail-mode'));
  // On a phone the list is hidden while reading, and hiding an element resets its scroll.
  if (on && !wasHidden && listEl) _rowOffset = selectedRowOffset(listEl) || 0;
  state.mobileDetailOpen = on;
  const bankViewEl = $('.view-bank');
  const bankBody = $('.bank-body');
  if (bankViewEl) bankViewEl.classList.toggle('mobile-detail-mode', on);
  if (bankBody) bankBody.classList.toggle('mobile-detail-active', on);
  syncLayoutClasses();
  if (!on && wasHidden && listEl && window.innerWidth <= 860) {
    // Put the row back where it was tapped.
    const now = selectedRowOffset(listEl);
    if (now !== null) listEl.scrollTop += now - clamp(_rowOffset, 0, listEl.clientHeight - 120);
  }
}

function stepMobileQuestion(dir) {
  const list = getFilteredQuestions();
  if (!list.length) return;
  const idx = list.findIndex((q) => Number(q.id) === Number(state.selectedId));
  const nextIdx = clamp((idx < 0 ? 0 : idx) + Number(dir || 0), 0, list.length - 1);
  if (list[nextIdx]) {
    selectQuestion(list[nextIdx].id);
  }
}

function selectQuestion(qid) {
  qid = Number(qid);
  if (!qid) return;
  state.selectedId = qid;
  const wasOpen = state.mobileDetailOpen;
  showMobileDetail(true);
  // On a phone the question is its own screen, so Back returns to the list. Otherwise just track it.
  commitRoute(wasOpen || window.innerWidth > 860);
  $$('.qitem').forEach((el) => {
    const isAct = Number(el.dataset.qid) === qid;
    el.classList.toggle('active', isAct);
    el.setAttribute('aria-pressed', String(isAct));
  });
  const active = $('.qitem.active');
  if (active) active.scrollIntoView({ block: 'nearest' });
  loadQuestionDetail(qid);
}

function rememberQuestion(qid) {
  if (!state.mobileDetailOpen || (study.last && study.last.type === 'q' && study.last.id === Number(qid))) return;
  study.last = { type: 'q', id: Number(qid) };
  saveStudy();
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

/* ------------------------------------------------------------------
   Topic Mastery Quiz Popup Modal
   ------------------------------------------------------------------ */
function openQuizModal(qid) {
  qid = Number(qid);
  const detail = state.detailCache[qid];
  const cached = detail && detail.quiz && Array.isArray(detail.quiz.questions) && detail.quiz.questions.length ? detail.quiz : null;
  state.quizModal = {
    open: true,
    qid,
    phase: 'setup',
    count: (cached && cached.questions.length >= 7) ? 8 : 5,
    difficulty: (cached && cached.difficulty) || 'mixed',
    quiz: cached,
    activeQuestions: cached ? cached.questions : [],
    idx: 0,
    answers: {},
    isRetryMissed: false,
    error: '',
    reviewOpen: false,
  };
  const ov = $('#quizOverlay');
  if (ov) ov.classList.add('open');
  renderQuizModal();
}

function closeQuizModal() {
  state.quizModal.open = false;
  const ov = $('#quizOverlay');
  if (ov) ov.classList.remove('open');
}

async function generateAndStartQuiz(refresh = false) {
  const qm = state.quizModal;
  if (!qm.qid) return;
  if (!refresh && qm.quiz && qm.quiz.questions && qm.quiz.questions.length) {
    qm.activeQuestions = qm.quiz.questions;
    qm.idx = 0;
    qm.answers = {};
    qm.isRetryMissed = false;
    qm.reviewOpen = false;
    qm.phase = 'playing';
    renderQuizModal();
    return;
  }
  qm.phase = 'loading';
  qm.error = '';
  renderQuizModal();
  try {
    const res = await api(`/api/questions/${qm.qid}/quiz`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ count: qm.count, difficulty: qm.difficulty, refresh: true }),
    });
    qm.quiz = res;
    if (state.detailCache[qm.qid]) state.detailCache[qm.qid].quiz = res;
    qm.activeQuestions = res.questions || [];
    qm.idx = 0;
    qm.answers = {};
    qm.isRetryMissed = false;
    qm.reviewOpen = false;
    qm.phase = 'playing';
    renderQuizModal();
  } catch (err) {
    qm.error = err.message || 'Could not generate quiz.';
    qm.phase = 'setup';
    renderQuizModal();
  }
}

function computeQuizStats(questions, answers) {
  const total = questions.length;
  let score = 0;
  const byTag = {};
  const missed = [];
  questions.forEach((item, i) => {
    const key = item.id || `q${i + 1}`;
    const picked = answers[key];
    const ok = Number(picked) === Number(item.correct_index);
    const tag = item.concept_tag || 'Core Concept';
    if (!byTag[tag]) byTag[tag] = { tag, right: 0, total: 0, tips: [] };
    byTag[tag].total += 1;
    if (ok) {
      score += 1;
      byTag[tag].right += 1;
    } else {
      missed.push({ ...item, picked });
      if (item.study_tip) byTag[tag].tips.push(item.study_tip);
    }
  });
  const pct = total ? Math.round((score / total) * 100) : 0;
  const breakdown = Object.values(byTag).sort((a, z) => (a.right / a.total) - (z.right / z.total) || z.total - a.total);
  const weakAreas = breakdown.filter((b) => b.right < b.total).map((b) => b.tag);
  return { score, total, pct, breakdown, weakAreas, missed };
}

async function finalizeQuizAttempt() {
  const qm = state.quizModal;
  qm.phase = 'results';
  qm.reviewOpen = false;
  renderQuizModal();
  if (!qm.isRetryMissed && qm.quiz && qm.qid) {
    const stats = computeQuizStats(qm.activeQuestions, qm.answers);
    noteActivity();
    renderRail();
    if (stats.pct >= 85 && markOf(qm.qid) !== 'done') {
      const { qid } = qm;
      toast('Strong score on this topic.', { action: { label: 'Mark as done', fn: () => { if (markOf(qid) !== 'done') setMark(qid, 'done'); } }, duration: 7000 });
    }
    const payload = {
      score: stats.score,
      total: stats.total,
      pct: stats.pct,
      answers: qm.answers,
      weak_areas: stats.weakAreas,
      breakdown: Object.fromEntries(stats.breakdown.map((b) => [b.tag, { right: b.right, total: b.total }])),
    };
    try {
      const updated = await api(`/api/questions/${qm.qid}/quiz/attempt`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      qm.quiz = updated;
      if (state.detailCache[qm.qid]) {
        state.detailCache[qm.qid].quiz = updated;
        renderBankDetailOnly(qm.qid);
      }
    } catch (_) {}
  }
}

function quizVerdict(pct) {
  if (pct >= 85) return { label: 'Strong mastery', cls: 'ok', desc: 'You have this topic ready for the exam.' };
  if (pct >= 65) return { label: 'Solid foundation', cls: 'ok', desc: 'Good grasp overall. Review the highlighted weak area below.' };
  if (pct >= 40) return { label: 'Needs revision', cls: 'warn', desc: 'Go over the weak spots below, then retry.' };
  return { label: 'Revisit fundamentals', cls: 'bad', desc: 'Read the quick revision and textbook pages, then retry.' };
}

function renderQuizModal() {
  const modal = $('#quizModal');
  const qm = state.quizModal;
  if (!modal || !qm.open) return;

  const detail = state.detailCache[qm.qid];
  const qStem = (detail && detail.question && detail.question.stem) || '';
  const topicName = (qm.quiz && qm.quiz.topic) || qStem.slice(0, 56);
  const headSubtitle = qm.phase === 'playing'
    ? `Question ${qm.idx + 1} of ${qm.activeQuestions.length}${qm.isRetryMissed ? ' · Weak-area drill' : ''}`
    : (qm.quiz && qm.quiz.topic ? qm.quiz.topic : 'Topic Mastery Check');

  const headerHTML = `<div class="modal-head quiz-head">
    <div style="min-width:0">
      <h2>${icon('target')}Topic Quiz</h2>
      <p>${esc(headSubtitle)}</p>
    </div>
    <button class="icon-btn" data-action="close-quiz" aria-label="Close quiz">${icon('x')}</button>
  </div>`;

  if (qm.phase === 'loading') {
    modal.innerHTML = `${headerHTML}<div class="quiz-body quiz-loading">
      <div class="quiz-spin-ring"></div>
      <h3>Writing ${qm.count} questions…</h3>
      <p>Using Rosen's and Tintinalli's.</p>
    </div>`;
    return;
  }

  if (qm.phase === 'setup') {
    const cached = qm.quiz && Array.isArray(qm.quiz.questions) && qm.quiz.questions.length ? qm.quiz : null;
    const lastAtt = cached && cached.last_attempt && typeof cached.last_attempt.pct === 'number' ? cached.last_attempt : null;
    modal.innerHTML = `${headerHTML}<div class="quiz-body">
      <div class="quiz-topic-card">
        <div class="quiz-topic-lbl">Testing understanding of</div>
        <div class="quiz-topic-name">${esc(topicName || 'This question topic')}</div>
        ${lastAtt ? `<div class="quiz-last-row">
          <span class="chip ${lastAtt.pct >= 65 ? 'accent' : 'warn'}">Last score: ${lastAtt.score}/${lastAtt.total} (${lastAtt.pct}%)</span>
          ${(lastAtt.weak_areas || []).length ? `<span class="quiz-last-weak">Weak: ${esc(lastAtt.weak_areas.slice(0, 2).join(', '))}</span>` : ''}
        </div>` : ''}
      </div>
      ${qm.error ? `<div class="quiz-err">${icon('alert')}${esc(qm.error)}</div>` : ''}
      <div class="quiz-setup-grid">
        <div class="fp-group">
          <div class="fp-label">Questions</div>
          <div class="book-seg" style="width:100%">
            <button class="book-seg-btn${qm.count === 5 ? ' on' : ''}" data-action="quiz-count" data-val="5">5 Qs · Quick</button>
            <button class="book-seg-btn${qm.count === 8 ? ' on' : ''}" data-action="quiz-count" data-val="8">8 Qs · Deep</button>
          </div>
        </div>
        <div class="fp-group">
          <div class="fp-label">Difficulty</div>
          <div class="book-seg" style="width:100%">
            <button class="book-seg-btn${qm.difficulty === 'core' ? ' on' : ''}" data-action="quiz-diff" data-val="core">Core</button>
            <button class="book-seg-btn${qm.difficulty === 'mixed' ? ' on' : ''}" data-action="quiz-diff" data-val="mixed">Mixed</button>
            <button class="book-seg-btn${qm.difficulty === 'tricky' ? ' on' : ''}" data-action="quiz-diff" data-val="tricky">Tricky</button>
          </div>
        </div>
      </div>
      <div class="quiz-foot">
        ${cached ? `
          <button class="btn btn-primary" data-action="quiz-start" data-refresh="0">${icon('target')}Retake saved quiz (${cached.questions.length} Qs)</button>
          <button class="btn btn-soft" data-action="quiz-start" data-refresh="1" ${!state.aiStatus.enabled ? 'disabled' : ''}>${icon('refresh')}Generate new</button>
        ` : `
          <button class="btn btn-primary" data-action="quiz-start" data-refresh="1" ${!state.aiStatus.enabled ? 'disabled' : ''}>${icon('sparkles')}${state.aiStatus.enabled ? 'Generate &amp; Start Quiz' : 'AI not configured'}</button>
        `}
      </div>
    </div>`;
    return;
  }

  if (qm.phase === 'playing') {
    const item = qm.activeQuestions[qm.idx];
    if (!item) { finalizeQuizAttempt(); return; }
    const qKey = item.id || `q${qm.idx + 1}`;
    const picked = qm.answers[qKey];
    const answered = picked !== undefined;
    const isCorrect = answered && Number(picked) === Number(item.correct_index);
    const progPct = Math.round(((qm.idx + (answered ? 1 : 0)) / Math.max(1, qm.activeQuestions.length)) * 100);
    const letters = ['A', 'B', 'C', 'D'];
    const isLast = qm.idx >= qm.activeQuestions.length - 1;

    modal.innerHTML = `${headerHTML}
      <div class="quiz-prog"><i style="width:${progPct}%"></i></div>
      <div class="quiz-body">
        <div class="quiz-meta-row">
          <span class="chip accent">${esc(item.concept_tag || 'Concept')}</span>
          ${item.difficulty ? `<span class="chip solid">${esc(item.difficulty)}</span>` : ''}
          ${item.source_tag ? `<span class="quiz-src-tag">${esc(item.source_tag)}</span>` : ''}
        </div>
        <div class="quiz-qtext">${esc(item.question)}</div>
        <div class="quiz-opts">
          ${(item.options || []).map((opt, oi) => {
            let cls = '';
            if (answered) {
              if (oi === Number(item.correct_index)) cls = 'correct';
              else if (oi === Number(picked)) cls = 'wrong';
              else cls = 'dim';
            }
            return `<button class="quiz-opt ${cls}" data-action="quiz-pick" data-opt="${oi}" ${answered ? 'disabled' : ''}>
              <span class="qo-let">${letters[oi] || oi + 1}</span>
              <span class="qo-txt">${esc(opt)}</span>
              ${answered && oi === Number(item.correct_index) ? `<span class="qo-ic">${icon('check')}</span>` : ''}
              ${answered && oi === Number(picked) && oi !== Number(item.correct_index) ? `<span class="qo-ic">${icon('x')}</span>` : ''}
            </button>`;
          }).join('')}
        </div>
        ${answered ? `
          <div class="quiz-exp ${isCorrect ? 'ok' : 'bad'}">
            <div class="quiz-exp-head">${icon(isCorrect ? 'checkCircle' : 'alert')}<b>${isCorrect ? 'Correct!' : `Correct answer: ${letters[item.correct_index] || ''}`}</b></div>
            <p>${formatRichInline(item.explanation || '')}</p>
            ${item.study_tip && !isCorrect ? `<div class="quiz-tip"><b>Remember:</b> ${formatRichInline(item.study_tip)}</div>` : ''}
          </div>
        ` : ''}
        <div class="quiz-foot quiz-play-foot">
          <button class="btn btn-sm btn-ghost" data-action="close-quiz">Exit</button>
          ${answered ? `<button class="btn btn-sm btn-primary" data-action="quiz-next">${isLast ? 'See Results' : 'Next Question'}${icon('arrowRight')}</button>` : '<span class="quiz-hint">Select an option to check</span>'}
        </div>
      </div>`;
    return;
  }

  // Results & Diagnostic Breakdown
  const stats = computeQuizStats(qm.activeQuestions, qm.answers);
  const verdict = quizVerdict(stats.pct);
  const r = 34;
  const circ = 2 * Math.PI * r;
  const offset = circ - (stats.pct / 100) * circ;
  const weakRows = stats.breakdown.filter((b) => b.right < b.total);

  modal.innerHTML = `${headerHTML}<div class="quiz-body quiz-results">
    <div class="qr-hero">
      <div class="qr-ring ${verdict.cls}">
        <svg viewBox="0 0 84 84" width="84" height="84">
          <circle class="ring-track" cx="42" cy="42" r="${r}" stroke-width="7"/>
          <circle class="ring-val" cx="42" cy="42" r="${r}" stroke-width="7" stroke-dasharray="${circ}" stroke-dashoffset="${offset}"/>
        </svg>
        <div class="qr-ring-num"><b>${stats.pct}%</b><span>${stats.score}/${stats.total}</span></div>
      </div>
      <div class="qr-verdict">
        <div class="qr-badge ${verdict.cls}">${esc(verdict.label)}</div>
        <h3>${esc(topicName)}</h3>
        <p>${esc(verdict.desc)}</p>
      </div>
    </div>

    <div class="qr-section">
      <div class="fp-label">Topic Breakdown</div>
      <div class="qr-bars">
        ${stats.breakdown.map((b) => {
          const bp = Math.round((b.right / b.total) * 100);
          const bcls = bp === 100 ? 'ok' : bp >= 50 ? 'warn' : 'bad';
          return `<div class="qr-bar-row">
            <span class="qr-bar-lbl">${esc(b.tag)}</span>
            <div class="qr-track"><i class="${bcls}" style="width:${Math.max(8, bp)}%"></i></div>
            <span class="qr-bar-val ${bcls}">${b.right}/${b.total}</span>
          </div>`;
        }).join('')}
      </div>
    </div>

    ${weakRows.length ? `
      <div class="qr-weak-box">
        <div class="qr-weak-head">${icon('alert')}<span>Focus Next — Weak Areas</span></div>
        <ul>
          ${weakRows.map((w) => `<li><b>${esc(w.tag)}</b>${w.tips[0] ? ` — ${formatRichInline(w.tips[0])}` : ` (${w.total - w.right} missed)`}</li>`).join('')}
        </ul>
      </div>
      <button class="btn btn-sm btn-ghost qr-review-toggle" data-action="quiz-toggle-review">
        ${icon(qm.reviewOpen ? 'chevron' : 'file')}${qm.reviewOpen ? 'Hide' : 'Review'} ${stats.missed.length} missed question${stats.missed.length === 1 ? '' : 's'}
      </button>
      ${qm.reviewOpen ? `
        <div class="qr-review-list">
          ${stats.missed.map((m) => `
            <div class="qr-review-item">
              <div class="qri-top"><span class="chip warn">${esc(m.concept_tag)}</span>${m.source_tag ? `<span class="quiz-src-tag">${esc(m.source_tag)}</span>` : ''}</div>
              <div class="qri-q">${esc(m.question)}</div>
              <div class="qri-ans"><b>Correct:</b> ${esc(m.options[m.correct_index] || '')}</div>
              <div class="qri-exp">${formatRichInline(m.explanation || '')}</div>
            </div>`).join('')}
        </div>` : ''}
    ` : `<div class="qr-perfect">${icon('checkCircle')}Perfect score. No weak areas in this set.</div>`}

    <div class="quiz-foot">
      ${stats.missed.length ? `<button class="btn btn-primary btn-sm" data-action="quiz-retry-missed">${icon('repeat')}Retry ${stats.missed.length} missed</button>` : ''}
      <button class="btn btn-soft btn-sm" data-action="quiz-start" data-refresh="1" ${!state.aiStatus.enabled ? 'disabled' : ''}>${icon('refresh')}New AI quiz</button>
      <button class="btn btn-ghost btn-sm" data-action="close-quiz">Done</button>
    </div>
  </div>`;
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
        <p>${esc(bookShortTitle(v.book_title))} · Book p. ${esc(v.printed_page || v.pdf_page)}</p>
      </div>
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
    fetchLearnUnits(),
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
  if (state.view === 'bank' && (state.bankMode === 'list' || state.selectedChapterKey) && state.selectedId) {
    loadQuestionDetail(state.selectedId);
  }
  if (!state.booting) afterViewChange();
}

document.addEventListener('click', (e) => {
  const pop = $('#taskPop');
  if (state.taskPanelOpen && !e.target.closest('#taskPop') && !e.target.closest('#taskBtn')) {
    state.taskPanelOpen = false;
    pop.classList.remove('open');
  }
  if (state.filterPopOpen && !e.target.closest('#filterPop') && !e.target.closest('#navFilterBtn')) {
    closeFilterPopover();
  }
  if (e.target === $('#libraryOverlay')) {
    closeLibraryModal();
    return;
  }
  if (e.target === $('#lightboxOverlay')) {
    closeLightbox();
    return;
  }
  if (e.target === $('#quizOverlay')) {
    closeQuizModal();
    return;
  }

  const actionEl = e.target.closest('[data-action]');
  if (actionEl) {
    const a = actionEl.dataset.action;
    if (a === 'toggle-rail') { state.railCollapsed = !state.railCollapsed; syncLayoutClasses(); return; }
    if (a === 'toggle-theme') { toggleTheme(); return; }
    if (a === 'toggle-nav-filters') {
      state.filterPopOpen = !state.filterPopOpen;
      if (state.filterPopOpen && state.taskPanelOpen) {
        state.taskPanelOpen = false;
        pop.classList.remove('open');
      }
      renderTopbar();
      return;
    }
    if (a === 'close-nav-filters') {
      closeFilterPopover();
      return;
    }
    if (a === 'remove-filter-chip') {
      const fk = actionEl.dataset.fkey;
      if (fk === 'ch-sort') state.chapterSort = 'yield';
      else if (fk === 'paper') state.bank.paper = 'all';
      else if (fk === 'status') state.bank.status = 'all';
      else if (fk === 'domain') state.bank.domain = 'all';
      else if (fk === 'sort') state.bank.sort = 'paper';
      state.bankLimit = 80;
      state.mobileDetailOpen = false;
      renderView();
      return;
    }
    if (a === 'toggle-tasks') {
      state.taskPanelOpen = !state.taskPanelOpen;
      if (state.taskPanelOpen && state.filterPopOpen) closeFilterPopover();
      pop.classList.toggle('open', state.taskPanelOpen);
      return;
    }
    if (a === 'open-library') {
      state.taskPanelOpen = false;
      pop.classList.remove('open');
      openLibraryModal();
      return;
    }
    if (a === 'close-library') { closeLibraryModal(); return; }
    if (a === 'open-lightbox') { e.stopPropagation(); openLightboxFromAction(actionEl); return; }
    if (a === 'close-lightbox') { closeLightbox(); return; }
    if (a === 'open-quiz') { openQuizModal(Number(actionEl.dataset.qid)); return; }
    if (a === 'close-quiz') { closeQuizModal(); return; }
    if (a === 'quiz-count') { state.quizModal.count = Number(actionEl.dataset.val) === 8 ? 8 : 5; renderQuizModal(); return; }
    if (a === 'quiz-diff') { state.quizModal.difficulty = actionEl.dataset.val || 'mixed'; renderQuizModal(); return; }
    if (a === 'quiz-start') { generateAndStartQuiz(actionEl.dataset.refresh === '1'); return; }
    if (a === 'quiz-pick') {
      const qm = state.quizModal;
      const item = qm.activeQuestions[qm.idx];
      if (!item) return;
      const qKey = item.id || `q${qm.idx + 1}`;
      if (qm.answers[qKey] !== undefined) return;
      qm.answers[qKey] = Number(actionEl.dataset.opt);
      renderQuizModal();
      return;
    }
    if (a === 'quiz-next') {
      const qm = state.quizModal;
      if (qm.idx < qm.activeQuestions.length - 1) {
        qm.idx += 1;
        renderQuizModal();
      } else {
        finalizeQuizAttempt();
      }
      return;
    }
    if (a === 'quiz-toggle-review') { state.quizModal.reviewOpen = !state.quizModal.reviewOpen; renderQuizModal(); return; }
    if (a === 'quiz-retry-missed') {
      const qm = state.quizModal;
      const stats = computeQuizStats(qm.activeQuestions, qm.answers);
      if (stats.missed.length) {
        qm.activeQuestions = stats.missed.map((m) => ({ ...m, picked: undefined }));
        qm.idx = 0;
        qm.answers = {};
        qm.isRetryMissed = true;
        qm.reviewOpen = false;
        qm.phase = 'playing';
        renderQuizModal();
      }
      return;
    }
    if (a === 'mobile-back') { goUp(routeBase(_route)); return; }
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

    if (a === 'bank-mode') {
      const nextMode = actionEl.dataset.mode === 'list' ? 'list' : 'chapters';
      state.bankMode = nextMode;
      state.mobileDetailOpen = false;
      state.bank.search = '';
      if (nextMode === 'chapters') state.selectedChapterKey = null;
      state.bankLimit = 80;
      renderView();
      $('#viewRoot').scrollTop = 0;
      return;
    }
    if (a === 'clear-chapter-filters') {
      state.chapterSearch = '';
      state.chapterSort = 'yield';
      renderView();
      return;
    }
    if (a === 'open-chapter') {
      const key = actionEl.dataset.chkey;
      if (!key) return;
      state.bankMode = 'chapters';
      state.selectedChapterKey = key;
      state.selectedSubtopic = 'all';
      state.bank.search = '';
      state.bankLimit = 80;
      state.mobileDetailOpen = false;
      const qs = getFilteredQuestions();
      state.selectedId = qs[0] ? qs[0].id : null;
      renderView();
      $('#viewRoot').scrollTop = 0;
      if (state.selectedId) loadQuestionDetail(state.selectedId);
      return;
    }
    if (a === 'step-chapter') {
      const key = actionEl.dataset.chkey;
      if (!key) return;
      state.selectedChapterKey = key;
      state.selectedSubtopic = 'all';
      state.bank.search = '';
      state.bankLimit = 80;
      state.mobileDetailOpen = false;
      const qs = getFilteredQuestions();
      state.selectedId = qs[0] ? qs[0].id : null;
      renderView();
      if (state.selectedId) loadQuestionDetail(state.selectedId);
      return;
    }
    if (a === 'load-more-qs') { appendMoreQitems(); return; }
    if (a === 'clear-filters') {
      resetQuestionFilters();
      state.bank.sort = 'paper';
      state.bankLimit = 80;
      state.mobileDetailOpen = false;
      renderView();
      return;
    }
    if (a === 'concept') {
      state.bankMode = 'list';
      state.bank.search = actionEl.dataset.concept || '';
      state.mobileDetailOpen = false;
      renderView();
      return;
    }
    if (a === 'toggle-passage') {
      e.stopPropagation();
      const src = actionEl.closest('.source');
      if (src) src.classList.toggle('open');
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
      state.bankMode = 'list';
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
});

let _searchTimer = null;
document.addEventListener('input', (e) => {
  if (e.target.id === 'bankSearch') {
    state.bank.search = e.target.value;
    state.bankLimit = 80;
    clearTimeout(_searchTimer);
    _searchTimer = setTimeout(() => { refreshBankListOnly(); }, 120);
  }
  if (e.target.id === 'chapterSearch') {
    state.chapterSearch = e.target.value;
    clearTimeout(_searchTimer);
    _searchTimer = setTimeout(() => { refreshChaptersOnly(); }, 100);
  }
  if (e.target.id === 'lookupText') {
    state.lookup.text = e.target.value;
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
  if (e.target.id === 'chapterSortSelect') { state.chapterSort = e.target.value; renderView(); }
  if (e.target.id === 'statusFilter') { state.bank.status = e.target.value; state.bankLimit = 80; state.mobileDetailOpen = false; renderView(); }
  if (e.target.id === 'domainFilter') { state.bank.domain = e.target.value; state.bankLimit = 80; state.mobileDetailOpen = false; renderView(); }
  if (e.target.id === 'sortSelect') { state.bank.sort = e.target.value; state.bankLimit = 80; renderView(); }
  if (e.target.id === 'topicSelect') {
    state.selectedSubtopic = e.target.value;
    rerenderBankList();
  }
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
    if (search.open) { closeSearch(); return; }
    if (state.quizModal && state.quizModal.open) { closeQuizModal(); return; }
    if (state.filterPopOpen) { closeFilterPopover(); return; }
    if (state.lightbox) { closeLightbox(); return; }
    if (state.libraryOpen) { closeLibraryModal(); return; }
    if (state.taskPanelOpen) { state.taskPanelOpen = false; $('#taskPop').classList.remove('open'); return; }
    if (state.dock.open) { closeDock(); return; }
  }
  const overlayOpen = search.open || state.quizModal.open || state.libraryOpen || Boolean(state.lightbox);
  if (e.key === '/' && !typing && !overlayOpen) {
    e.preventDefault();
    openSearch();
    return;
  }
  if (!typing && !e.metaKey && !e.ctrlKey && !e.altKey && state.view === 'bank' && !overlayOpen && (state.bankMode === 'list' || state.selectedChapterKey)) {
    if ((e.key === 'd' || e.key === 'r') && state.selectedId) {
      setMark(Number(state.selectedId), e.key === 'd' ? 'done' : 'revise');
      return;
    }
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
      <h2>Golden Hour</h2>
      <p>Emergency Medicine guide. Enter your study group's passcode.</p>
      <form id="authUnlockForm" class="auth-form">
        <input id="passcodeInput" class="edit-input" type="password" autocomplete="current-password" placeholder="Passcode" aria-label="Passcode" ${state.auth.busy ? 'disabled' : ''} required>
        ${state.auth.error ? `<div class="auth-error">${icon('alert')}<span>${esc(state.auth.error)}</span></div>` : ''}
        <button class="btn btn-primary" type="submit" ${state.auth.busy ? 'disabled' : ''}>${state.auth.busy ? 'Checking…' : 'Unlock'}</button>
      </form>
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
            activeReloaded = true;
            const fresh = await api(`/api/questions/${qid}`);
            state.detailCache[qid] = fresh;
            await refreshQuestionSummary(qid, fresh);
            renderBankDetailOnly(qid);
            refreshBankListOnly();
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
    _route = window.location.hash || '#/';
    window.history.replaceState({ from: '' }, '', _route);
    applyRoute(_route);
    renderView();
    afterViewChange();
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

let _resizeTimer = null;
window.addEventListener('resize', () => {
  if (!state.dock.open) return;
  clearTimeout(_resizeTimer);
  _resizeTimer = setTimeout(() => { renderDock(); }, 140);
});

document.addEventListener('DOMContentLoaded', initApp);
