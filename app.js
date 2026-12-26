/* 给排水学术英语 · 背单词
   Vanilla JS, no build step. Data comes from data/vocab.js (window.VOCAB_DATA). */
(function () {
  'use strict';

  const DATA = window.VOCAB_DATA;
  const app = document.getElementById('app');
  const sheet = document.getElementById('sheet');
  const toastEl = document.getElementById('toast');

  if (!DATA || !Array.isArray(DATA.words) || !DATA.words.length) {
    app.innerHTML = '<main class="fatal"><h1>词库加载失败</h1><p>请确认 data/vocab.js 与 index.html 在同一目录，并刷新页面。</p></main>';
    return;
  }

  const WORDS = DATA.words;
  const META = DATA.meta;
  const BY_ID = new Map(WORDS.map(w => [w.id, w]));
  const STORAGE_KEY = 'academic-english-vocab-v1';
  const DAY = 24 * 60 * 60 * 1000;
  const MIN = 60 * 1000;
  const TABS = new Set(['home', 'library', 'book', 'stats']);
  const KIND_LABEL = { core: '核心词', term: '术语', phrase: '短语' };
  const CHAPTERS = Array.from(new Set(WORDS.map(w => w.chapter))).sort((a, b) => a - b);

  let ui = {
    tab: 'home',
    library: { query: '', kind: 'all', tier: 'all', chapter: 'all' },
    bookTab: 'wrong',
    sheetId: null,
    confirm: null,
    drill: null,
    sheetScroll: 0
  };

  /* ---------- storage ---------- */

  function defaultStore() {
    return {
      version: 2,
      cards: {},
      settings: { speech: true },
      session: null
    };
  }

  function loadStore() {
    const base = defaultStore();
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return base;
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== 'object') return base;
      let session = parsed.session && typeof parsed.session === 'object' ? parsed.session : null;
      // Exam mode no longer has daily sessions: drop an old daily queue.
      if (session && (session.source === 'daily' || session.title === '今日学习')) session = null;
      const settings = { speech: parsed.settings && parsed.settings.speech !== false };
      return {
        version: 2,
        cards: parsed.cards && typeof parsed.cards === 'object' ? parsed.cards : {},
        settings,
        session
      };
    } catch (_) {
      return base;
    }
  }

  function saveStore() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
    } catch (_) { /* private mode / quota: app still works for this session */ }
  }

  let store = loadStore();

  function ensureCard(id) {
    if (!store.cards[id]) {
      store.cards[id] = {
        reps: 0, interval: 0, ease: 2.5, due: 0, lapses: 0,
        seen: 0, correct: 0, wrong: 0, last: 0,
        spellCorrect: 0, spellWrong: 0,
        recogSeen: 0, recogKnown: 0, recogUnknown: 0,
        recogLast: 0, recogLastResult: null, recogNeed: false,
        mistake: false, starred: false, status: 'new', lastRating: null
      };
    }
    return store.cards[id];
  }

  function cardOf(id) {
    return store.cards[id] || null;
  }

  function isSeen(id) {
    const c = cardOf(id);
    return !!(c && c.seen > 0);
  }

  function isDue(id) {
    const c = cardOf(id);
    return !!(c && c.seen > 0 && c.due <= Date.now());
  }

  function isMistake(id) {
    const c = cardOf(id);
    return !!(c && c.mistake);
  }

  function isStarred(id) {
    const c = cardOf(id);
    return !!(c && c.starred);
  }

  function isMastered(id) {
    const c = cardOf(id);
    return !!(c && c.status === 'mastered');
  }

  function isTouched(id) {
    const c = cardOf(id);
    return !!(c && ((c.seen || 0) > 0 || (c.recogSeen || 0) > 0));
  }

  function recogStats() {
    let total = 0, seen = 0, known = 0, need = 0;
    for (const w of WORDS) {
      if (w.tier !== 'recognize') continue;
      total++;
      const c = cardOf(w.id);
      if (!c || !(c.recogSeen > 0)) continue;
      seen++;
      if (c.recogNeed) need++;
      else if (c.recogLastResult === 'known') known++;
    }
    return { total, seen, known, need };
  }

  function mustStats() {
    let total = 0, seen = 0, mastered = 0;
    for (const w of WORDS) {
      if (w.tier !== 'must') continue;
      total++;
      const c = cardOf(w.id);
      if (!c || !(c.seen > 0)) continue;
      seen++;
      if (c.status === 'mastered') mastered++;
    }
    return { total, seen, mastered };
  }

  /* ---------- helpers ---------- */

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, ch => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[ch]));
  }

  function highlight(text, query) {
    const source = String(text || '');
    const q = String(query || '').trim();
    if (!q) return esc(source);
    const idx = source.toLowerCase().indexOf(q.toLowerCase());
    if (idx < 0) return esc(source);
    return esc(source.slice(0, idx)) + '<mark>' + esc(source.slice(idx, idx + q.length)) + '</mark>' + esc(source.slice(idx + q.length));
  }

  function shuffle(list) {
    const arr = list.slice();
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }

  function uniqueBy(list, keyFn) {
    const seen = new Set();
    const out = [];
    for (const item of list) {
      const key = keyFn(item);
      if (!seen.has(key)) { seen.add(key); out.push(item); }
    }
    return out;
  }

  function kindLabel(kind) {
    return KIND_LABEL[kind] || kind;
  }

  function statusLabel(id) {
    const c = cardOf(id);
    if (c && c.seen > 0) {
      return { learning: '学习中', review: '复习中', mastered: '已掌握', new: '未学' }[c.status] || '学习中';
    }
    if (c && c.recogSeen > 0) return c.recogNeed ? '待再认' : '已认识';
    return '未学';
  }

  function formatDays(days) {
    if (days < 1) return '10 分钟';
    if (days === 1) return '1 天';
    if (days < 30) return `${days} 天`;
    return `${Math.round(days / 30)} 个月`;
  }

  function formatDate(ts) {
    if (!ts) return '—';
    const d = new Date(ts);
    return `${d.getMonth() + 1}月${d.getDate()}日`;
  }

  function chapterTitle(ch) {
    const w = WORDS.find(x => x.chapter === Number(ch));
    return w ? w.chapter_title : '';
  }

  function normSpell(value) {
    return String(value || '').toLowerCase().replace(/[^a-z]/g, '');
  }

  function spellingDiffHtml(term, input) {
    const typed = normSpell(input);
    let letterIndex = 0;
    return Array.from(String(term || '')).map(ch => {
      if (!/[A-Za-z]/.test(ch)) {
        return `<span class="spell-ch fixed">${esc(ch)}</span>`;
      }
      const hit = typed[letterIndex] === ch.toLowerCase();
      letterIndex += 1;
      return `<span class="spell-ch ${hit ? 'hit' : 'miss'}">${esc(ch)}</span>`;
    }).join('');
  }

  function spellingStats() {
    let correct = 0, wrong = 0;
    for (const state of Object.values(store.cards)) {
      if (!state) continue;
      correct += Number(state.spellCorrect) || 0;
      wrong += Number(state.spellWrong) || 0;
    }
    const total = correct + wrong;
    return { correct, wrong, total, pct: total ? Math.round((correct / total) * 100) : 0 };
  }

  let toastTimer = null;
  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
  }

  /* ---------- statistics ---------- */

  function counts() {
    let seen = 0, due = 0, mastered = 0, newCount = 0, mistakes = 0, starred = 0;
    const now = Date.now();
    for (const w of WORDS) {
      const c = cardOf(w.id);
      if (!c || ((c.seen || 0) <= 0 && (c.recogSeen || 0) <= 0)) { newCount++; continue; }
      seen++;
      if ((c.seen || 0) > 0 && c.due <= now) due++;
      if (c.status === 'mastered') mastered++;
      if (c.mistake) mistakes++;
      if (c.starred) starred++;
    }
    return { seen, due, mastered, newCount, mistakes, starred, total: WORDS.length };
  }

  function isResumable() {
    const s = store.session;
    return !!(s && !s.finished && Array.isArray(s.queue) && s.index < s.queue.length);
  }

  /* ---------- SRS ---------- */

  function previewInterval(id, rating) {
    const c = cardOf(id);
    const cur = c && c.interval ? c.interval : 0;
    const ease = c && c.ease ? c.ease : 2.5;
    if (rating === 0) return 0;
    if (rating === 1) return cur > 0 ? Math.max(1, Math.round(cur * 1.2)) : 1;
    if (rating === 2) return cur > 0 ? Math.max(1, Math.round(cur * ease)) : 1;
    return cur > 0 ? Math.max(2, Math.round(cur * ease * 1.35)) : 3;
  }

  function scheduleFlashcard(id, rating) {
    const c = ensureCard(id);
    const now = Date.now();
    c.seen = (c.seen || 0) + 1;
    c.last = now;
    c.lastRating = rating;
    c.due = now + (rating === 0 ? 10 * MIN : previewInterval(id, rating) * DAY);
    if (rating === 0) {
      c.lapses = (c.lapses || 0) + 1;
      c.reps = 0;
      c.interval = 0;
      c.status = 'learning';
      c.mistake = true;
    } else if (rating === 1) {
      c.interval = previewInterval(id, 1);
      c.reps = (c.reps || 0) + 1;
      c.ease = Math.max(1.3, (c.ease || 2.5) - 0.15);
      c.status = 'learning';
      c.mistake = true;
    } else if (rating === 2) {
      c.interval = previewInterval(id, 2);
      c.reps = (c.reps || 0) + 1;
      c.status = c.interval >= 14 ? 'mastered' : 'review';
      c.mistake = false;
      c.correct = (c.correct || 0) + 1;
    } else {
      c.interval = previewInterval(id, 3);
      c.reps = (c.reps || 0) + 1;
      c.ease = Math.min(3.2, (c.ease || 2.5) + 0.15);
      c.status = c.interval >= 14 ? 'mastered' : 'review';
      c.mistake = false;
      c.correct = (c.correct || 0) + 1;
    }
    saveStore();
  }

  function scheduleQuiz(id, correct) {
    const c = ensureCard(id);
    const now = Date.now();
    c.seen = (c.seen || 0) + 1;
    c.last = now;
    if (correct) {
      c.correct = (c.correct || 0) + 1;
      c.reps = (c.reps || 0) + 1;
      c.interval = c.interval > 0 ? Math.max(1, Math.round(c.interval * 1.8)) : 1;
      c.due = now + c.interval * DAY;
      c.status = c.interval >= 14 ? 'mastered' : 'review';
      c.mistake = false;
    } else {
      c.wrong = (c.wrong || 0) + 1;
      c.lapses = (c.lapses || 0) + 1;
      c.reps = 0;
      c.interval = 0;
      c.due = now + 10 * MIN;
      c.status = 'learning';
      c.mistake = true;
    }
    saveStore();
  }

  /* ---------- speech ---------- */

  function speak(text) {
    if (!('speechSynthesis' in window)) { toast('此浏览器不支持朗读'); return; }
    if (!store.settings.speech) { toast('朗读已在统计页关闭'); return; }
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(String(text));
      utter.lang = 'en-US';
      utter.rate = 0.88;
      const voices = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
      const voice = voices.find(v => /^en[-_]US/i.test(v.lang) && /Samantha|Alex|Google US English/i.test(v.name))
        || voices.find(v => /^en[-_]US/i.test(v.lang))
        || voices.find(v => /^en/i.test(v.lang));
      if (voice) utter.voice = voice;
      window.speechSynthesis.speak(utter);
    } catch (_) {
      toast('朗读失败');
    }
  }

  /* ---------- session start / end ---------- */

  function makeQuizQuestion(session) {
    const wordId = session.queue[session.index];
    const word = BY_ID.get(wordId);
    const mode = Math.random() < 0.64 ? 'en2zh' : 'zh2en';
    const answerKey = mode === 'en2zh' ? 'meaning_zh' : 'term';
    const correct = word[answerKey];
    const sameSection = WORDS.filter(w => w.id !== word.id && w.section === word.section);
    const sameChapter = WORDS.filter(w => w.id !== word.id && w.chapter === word.chapter);
    const pool = [];
    const seen = new Set([String(correct).toLowerCase()]);
    for (const group of [sameSection, sameChapter, WORDS]) {
      for (const candidate of shuffle(group)) {
        const value = String(candidate[answerKey] || '');
        const key = value.toLowerCase();
        if (!value || seen.has(key)) continue;
        // For 中→英, never offer another term with the same Chinese meaning as a distractor.
        if (mode === 'zh2en' && candidate.meaning_zh === word.meaning_zh) continue;
        seen.add(key);
        pool.push(value);
        if (pool.length >= 3) break;
      }
      if (pool.length >= 3) break;
    }
    const options = shuffle([correct, ...pool]);
    return {
      kind: 'quiz',
      wordId,
      mode,
      promptLabel: mode === 'en2zh' ? '选择正确的中文含义' : '选择对应的英文表达',
      promptText: mode === 'en2zh' ? word.term : word.meaning_zh,
      promptPos: word.pos,
      options,
      correctIndex: options.indexOf(correct),
      answered: false,
      selected: null
    };
  }

  function makeSpellingQuestion(session) {
    return {
      kind: 'spelling',
      wordId: session.queue[session.index],
      input: '',
      hint: 0,
      checked: false,
      correct: false
    };
  }

  function makeFlashcard(session) {
    return {
      kind: 'flashcard',
      wordId: session.queue[session.index],
      revealed: false
    };
  }

  function makeCurrent(session) {
    if (session.type === 'quiz') return makeQuizQuestion(session);
    if (session.type === 'spelling') return makeSpellingQuestion(session);
    if (session.type === 'recognize') {
      return { kind: 'recognize', wordId: session.queue[session.index], revealed: false };
    }
    return makeFlashcard(session);
  }

  function startSession(type, ids, title, source, extra) {
    const cleanIds = ids.filter(id => BY_ID.has(id));
    if (!cleanIds.length) { toast('没有可学习的词卡'); return; }
    let queue = cleanIds.slice();
    if ((type === 'quiz' || type === 'spelling') && !(extra && extra.noLimit)) {
      queue = shuffle(queue).slice(0, 10);
    }
    const session = Object.assign({
      type, title, source,
      queue,
      index: 0,
      correct: 0,
      wrong: 0,
      counts: { again: 0, hard: 0, good: 0, easy: 0 },
      wrongIds: [],
      completedIds: [],
      finished: false,
      startedAt: Date.now(),
      current: null
    }, extra || {});
    session.current = makeCurrent(session);
    store.session = session;
    saveStore();
    ui.tab = 'study';
    if (location.hash !== '#/study') setHash('#/study', true);
    else setHash('#/study', false);
    render();
    window.scrollTo(0, 0);
  }

  function startAllReview(force) {
    if (!force && isResumable()) {
      ui.tab = 'study';
      if (location.hash !== '#/study') setHash('#/study', true);
      render();
      window.scrollTo(0, 0);
      return;
    }
    startSession('flashcard', WORDS.map(w => w.id), '全部复习', 'all');
  }

  function mustIds() {
    return WORDS.filter(w => w.tier === 'must').map(w => w.id);
  }

  function recognizeIds() {
    return WORDS.filter(w => w.tier === 'recognize').map(w => w.id);
  }

  function startMustCard() {
    startSession('flashcard', mustIds(), '必背词 · 卡片背', 'must-card');
  }

  function startMustSpell() {
    startSession('spelling', mustIds(), '必背词 · 默写', 'must-spell', { noLimit: true });
  }

  function startRecognition(ids) {
    const queue = ids && ids.length ? ids : recognizeIds();
    startSession('recognize', queue, '认识词 · 快速认词', 'recognize');
  }

  function startRandom() {
    startSession('flashcard', shuffle(WORDS.map(w => w.id)).slice(0, 20), '随机 20 词', 'random');
  }

  function isSpellable(word) {
    const t = word.term;
    if (t.length < 3 || t.length > 24) return false;
    if (!/^[A-Za-z][A-Za-z\s'\-]+$/.test(t)) return false;
    return t.split(/\s+/).length <= 3;
  }

  function startSpelling() {
    const spellable = uniqueBy(WORDS.filter(isSpellable), w => w.term.toLowerCase());
    // Skip prompts whose Chinese gloss maps to multiple English terms.
    const meaningCounts = new Map();
    for (const word of spellable) {
      const key = word.meaning_zh;
      meaningCounts.set(key, (meaningCounts.get(key) || 0) + 1);
    }
    const pool = spellable.filter(word => meaningCounts.get(word.meaning_zh) === 1);
    const ids = shuffle(pool).slice(0, 10).map(w => w.id);
    startSession('spelling', ids, '拼写挑战', 'spelling');
  }

  function startQuiz() {
    startSession('quiz', shuffle(WORDS.map(w => w.id)).slice(0, 10), '选择测验', 'quiz');
  }

  function startMistakes() {
    const ids = WORDS.filter(w => isMistake(w.id)).map(w => w.id);
    if (!ids.length) { toast('错词本还是空的，先做一轮测验吧'); return; }
    startSession('flashcard', shuffle(ids), '错词复习', 'mistakes');
  }

  function startStarred() {
    const ids = WORDS.filter(w => isStarred(w.id)).map(w => w.id);
    if (!ids.length) { toast('还没有收藏词卡'); return; }
    startSession('flashcard', shuffle(ids), '收藏复习', 'starred');
  }

  function filteredWords() {
    const f = ui.library;
    const q = f.query.trim().toLowerCase();
    return WORDS.filter(w => {
      if (f.kind !== 'all' && w.kind !== f.kind) return false;
      if (f.tier && f.tier !== 'all' && w.tier !== f.tier) return false;
      if (f.chapter !== 'all' && String(w.chapter) !== String(f.chapter)) return false;
      if (!q) return true;
      const haystack = [w.term, w.pos, w.meaning_zh, w.definition_en, w.definition_zh, w.example_en, w.example_zh].join(' ').toLowerCase();
      return haystack.includes(q);
    });
  }

  function startFiltered(type, filter) {
    const f = filter || ui.library;
    const q = String(f.query || '').trim().toLowerCase();
    let pool = WORDS.filter(w => {
      if (f.kind && f.kind !== 'all' && w.kind !== f.kind) return false;
      if (f.tier && f.tier !== 'all' && w.tier !== f.tier) return false;
      if (f.chapter && f.chapter !== 'all' && String(w.chapter) !== String(f.chapter)) return false;
      if (!q) return true;
      const haystack = [w.term, w.meaning_zh, w.definition_en, w.definition_zh, w.example_en, w.example_zh].join(' ').toLowerCase();
      return haystack.includes(q);
    }).map(w => w.id);
    if (!pool.length) { toast('当前筛选下没有词卡'); return; }
    pool = shuffle(pool);
    const title = f.chapter && f.chapter !== 'all' ? `第 ${f.chapter} 章练习` : '筛选词卡练习';
    if (type === 'quiz') startSession('quiz', pool, title + ' · 测验', 'filter', { filter: Object.assign({}, f, { type: 'quiz' }) });
    else if (type === 'spelling') startSession('spelling', pool, title + ' · 拼写', 'filter', { filter: Object.assign({}, f, { type: 'spelling' }) });
    else startSession('flashcard', pool, title, 'filter', { filter: Object.assign({}, f, { type: 'flashcard' }) });
  }

  function startSingle(id) {
    if (!BY_ID.has(id)) return;
    startSession('flashcard', [id], '单卡复习', 'single');
  }

  function startSingleSpelling(id) {
    if (!BY_ID.has(id)) return;
    startSession('spelling', [id], '单卡拼写', 'single-spell');
  }

  function advanceSession() {
    const s = store.session;
    if (!s) return;
    s.index += 1;
    s.current = null;
    if (s.index >= s.queue.length) {
      s.finished = true;
      s.finishedAt = Date.now();
      saveStore();
      render();
      window.scrollTo(0, 0);
      return;
    }
    s.current = makeCurrent(s);
    saveStore();
    render();
    window.scrollTo(0, 0);
  }

  function exitStudy() {
    const s = store.session;
    if (s && s.finished) store.session = null;
    saveStore();
    ui.tab = 'home';
    setHash('#/home', false);
    render();
    window.scrollTo(0, 0);
    if (s && !s.finished) toast('进度已保存，可随时继续');
  }

  function retrySession() {
    const s = store.session;
    if (!s) { startAllReview(true); return; }
    const type = s.type, source = s.source, filter = s.filter || null;
    if (source === 'all' || source === 'daily') startAllReview(true);
    else if (source === 'must-card') startMustCard();
    else if (source === 'must-spell') startMustSpell();
    else if (source === 'recognize') {
      const wrong = (s.wrongIds || []).filter(id => BY_ID.has(id));
      startRecognition(wrong.length ? wrong : undefined);
    }
    else if (source === 'mistakes') startMistakes();
    else if (source === 'starred') startStarred();
    else if (source === 'quiz') startQuiz();
    else if (source === 'spelling') startSpelling();
    else if (source === 'filter' && filter) startFiltered(type, filter);
    else if (source === 'single-spell') startSingleSpelling(s.queue[0]);
    else if (source === 'single') exitStudy();
    else startRandom();
  }

  /* ---------- navigation ---------- */

  function parseTabFromHash() {
    const m = location.hash.match(/^#\/([a-z]+)/);
    if (!m) return 'home';
    if (m[1] === 'study') return 'study';
    return TABS.has(m[1]) ? m[1] : 'home';
  }

  function setHash(hash, push) {
    try {
      if (push) history.pushState(null, '', hash);
      else history.replaceState(null, '', hash);
    } catch (_) {
      // file:// in some browsers disallows history.state writes.
      if (location.hash !== hash) location.hash = hash;
    }
  }

  function goTab(tab) {
    if (!TABS.has(tab)) tab = 'home';
    ui.tab = tab;
    setHash('#/' + tab, false);
    render();
    window.scrollTo(0, 0);
  }

  function openChapter(chapter) {
    ui.library = { query: '', kind: 'all', tier: 'all', chapter: String(chapter), section: 'all' };
    goTab('library');
  }

  window.addEventListener('hashchange', () => {
    const tab = parseTabFromHash();
    if (tab === 'study') {
      if (!store.session) { setHash('#/home', false); ui.tab = 'home'; render(); return; }
      ui.tab = 'study';
    } else {
      ui.tab = tab;
    }
    render();
    window.scrollTo(0, 0);
  });

  /* ---------- icons ---------- */

  const ICONS = {
    home: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true"><path d="M3.5 10.6 12 3.8l8.5 6.8v8.9a1.5 1.5 0 0 1-1.5 1.5h-4.2v-6.1H9.2V21H5a1.5 1.5 0 0 1-1.5-1.5v-8.9Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    library: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true"><path d="M4.5 5.2c2.7-.8 5.2-.5 7.5 1 2.3-1.5 4.8-1.8 7.5-1v13.4c-2.7-.8-5.2-.5-7.5 1-2.3-1.5-4.8-1.8-7.5-1V5.2Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 6.2v13.4" stroke="currentColor" stroke-width="1.8"/></svg>',
    book: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true"><path d="M6.2 4.5h11.6a1.7 1.7 0 0 1 1.7 1.7v12.3a1 1 0 0 1-1.3.9l-4.2-1.4-4.2 1.4a1 1 0 0 1-1.3-.9V6.2a1.7 1.7 0 0 1 1.7-1.7Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M8.7 8.3h6.6M8.7 11.7h4.7" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    stats: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true"><path d="M4.5 19.5V13M9.5 19.5V8.5M14.5 19.5v-9M19.5 19.5V4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    speaker: '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" aria-hidden="true"><path d="M5 9.5v5h3.4l4.3 3.7V5.8L8.4 9.5H5Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M16 9.2c1.5 1.7 1.5 3.9 0 5.6M18.6 6.8c2.8 3 2.8 7.4 0 10.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
    star: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" aria-hidden="true"><path d="m12 3.8 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.8-5.2 2.8 1-5.8L3.5 10l5.9-.9L12 3.8Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
    starFill: '<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true"><path d="m12 3.8 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.8-5.2 2.8 1-5.8L3.5 10l5.9-.9L12 3.8Z"/></svg>',
    check: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" aria-hidden="true"><path d="m5 12.5 4.3 4.3L19 7" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    close: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
    chevron: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" aria-hidden="true"><path d="m9 5.5 6.5 6.5L9 18.5" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>'
  };

  /* ---------- shared HTML ---------- */

  function bottomNav(active) {
    const items = [
      ['home', '今日', ICONS.home],
      ['library', '词库', ICONS.library],
      ['book', '错词本', ICONS.book],
      ['stats', '统计', ICONS.stats]
    ];
    const c = counts();
    return `<nav class="bottom-nav" aria-label="主导航">
      ${items.map(([tab, label, icon]) => `
        <button class="nav-item ${active === tab ? 'active' : ''}" type="button" data-action="tab" data-tab="${tab}" aria-label="${label}">
          <span class="nav-icon">${icon}${tab === 'book' && c.mistakes ? `<i class="nav-dot">${c.mistakes > 99 ? '99+' : c.mistakes}</i>` : ''}</span>
          <span>${label}</span>
        </button>`).join('')}
    </nav>`;
  }

  function chapterStats() {
    return CHAPTERS.map(ch => {
      const all = WORDS.filter(w => w.chapter === ch);
      const learned = all.filter(w => isTouched(w.id)).length;
      const mastered = all.filter(w => isMastered(w.id)).length;
      return { chapter: ch, title: chapterTitle(ch), total: all.length, learned, mastered };
    });
  }

  function wrongWords() {
    return WORDS.filter(w => isMistake(w.id)).sort((a, b) => {
      const ca = cardOf(a.id), cb = cardOf(b.id);
      return ((cb.wrong || 0) - (ca.wrong || 0)) || ((cb.last || 0) - (ca.last || 0));
    });
  }

  function starredWords() {
    return WORDS.filter(w => isStarred(w.id)).sort((a, b) => ((cardOf(b.id).last || 0) - (cardOf(a.id).last || 0)));
  }

  /* ---------- home ---------- */

  function renderHome() {
    const c = counts();
    const ms = mustStats();
    const rs = recogStats();
    const resume = isResumable();
    const pct = c.total ? Math.min(100, Math.round((c.seen / c.total) * 100)) : 0;
    const resumeProgress = resume ? Math.min(store.session.index + 1, store.session.queue.length) : 0;
    const chapters = chapterStats();

    const primary = resume
      ? `<button class="btn primary wide" type="button" data-action="resume-session">
          <span>继续上次复习</span><small>${resumeProgress} / ${store.session.queue.length}</small>
        </button>
        <button class="text-btn center" type="button" data-action="restart-all">重新开始全部复习（${c.total} 张）</button>`
      : `<button class="btn primary wide" type="button" data-action="start-all">
          <span>全部 ${c.total} 张一起过</span><small>不分类 · 按课程顺序</small>
        </button>
        <div class="hero-footnote">推荐先走下方轨道：必背 ${ms.total} 张 / 只认 ${rs.total} 张</div>`;

    const chapterRows = chapters.map(ch => {
      const p = ch.total ? Math.round((ch.learned / ch.total) * 100) : 0;
      return `<button class="chapter-row" type="button" data-action="open-chapter" data-chapter="${ch.chapter}">
        <span class="chapter-num">${ch.chapter}</span>
        <span class="chapter-copy">
          <strong>${esc(ch.title)}</strong>
          <span>${ch.learned} / ${ch.total} 已学 · ${ch.mastered} 已掌握</span>
          <i class="mini-bar"><b style="width:${p}%"></b></i>
        </span>
        <span class="chapter-chev">${ICONS.chevron}</span>
      </button>`;
    }).join('');

    app.innerHTML = `<main class="page home-page">
      <header class="topbar">
        <div>
          <div class="eyebrow">ACADEMIC ENGLISH · WATER</div>
          <h1 class="brand-title">给排水学术英语</h1>
        </div>
        <button class="round-btn" type="button" data-action="shuffle-random" aria-label="随机来一张" title="随机来一张">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none"><path d="M4 7h3.2c4.8 0 4.8 10 9.6 10H20M17 4l3 3-3 3M4 17h3.2c1.2 0 2.1-.6 2.9-1.4M20 14l-3 3 3 3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
      </header>

      <section class="hero-card">
        <div class="hero-top">
          <div>
            <div class="kicker">复习总览</div>
            <div class="hero-count"><span>${c.seen}</span><small>/ ${c.total}</small></div>
            <div class="hero-sub">必背 ${ms.total} 张 · 只认 ${rs.total} 张 · 未学 ${c.newCount} 张</div>
          </div>
          <div class="ring" style="--p:${pct}"><span>${pct}%</span></div>
        </div>
        ${primary}
      </section>

      <section class="track-grid" aria-label="两条复习轨道">
        <div class="track-card must-track">
          <div class="track-head">
            <span class="track-badge must">必背</span>
            <strong>${ms.total} 张</strong>
          </div>
          <p>要会读、会认、会拼、会写：图表标签 + 简答高频 + 核心工艺词。</p>
          <div class="track-progress"><span>已学 ${ms.seen} / ${ms.total}</span><span>已掌握 ${ms.mastered}</span></div>
          <div class="track-actions">
            <button class="btn primary" type="button" data-action="start-must-card">卡片背</button>
            <button class="btn soft" type="button" data-action="start-must-spell">默写</button>
          </div>
        </div>
        <div class="track-card recognize-track">
          <div class="track-head">
            <span class="track-badge recog">只认</span>
            <strong>${rs.total} 张</strong>
          </div>
          <p>只要看到英文能想起中文，不考拼写；用快速认词刷熟。</p>
          <div class="track-progress"><span>已认 ${rs.seen} / ${rs.total}</span><span>待再认 ${rs.need}</span></div>
          <div class="track-actions">
            <button class="btn primary" type="button" data-action="start-recognize">快速认词</button>
          </div>
        </div>
      </section>

      <section class="quick-grid" aria-label="快捷练习">
        <button class="quick-card accent-a" type="button" data-action="start-quiz">
          <span class="quick-glyph">?</span>
          <strong>选择测验</strong><span>10 题 · 英中互选</span>
        </button>
        <button class="quick-card accent-b" type="button" data-action="start-spelling">
          <span class="quick-glyph">Aa</span>
          <strong>拼写挑战</strong><span>听发音 · 写英文</span>
        </button>
        <button class="quick-card accent-c" type="button" data-action="start-mistakes">
          <span class="quick-glyph">!</span>
          <strong>错词复习</strong><span>${c.mistakes ? `${c.mistakes} 张待巩固` : '暂无错词'}</span>
        </button>
        <button class="quick-card accent-d" type="button" data-action="start-random">
          <span class="quick-glyph">∞</span>
          <strong>随机 20 词</strong><span>打乱卡片顺序</span>
        </button>
      </section>

      <section class="block">
        <div class="block-head">
          <h2>章节进度</h2>
          <button class="text-btn" type="button" data-action="tab" data-tab="library">全部词库 →</button>
        </div>
        <div class="chapter-list">${chapterRows}</div>
      </section>

      <section class="note-card">
        <div class="note-kicker">不要平均用力</div>
        <p><strong>必背 ${ms.total} 张</strong>要会拼会写：用「卡片背」过一遍，再用「默写」检查拼写；<strong>只认 ${rs.total} 张</strong>只要看到英文能想起中文，用「快速认词」刷熟即可，不考拼写。</p>
      </section>

      <a class="exam-banner" href="./exam/">
        <span>
          <span class="note-kicker">FINAL EXAM KIT</span>
          <strong>100 分期末模拟卷</strong>
          <span>7 大题型 · 答案与解析 · 考前速记</span>
        </span>
        <span class="exam-arrow">→</span>
      </a>
    </main>${bottomNav('home')}`;
  }

  /* ---------- library ---------- */

  function libraryList() {
    return filteredWords();
  }

  function wordRowHtml(w, opts) {
    const c = cardOf(w.id);
    const starred = !!(c && c.starred);
    const status = statusLabel(w.id);
    const tierBadge = w.tier === 'must'
      ? '<span class="tag must">必背</span>'
      : '<span class="tag recog">只认</span>';
    const badge = c && c.mistake ? '<span class="tag danger">错词</span>' : '';
    const statusCls = c && (c.seen > 0 || c.recogSeen > 0)
      ? (c.seen > 0 && c.status === 'mastered') || (c.seen <= 0 && c.recogSeen > 0 && !c.recogNeed) ? 'done' : 'learning'
      : '';
    return `<article class="word-row" data-action="open-sheet" data-id="${esc(w.id)}">
      <button class="star-btn ${starred ? 'on' : ''}" type="button" data-action="toggle-star" data-id="${esc(w.id)}" aria-label="${starred ? '取消收藏' : '收藏'}">${starred ? ICONS.starFill : ICONS.star}</button>
      <div class="word-main">
        <div class="word-line">
          <span class="word-term">${opts && opts.highlight ? highlight(w.term, opts.highlight) : esc(w.term)}</span>
          <span class="pos">${esc(w.pos)}</span>
          ${tierBadge}
          ${badge}
        </div>
        <div class="word-zh">${opts && opts.highlight ? highlight(w.meaning_zh, opts.highlight) : esc(w.meaning_zh)}</div>
        <div class="word-meta"><span>${esc(w.section)}</span><span>${kindLabel(w.kind)}</span><span class="status-dot ${statusCls}">${status}</span></div>
      </div>
      <span class="row-chev">${ICONS.chevron}</span>
    </article>`;
  }

  function libraryListHtml() {
    const items = libraryList();
    if (!items.length) {
      return `<div class="empty-state"><div class="empty-mark">∅</div><h3>没有匹配的词</h3><p>换一个关键词，或者把筛选条件改成“全部”。</p></div>`;
    }
    return items.map(w => wordRowHtml(w, { highlight: ui.library.query.trim() })).join('');
  }

  function updateLibraryList() {
    const list = document.getElementById('library-list');
    const count = document.getElementById('library-count');
    if (list) list.innerHTML = libraryListHtml();
    if (count) count.textContent = `${libraryList().length} 个结果`;
  }

  function renderLibrary() {
    const f = ui.library;
    const filteredCount = libraryList().length;
    const allChapters = CHAPTERS.map(ch => `<option value="${ch}" ${String(f.chapter) === String(ch) ? 'selected' : ''}>第${ch}章 · ${esc(chapterTitle(ch))}</option>`).join('');
    const kindChips = [['all', '全部'], ['core', '核心词'], ['term', '术语'], ['phrase', '短语']]
      .map(([k, label]) => `<button class="chip ${f.kind === k ? 'active' : ''}" type="button" data-action="set-kind" data-kind="${k}">${label}</button>`).join('');
    const tierChips = [['all', '全部'], ['must', '必须背'], ['recognize', '只要认识']]
      .map(([k, label]) => `<button class="chip tier-chip ${f.tier === k ? 'active' : ''}" type="button" data-action="set-tier" data-tier="${k}">${label}</button>`).join('');
    const hasFilter = f.chapter !== 'all' || f.kind !== 'all' || (f.tier && f.tier !== 'all') || f.query.trim();
    app.innerHTML = `<main class="page library-page">
      <header class="topbar">
        <div>
          <div class="eyebrow">WORD LIBRARY</div>
          <h1 class="page-title">词库</h1>
          <p class="page-sub">${META.total} 张词卡 · 必背 ${META.must} · 只要认识 ${META.recognize}<br>${META.core} 个老师核心词 · ${META.term} 个术语 · ${META.phrase} 条短语</p>
        </div>
      </header>

      <div class="search-box">
        <svg viewBox="0 0 24 24" width="19" height="19" fill="none" aria-hidden="true"><circle cx="10.7" cy="10.7" r="6.1" stroke="currentColor" stroke-width="1.8"/><path d="m15.3 15.3 4.2 4.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        <input id="library-search" type="search" inputmode="search" autocomplete="off" placeholder="搜索英文、中文或例句" value="${esc(f.query)}" aria-label="搜索词库">
        ${f.query ? `<button class="search-clear" type="button" data-action="clear-search" aria-label="清空搜索">×</button>` : ''}
      </div>

      <div class="filter-row">${kindChips}</div>
      <div class="filter-row">${tierChips}</div>
      <div class="filter-row filter-row-select">
        <select id="filter-chapter" aria-label="按章节筛选">
          <option value="all" ${f.chapter === 'all' ? 'selected' : ''}>全部章节</option>
          ${allChapters}
        </select>
        <span id="library-count" class="result-count">${filteredCount} 个结果</span>
      </div>

      ${hasFilter ? `<div class="filter-actions">
        <button class="btn soft small" type="button" data-action="practice-filter" data-type="flashcard">卡片练当前 ${filteredCount} 词</button>
        <button class="btn soft small" type="button" data-action="practice-filter" data-type="quiz">测验当前 10 词</button>
      </div>` : ''}

      <section id="library-list" class="word-list">${libraryListHtml()}</section>
    </main>${bottomNav('library')}`;
  }

  /* ---------- book ---------- */

  function bookListHtml() {
    const items = ui.bookTab === 'wrong' ? wrongWords() : starredWords();
    if (!items.length) {
      const isWrong = ui.bookTab === 'wrong';
      return `<div class="empty-state">
        <div class="empty-mark">${isWrong ? '✓' : '☆'}</div>
        <h3>${isWrong ? '错词本是空的' : '还没有收藏'}</h3>
        <p>${isWrong ? '做一轮选择测验，答错的词会自动收进来。' : '在词库或词卡里点星标，就能把难词留在这里。'}</p>
        <button class="btn soft" type="button" data-action="${isWrong ? 'start-quiz' : 'tab'}" ${isWrong ? '' : 'data-tab="library"'}>${isWrong ? '去做测验' : '去词库看看'}</button>
      </div>`;
    }
    return items.map(w => {
      const c = cardOf(w.id);
      const extra = ui.bookTab === 'wrong'
        ? `<span class="tag danger">错 ${c.wrong || 1} 次</span>`
        : `<span class="tag gold">已收藏</span>`;
      return `<article class="word-row" data-action="open-sheet" data-id="${esc(w.id)}">
        <button class="star-btn ${isStarred(w.id) ? 'on' : ''}" type="button" data-action="toggle-star" data-id="${esc(w.id)}" aria-label="${isStarred(w.id) ? '取消收藏' : '收藏'}">${isStarred(w.id) ? ICONS.starFill : ICONS.star}</button>
        <div class="word-main">
          <div class="word-line"><span class="word-term">${esc(w.term)}</span><span class="pos">${esc(w.pos)}</span>${extra}</div>
          <div class="word-zh">${esc(w.meaning_zh)}</div>
          <div class="word-meta"><span>${esc(w.section)}</span><span>p.${w.page}</span></div>
        </div>
        <span class="row-chev">${ICONS.chevron}</span>
      </article>`;
    }).join('');
  }

  function renderBook() {
    const c = counts();
    const items = ui.bookTab === 'wrong' ? wrongWords() : starredWords();
    app.innerHTML = `<main class="page book-page">
      <header class="topbar">
        <div>
          <div class="eyebrow">REVIEW BOOK</div>
          <h1 class="page-title">错词本</h1>
          <p class="page-sub">答错的词会自动进入这里；在卡片里选“认识 / 熟悉”会把它移出。</p>
        </div>
      </header>

      <div class="segmented" role="tablist">
        <button class="seg-btn ${ui.bookTab === 'wrong' ? 'active' : ''}" type="button" data-action="book-tab" data-tab="wrong">错词 <b>${c.mistakes}</b></button>
        <button class="seg-btn ${ui.bookTab === 'starred' ? 'active' : ''}" type="button" data-action="book-tab" data-tab="starred">收藏 <b>${c.starred}</b></button>
      </div>

      <div class="book-actions">
        <button class="btn primary" type="button" data-action="${ui.bookTab === 'wrong' ? 'start-mistakes' : 'start-starred'}" ${items.length ? '' : 'disabled'}>
          ${ui.bookTab === 'wrong' ? '复习错词' : '复习收藏'} <small>${items.length} 张</small>
        </button>
        ${ui.bookTab === 'wrong' && items.length ? `<button class="btn ghost" type="button" data-action="ask-clear-mistakes">清空</button>` : ''}
      </div>

      <section class="word-list">${bookListHtml()}</section>
    </main>${bottomNav('book')}`;
  }

  /* ---------- stats ---------- */

  function renderStats() {
    const c = counts();
    const ms = mustStats();
    const rs = recogStats();
    const chapters = chapterStats();
    const kinds = ['core', 'term', 'phrase'].map(kind => {
      const all = WORDS.filter(w => w.kind === kind);
      const learned = all.filter(w => isTouched(w.id)).length;
      return { kind, total: all.length, learned };
    });
    const pct = c.total ? Math.round((c.seen / c.total) * 100) : 0;
    const masteredPct = c.total ? Math.round((c.mastered / c.total) * 100) : 0;
    const spell = spellingStats();

    app.innerHTML = `<main class="page stats-page">
      <header class="topbar">
        <div>
          <div class="eyebrow">PROGRESS</div>
          <h1 class="page-title">学习统计</h1>
          <p class="page-sub">进度保存在这台设备的浏览器里。</p>
        </div>
      </header>

      <section class="stat-grid">
        <div class="stat-card"><span>已学</span><strong>${c.seen}<small> / ${c.total}</small></strong><i>${pct}%</i></div>
        <div class="stat-card"><span>已掌握</span><strong>${c.mastered}</strong><i>${masteredPct}%</i></div>
        <div class="stat-card"><span>错词</span><strong>${c.mistakes}</strong><i>当前错词</i></div>
        <div class="stat-card"><span>收藏</span><strong>${c.starred}</strong><i>已标星</i></div>
      </section>

      <section class="block">
        <div class="block-head"><h2>复习轨道</h2><span class="muted">按考试要求分类</span></div>
        <div class="track-stats-grid">
          <button class="track-stat must" type="button" data-action="start-must-card">
            <span class="track-badge must">必背</span>
            <strong>${ms.seen} / ${ms.total}</strong>
            <small>已学 · 已掌握 ${ms.mastered} 张<br>要会读、会认、会拼、会写</small>
            <em>卡片背 →</em>
          </button>
          <button class="track-stat recog" type="button" data-action="start-recognize">
            <span class="track-badge recog">只认</span>
            <strong>${rs.seen} / ${rs.total}</strong>
            <small>已认 · 待再认 ${rs.need} 张<br>看到英文能想起中文即可</small>
            <em>快速认词 →</em>
          </button>
        </div>
      </section>

      <section class="block">
        <div class="block-head"><h2>拼写练习</h2><span class="muted">${spell.total ? `${spell.total} 次` : '还没有记录'}</span></div>
        <div class="spell-progress-card">
          <div class="spell-progress-nums">
            <div><span>拼对</span><strong>${spell.correct}</strong></div>
            <div><span>拼错</span><strong>${spell.wrong}</strong></div>
            <div><span>正确率</span><strong>${spell.total ? `${spell.pct}%` : '—'}</strong></div>
          </div>
          <i class="bar"><b style="width:${spell.pct}%"></b></i>
          <button class="btn soft small" type="button" data-action="start-spelling">开始拼写挑战</button>
        </div>
      </section>

      <section class="block">
        <div class="block-head"><h2>词卡构成</h2><span class="muted">${META.total} 张</span></div>
        <div class="kind-stat-list">
          ${kinds.map(k => {
            const p = k.total ? Math.round((k.learned / k.total) * 100) : 0;
            return `<div class="kind-stat">
              <div class="kind-stat-head"><strong>${kindLabel(k.kind)}</strong><span>${k.learned} / ${k.total}</span></div>
              <i class="bar"><b style="width:${p}%"></b></i>
            </div>`;
          }).join('')}
        </div>
      </section>

      <section class="block">
        <div class="block-head"><h2>章节进度</h2></div>
        <div class="chapter-bars">
          ${chapters.map(ch => {
            const p = ch.total ? Math.round((ch.learned / ch.total) * 100) : 0;
            return `<button class="chapter-bar-row" type="button" data-action="open-chapter" data-chapter="${ch.chapter}">
              <span class="chapter-bar-name">${ch.chapter}. ${esc(ch.title)}</span>
              <span class="chapter-bar-num">${ch.learned}/${ch.total}</span>
              <i class="bar"><b style="width:${p}%"></b></i>
            </button>`;
          }).join('')}
        </div>
      </section>

      <section class="block settings-block">
        <div class="block-head"><h2>学习设置</h2></div>
        <div class="setting-row">
          <div><strong>自动朗读</strong><span>点击单词旁的喇叭，用 iOS 英文语音朗读</span></div>
          <button class="switch ${store.settings.speech ? 'on' : ''}" type="button" role="switch" aria-checked="${store.settings.speech ? 'true' : 'false'}" data-action="toggle-speech"><i></i></button>
        </div>
        <div class="setting-row danger-row">
          <div><strong>重置学习进度</strong><span>清除已学、错词、收藏和未完成的复习轮次</span></div>
          <button class="btn ghost small" type="button" data-action="ask-reset">重置</button>
        </div>
      </section>

      <section class="source-card">
        <div class="note-kicker">词库来源</div>
        <p><strong>Acadamic english lessons.pdf</strong> · 366 页课件<br>${META.core} 个 New Words and Expressions 核心词 + ${META.term} 个课件术语 + ${META.phrase} 条学术短语，全部保留 PDF 页码来源。</p>
      </section>
    </main>${bottomNav('stats')}`;
  }

  /* ---------- study ---------- */

  function studyTop(s) {
    const total = s.queue.length;
    const current = Math.min(s.index + 1, total);
    const pct = total ? Math.round((s.index / total) * 100) : 0;
    return `<header class="study-top">
      <button class="icon-btn" type="button" data-action="exit-study" aria-label="保存并退出">
        <svg viewBox="0 0 24 24" width="21" height="21" fill="none"><path d="m14.5 5.5-6.5 6.5 6.5 6.5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </button>
      <div class="study-heading"><strong>${esc(s.title)}</strong><span>${s.finished ? '本轮完成' : `${current} / ${total}`}</span></div>
      <button class="icon-btn" type="button" data-action="exit-study" aria-label="保存并退出">${ICONS.close}</button>
    </header>
    <div class="study-progress"><i style="width:${s.finished ? 100 : pct}%"></i></div>`;
  }

  function flashcardHtml(s) {
    const w = BY_ID.get(s.current.wordId);
    const revealed = s.current.revealed;
    const c = cardOf(w.id);
    const source = w.kind === 'core' ? 'New Words' : kindLabel(w.kind);
    const defHtml = w.definition_en || w.definition_zh ? `
      <div class="detail-block">
        <div class="detail-label">英文释义</div>
        ${w.definition_en ? `<p class="en-def">${esc(w.definition_en)}</p>` : ''}
        ${w.definition_zh ? `<p class="zh-def">${esc(w.definition_zh)}</p>` : ''}
      </div>` : '';
    const exHtml = w.example_en || w.example_zh ? `
      <div class="example-box">
        <div class="detail-label">例句</div>
        ${w.example_en ? `<p class="example-en">${esc(w.example_en)}</p>` : ''}
        ${w.example_zh ? `<p class="example-zh">${esc(w.example_zh)}</p>` : ''}
      </div>` : '';
    const ratingCards = [
      [0, '不认识', 'again', '10 分钟'],
      [1, '模糊', 'hard', formatDays(previewInterval(w.id, 1))],
      [2, '认识', 'good', formatDays(previewInterval(w.id, 2))],
      [3, '熟悉', 'easy', formatDays(previewInterval(w.id, 3))]
    ].map(([rating, label, cls, interval]) => `
      <button class="rate-btn ${cls}" type="button" data-action="rate" data-rating="${rating}">
        <b>${label}</b><span>${interval}</span>
      </button>`).join('');

    return `<section class="study-body flash-study">
      <div class="study-meta">
        <span class="pill">${esc(w.section)} · ${esc(w.section_title)}</span>
        <span class="pill ghost">${esc(source)}</span>
      </div>

      <article class="flashcard ${revealed ? 'revealed' : ''}" ${revealed ? '' : 'data-action="reveal-card" role="button" tabindex="0" aria-label="显示答案"'}>
        <div class="flash-head">
          <div>
            <h1 class="flash-term">${esc(w.term)}</h1>
            <div class="flash-pos">${esc(w.pos)}</div>
          </div>
          <button class="speak-btn" type="button" data-action="speak" data-text="${esc(w.term)}" aria-label="朗读 ${esc(w.term)}">${ICONS.speaker}</button>
        </div>

        ${revealed ? `
          <div class="flash-back">
            <div class="flash-meaning">${esc(w.meaning_zh)}</div>
            ${defHtml}
            ${exHtml}
            <button class="btn soft small spell-card-btn" type="button" data-action="spell-word" data-id="${esc(w.id)}">拼写这张</button>
            <div class="flash-foot">
              <span>PDF p.${w.page}</span>
              ${c && c.seen ? `<span>复习间隔 ${formatDays(c.interval || 0)}</span>` : '<span>第一次学习</span>'}
            </div>
          </div>` : `
          <div class="flash-prompt">
            <span class="prompt-orb">?</span>
            <strong>想一想它的中文意思</strong>
            <span>点卡片或下方按钮显示答案</span>
          </div>`}
      </article>

      ${revealed
        ? `<div class="rating-grid">${ratingCards}</div>`
        : `<button class="btn primary wide reveal-btn" type="button" data-action="reveal-card">显示答案 <span>空格</span></button>`}
    </section>`;
  }

  function quizHtml(s) {
    const q = s.current;
    const w = BY_ID.get(q.wordId);
    const options = q.options.map((opt, idx) => {
      let cls = '';
      if (q.answered) {
        if (idx === q.correctIndex) cls = 'correct';
        else if (idx === q.selected) cls = 'wrong';
        else cls = 'dim';
      }
      const mark = q.answered && idx === q.correctIndex ? ICONS.check : '';
      return `<button class="option-btn ${cls}" type="button" data-action="quiz-answer" data-index="${idx}" ${q.answered ? 'disabled' : ''}>
        <span class="option-letter">${String.fromCharCode(65 + idx)}</span>
        <span class="option-text">${esc(opt)}</span>
        ${mark}
      </button>`;
    }).join('');

    const feedback = q.answered ? `
      <div class="feedback ${q.selected === q.correctIndex ? 'ok' : 'bad'}">
        <div class="feedback-title">${q.selected === q.correctIndex ? '回答正确' : `正确答案：${esc(q.options[q.correctIndex])}`}</div>
        <div class="feedback-word"><strong>${esc(w.term)}</strong> <span>${esc(w.pos)}</span> · ${esc(w.meaning_zh)}</div>
        ${w.example_en ? `<p class="feedback-ex">${esc(w.example_en)}</p>` : ''}
        ${w.example_zh ? `<p class="feedback-ex zh">${esc(w.example_zh)}</p>` : ''}
        <button class="btn primary wide" type="button" data-action="next-question">${s.index + 1 >= s.queue.length ? '查看结果' : '下一题'} ${ICONS.chevron}</button>
      </div>` : '';

    return `<section class="study-body quiz-study">
      <div class="study-meta">
        <span class="pill">${esc(w.section)} · ${esc(w.section_title)}</span>
        <span class="pill ghost">${q.mode === 'en2zh' ? '英 → 中' : '中 → 英'}</span>
      </div>
      <div class="question-card">
        <div class="question-label">${esc(q.promptLabel)}</div>
        <div class="question-word">${esc(q.promptText)}</div>
        ${q.mode === 'en2zh' ? `<div class="question-pos">${esc(q.promptPos)}</div>` : ''}
        <div class="question-actions">
          <button class="speak-btn small" type="button" data-action="speak" data-text="${esc(w.term)}" aria-label="朗读">${ICONS.speaker}</button>
          <span>PDF p.${w.page}</span>
        </div>
      </div>
      <div class="options-grid">${options}</div>
      ${feedback}
    </section>`;
  }

  function spellingHtml(s) {
    const q = s.current;
    const w = BY_ID.get(q.wordId);
    const chars = w.term.replace(/[^A-Za-z]/g, '').length;
    const hint = q.hint > 0 ? w.term.slice(0, q.hint) + '·'.repeat(Math.max(0, w.term.length - q.hint)) : '';
    const feedback = q.checked ? `
      <div class="feedback ${q.correct ? 'ok' : 'bad'}">
        <div class="feedback-title">${q.correct ? '拼写正确' : '差一点，逐字母核对一下'}</div>
        <div class="spell-diff-wrap">
          <div class="detail-label">正确拼写 · 绿色为拼对的字母</div>
          <div class="spell-diff">${spellingDiffHtml(w.term, q.input)}</div>
        </div>
        <div class="spell-answer">${esc(w.term)} <button class="speak-btn small" type="button" data-action="speak" data-text="${esc(w.term)}" aria-label="朗读">${ICONS.speaker}</button></div>
        <div class="feedback-word">${esc(w.meaning_zh)} · ${esc(w.pos)}</div>
        ${w.definition_en ? `<p class="feedback-ex">${esc(w.definition_en)}</p>` : ''}
        ${w.example_en ? `<p class="feedback-ex">${esc(w.example_en)}</p>` : ''}
        <button class="btn primary wide" type="button" data-action="next-question">${s.index + 1 >= s.queue.length ? '查看结果' : '下一题'} ${ICONS.chevron}</button>
      </div>` : '';

    return `<section class="study-body spelling-study">
      <div class="study-meta">
        <span class="pill">${esc(w.section)} · ${esc(w.section_title)}</span>
        <span class="pill ghost">听发音 · 写英文</span>
      </div>
      <div class="question-card spelling-prompt">
        <div class="question-label">听发音 · 看中文 · 写英文</div>
        <div class="question-word zh-word">${esc(w.meaning_zh)}</div>
        <div class="question-pos">${esc(w.pos)}${w.definition_en ? ` · ${esc(w.definition_en)}` : ''}</div>
        <div class="pronounce-row">
          <button class="btn soft small pronounce-btn" type="button" data-action="speak" data-text="${esc(w.term)}">${ICONS.speaker}<span>点我听英文发音</span></button>
          <span class="pronounce-tip">先听再拼，记得更牢</span>
        </div>
        ${hint ? `<div class="hint-line">首字母提示：<b>${esc(hint)}</b> · 共 ${chars} 个字母</div>` : ''}
      </div>
      <div class="spell-input-row">
        <input id="spell-input" class="spell-input" type="text" inputmode="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="done" placeholder="输入英文…" value="${esc(q.input || '')}" ${q.checked ? 'disabled' : ''} aria-label="输入英文拼写">
        <button class="btn soft small hint-btn" type="button" data-action="spell-hint" ${q.checked || q.hint >= 2 ? 'disabled' : ''}>提示</button>
      </div>
      ${!q.checked ? `<div class="spell-actions">
        <button class="btn primary wide" type="button" data-action="spell-check">检查</button>
        <button class="text-btn" type="button" data-action="spell-skip">不会，直接看答案</button>
      </div>` : feedback}
    </section>`;
  }

  function recognitionHtml(s) {
    const w = BY_ID.get(s.current.wordId);
    const revealed = s.current.revealed;
    return `<section class="study-body recognize-study">
      <div class="study-meta">
        <span class="pill">${esc(w.section)} · ${esc(w.section_title)}</span>
        <span class="pill ghost">只要认识 · 不考拼写</span>
      </div>

      <article class="flashcard recognize-card ${revealed ? 'revealed' : ''}" ${revealed ? '' : 'data-action="recognize-reveal" role="button" tabindex="0" aria-label="看中文意思"'}>
        <div class="flash-head">
          <div>
            <h1 class="flash-term">${esc(w.term)}</h1>
            <div class="flash-pos">${esc(w.pos)}</div>
          </div>
          <button class="speak-btn" type="button" data-action="speak" data-text="${esc(w.term)}" aria-label="朗读 ${esc(w.term)}">${ICONS.speaker}</button>
        </div>

        ${revealed ? `
          <div class="flash-back">
            <div class="flash-meaning">${esc(w.meaning_zh)}</div>
            ${w.definition_en || w.definition_zh ? `<div class="detail-block">
              <div class="detail-label">英文释义</div>
              ${w.definition_en ? `<p class="en-def">${esc(w.definition_en)}</p>` : ''}
              ${w.definition_zh ? `<p class="zh-def">${esc(w.definition_zh)}</p>` : ''}
            </div>` : ''}
            <div class="flash-foot">
              <span>PDF p.${w.page}</span>
              <span>认识词 · 只需看到懂中文</span>
            </div>
          </div>` : `
          <div class="flash-prompt">
            <span class="prompt-orb">?</span>
            <strong>看到这个词，能想起它的中文吗？</strong>
            <span>只需认识，不考拼写</span>
          </div>`}
      </article>

      ${revealed
        ? `<div class="recog-actions">
            <button class="btn ghost" type="button" data-action="recognize-rate" data-result="unknown">还是不认识</button>
            <button class="btn primary" type="button" data-action="recognize-rate" data-result="known">认识了</button>
          </div>`
        : `<button class="btn primary wide reveal-btn" type="button" data-action="recognize-reveal">看中文意思 <span>空格</span></button>`}
    </section>`;
  }

  function resultHtml(s) {
    const total = s.queue.length;
    const scorePct = total ? Math.round((s.correct / total) * 100) : 0;
    const isRecog = s.type === 'recognize';
    const isObjective = s.type === 'quiz' || s.type === 'spelling';
    const wrongList = (s.wrongIds || []).map(id => BY_ID.get(id)).filter(Boolean).slice(0, 8);
    const again = s.counts.again || 0, hard = s.counts.hard || 0, good = s.counts.good || 0, easy = s.counts.easy || 0;
    const body = isRecog ? `
      <div class="result-score"><strong>${s.correct}</strong><span>/ ${total}</span></div>
      <div class="result-pct">认识 ${s.correct} 张 · 仍需再认 ${s.wrong} 张</div>
      ${wrongList.length ? `<div class="result-wrong">
        <div class="detail-label">这些词还需要再认</div>
        ${wrongList.map(w => `<button class="result-wrong-row" type="button" data-action="open-sheet" data-id="${esc(w.id)}">
          <span><strong>${esc(w.term)}</strong><small>${esc(w.meaning_zh)}</small></span>${ICONS.chevron}
        </button>`).join('')}
      </div>` : `<div class="perfect-note">全部认识，这一轮完成。</div>`}
    ` : isObjective ? `
      <div class="result-score"><strong>${s.correct}</strong><span>/ ${total}</span></div>
      <div class="result-pct">正确率 ${scorePct}%</div>
      ${wrongList.length ? `<div class="result-wrong">
        <div class="detail-label">这一轮需要再看一眼</div>
        ${wrongList.map(w => `<button class="result-wrong-row" type="button" data-action="open-sheet" data-id="${esc(w.id)}">
          <span><strong>${esc(w.term)}</strong><small>${esc(w.meaning_zh)}</small></span>${ICONS.chevron}
        </button>`).join('')}
      </div>` : `<div class="perfect-note">全部正确，状态很好。</div>`}
    ` : `
      <div class="result-score small"><strong>${total}</strong><span>张</span></div>
      <div class="result-pct">${s.title} · 已完成</div>
      <div class="rating-summary">
        <div class="rating-sum anyway"><b>${again}</b><span>不认识</span></div>
        <div class="rating-sum hard"><b>${hard}</b><span>模糊</span></div>
        <div class="rating-sum good"><b>${good}</b><span>认识</span></div>
        <div class="rating-sum easy"><b>${easy}</b><span>熟悉</span></div>
      </div>`;

    return `<section class="study-body result-study">
      <div class="result-mark">${ICONS.check}</div>
      <h2 class="result-title">${isRecog ? '认词完成' : isObjective ? '测验完成' : '本轮学习完成'}</h2>
      ${body}
      <div class="result-actions">
        <button class="btn primary wide" type="button" data-action="retry-session">${isRecog ? '再认一遍' : '再来一轮'}</button>
        <button class="btn soft wide" type="button" data-action="exit-study">返回首页</button>
      </div>
    </section>`;
  }

  function renderStudy() {
    const s = store.session;
    if (!s || !Array.isArray(s.queue) || !s.queue.length) {
      setHash('#/home', false);
      ui.tab = 'home';
      render();
      return;
    }
    if (!s.finished) {
      let changed = false;
      if (!s.current) { s.current = makeCurrent(s); changed = true; }
      if (!s.current || !BY_ID.has(s.current.wordId)) {
        s.index += 1;
        if (s.index >= s.queue.length) { s.finished = true; s.current = null; }
        else s.current = makeCurrent(s);
        changed = true;
      }
      if (changed) saveStore();
    }
    let body;
    if (s.finished) body = resultHtml(s);
    else if (s.current.kind === 'quiz') body = quizHtml(s);
    else if (s.current.kind === 'spelling') body = spellingHtml(s);
    else if (s.current.kind === 'recognize') body = recognitionHtml(s);
    else body = flashcardHtml(s);
    app.innerHTML = `<main class="study-shell">${studyTop(s)}${body}</main>`;
  }

  /* ---------- actions ---------- */

  function revealCard() {
    const s = store.session;
    if (!s || s.finished || !s.current || s.current.kind !== 'flashcard' || s.current.revealed) return;
    s.current.revealed = true;
    saveStore();
    render();
  }

  function rateCard(rating) {
    const s = store.session;
    if (!s || s.finished || !s.current || s.current.kind !== 'flashcard' || !s.current.revealed) return;
    const r = Number(rating);
    if (![0, 1, 2, 3].includes(r)) return;
    const id = s.current.wordId;
    const labels = ['again', 'hard', 'good', 'easy'];
    s.counts[labels[r]] = (s.counts[labels[r]] || 0) + 1;
    s.completedIds.push(id);
    scheduleFlashcard(id, r);
    advanceSession();
  }

  function recognizeReveal() {
    const s = store.session;
    if (!s || s.finished || !s.current || s.current.kind !== 'recognize' || s.current.revealed) return;
    s.current.revealed = true;
    saveStore();
    render();
  }

  function recognizeRate(result) {
    const s = store.session;
    if (!s || s.finished || !s.current || s.current.kind !== 'recognize') return;
    if (!s.current.revealed || s.current.result) return;
    if (result !== 'known' && result !== 'unknown') return;
    const id = s.current.wordId;
    const c = ensureCard(id);
    const now = Date.now();
    c.recogSeen = (c.recogSeen || 0) + 1;
    c.recogLast = now;
    c.recogLastResult = result;
    if (result === 'known') {
      c.recogKnown = (c.recogKnown || 0) + 1;
      c.recogNeed = false;
      s.correct += 1;
    } else {
      c.recogUnknown = (c.recogUnknown || 0) + 1;
      c.recogNeed = true;
      s.wrong += 1;
      if (!s.wrongIds.includes(id)) s.wrongIds.push(id);
    }
    s.completedIds.push(id);
    saveStore();
    advanceSession();
  }

  function answerQuiz(index) {
    const s = store.session;
    if (!s || s.finished || !s.current || s.current.kind !== 'quiz' || s.current.answered) return;
    const q = s.current;
    const selected = Number(index);
    if (selected < 0 || selected >= q.options.length) return;
    q.answered = true;
    q.selected = selected;
    const correct = selected === q.correctIndex;
    if (correct) s.correct += 1;
    else {
      s.wrong += 1;
      if (!s.wrongIds.includes(q.wordId)) s.wrongIds.push(q.wordId);
    }
    s.completedIds.push(q.wordId);
    scheduleQuiz(q.wordId, correct);
    saveStore();
    render();
  }

  function checkSpelling(forceWrong) {
    const s = store.session;
    if (!s || s.finished || !s.current || s.current.kind !== 'spelling' || s.current.checked) return;
    const q = s.current;
    const w = BY_ID.get(q.wordId);
    const correct = !forceWrong && normSpell(q.input) && normSpell(q.input) === normSpell(w.term);
    q.checked = true;
    q.correct = !!correct;
    if (correct) s.correct += 1;
    else {
      s.wrong += 1;
      if (!s.wrongIds.includes(q.wordId)) s.wrongIds.push(q.wordId);
    }
    s.completedIds.push(q.wordId);
    const c = ensureCard(q.wordId);
    if (correct) c.spellCorrect = (c.spellCorrect || 0) + 1;
    else c.spellWrong = (c.spellWrong || 0) + 1;
    scheduleQuiz(q.wordId, !!correct);
    saveStore();
    render();
  }

  function drillCheck(forceWrong) {
    const d = ui.drill;
    if (!d || d.checked) return;
    const w = BY_ID.get(d.wordId);
    if (!w) return;
    const correct = !forceWrong && normSpell(d.input) && normSpell(d.input) === normSpell(w.term);
    d.checked = true;
    d.correct = !!correct;
    const c = ensureCard(w.id);
    if (correct) c.spellCorrect = (c.spellCorrect || 0) + 1;
    else c.spellWrong = (c.spellWrong || 0) + 1;
    scheduleQuiz(w.id, !!correct);
    renderSheet();
  }

  function nextQuestion() {
    const s = store.session;
    if (!s || s.finished || !s.current) return;
    const q = s.current;
    if (q.kind === 'quiz' && !q.answered) return;
    if (q.kind === 'spelling' && !q.checked) return;
    advanceSession();
  }

  function toggleStar(id) {
    if (!BY_ID.has(id)) return;
    const c = ensureCard(id);
    c.starred = !c.starred;
    saveStore();
    if (ui.sheetId === id) renderSheet();
    if (ui.tab !== 'study') render();
    toast(c.starred ? '已收藏' : '已取消收藏');
  }

  function toggleSpeech() {
    store.settings.speech = !store.settings.speech;
    saveStore();
    render();
    toast(store.settings.speech ? '已开启自动朗读' : '已关闭自动朗读');
  }

  /* ---------- sheet ---------- */

  function openSheet(id) {
    if (!BY_ID.has(id)) return;
    ui.sheetId = id;
    ui.confirm = null;
    ui.drill = null;
    ui.sheetScroll = 0;
    renderSheet();
    document.body.classList.add('sheet-open');
    syncChrome();
  }

  function openSpellDrill(id) {
    if (!BY_ID.has(id)) return;
    ui.sheetId = null;
    ui.confirm = null;
    ui.drill = { wordId: id, input: '', hint: 0, checked: false, correct: false };
    renderSheet();
    document.body.classList.add('sheet-open');
    syncChrome();
  }

  function closeSheet(refresh) {
    const had = !!ui.sheetId || !!ui.confirm || !!ui.drill;
    ui.sheetId = null;
    ui.confirm = null;
    ui.drill = null;
    sheet.hidden = true;
    sheet.innerHTML = '';
    document.body.classList.remove('sheet-open');
    syncChrome();
    if (refresh && had) render();
  }

  function openConfirm(title, message, confirmLabel, confirmAction) {
    ui.sheetId = null;
    ui.drill = null;
    ui.confirm = { title, message, confirmLabel, confirmAction };
    renderSheet();
    document.body.classList.add('sheet-open');
    syncChrome();
  }

  function spellDrillHtml(d) {
    const w = BY_ID.get(d.wordId);
    const chars = w.term.replace(/[^A-Za-z]/g, '').length;
    const hint = d.hint > 0 ? w.term.slice(0, d.hint) + '·'.repeat(Math.max(0, w.term.length - d.hint)) : '';
    const body = d.checked ? `
      <div class="feedback ${d.correct ? 'ok' : 'bad'}">
        <div class="feedback-title">${d.correct ? '拼写正确' : '差一点，逐字母核对一下'}</div>
        <div class="spell-diff-wrap">
          <div class="detail-label">正确拼写 · 绿色为拼对的字母</div>
          <div class="spell-diff">${spellingDiffHtml(w.term, d.input)}</div>
        </div>
        <div class="spell-answer">${esc(w.term)} <button class="speak-btn small" type="button" data-action="speak" data-text="${esc(w.term)}" aria-label="朗读">${ICONS.speaker}</button></div>
        ${w.definition_en ? `<p class="feedback-ex">${esc(w.definition_en)}</p>` : ''}
        ${w.example_en ? `<p class="feedback-ex">${esc(w.example_en)}</p>` : ''}
        <div class="drill-result-actions">
          <button class="btn soft" type="button" data-action="drill-again">再拼一次</button>
          <button class="btn primary" type="button" data-action="close-sheet">完成</button>
        </div>
      </div>` : `
      <div class="spell-input-row">
        <input id="drill-input" class="spell-input" type="text" inputmode="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="done" placeholder="输入英文…" value="${esc(d.input || '')}" aria-label="输入英文拼写">
        <button class="btn soft small hint-btn" type="button" data-action="drill-hint" ${d.hint >= 2 ? 'disabled' : ''}>提示</button>
      </div>
      ${hint ? `<div class="hint-line">首字母提示：<b>${esc(hint)}</b> · 共 ${chars} 个字母</div>` : ''}
      <div class="spell-actions">
        <button class="btn primary wide" type="button" data-action="drill-check">检查</button>
        <button class="text-btn" type="button" data-action="drill-skip">不会，直接看答案</button>
      </div>`;

    return `<div class="sheet-backdrop" data-action="close-sheet"></div>
      <section class="sheet-panel drill-panel" role="document">
        <div class="sheet-grip"></div>
        <header class="sheet-head">
          <div>
            <div class="eyebrow">SPELLING DRILL</div>
            <h2 class="drill-title">拼写这张</h2>
            <div class="sheet-pos">听发音 · 看中文 · 写英文</div>
          </div>
          <button class="icon-btn" type="button" data-action="close-sheet" aria-label="关闭">${ICONS.close}</button>
        </header>
        <div class="sheet-scroll drill-scroll">
          <div class="drill-meaning">${esc(w.meaning_zh)}</div>
          <div class="drill-pos">${esc(w.pos)}${w.definition_en ? ` · ${esc(w.definition_en)}` : ''}</div>
          <div class="pronounce-row">
            <button class="btn soft small pronounce-btn" type="button" data-action="speak" data-text="${esc(w.term)}">${ICONS.speaker}<span>点我听英文发音</span></button>
            <span class="pronounce-tip">先听再拼，记得更牢</span>
          </div>
          ${body}
        </div>
      </section>`;
  }

  function renderSheet() {
    if (ui.drill) {
      const w = BY_ID.get(ui.drill.wordId);
      if (!w) { closeSheet(false); return; }
      sheet.hidden = false;
      sheet.innerHTML = spellDrillHtml(ui.drill);
      return;
    }
    if (ui.confirm) {
      const c = ui.confirm;
      sheet.hidden = false;
      sheet.innerHTML = `<div class="sheet-backdrop" data-action="close-sheet"></div>
        <section class="sheet-panel confirm-panel" role="document">
          <div class="sheet-grip"></div>
          <h2>${esc(c.title)}</h2>
          <p>${esc(c.message)}</p>
          <div class="confirm-actions">
            <button class="btn soft" type="button" data-action="close-sheet">取消</button>
            <button class="btn danger" type="button" data-action="confirm-yes">${esc(c.confirmLabel)}</button>
          </div>
        </section>`;
      return;
    }
    const id = ui.sheetId;
    const w = BY_ID.get(id);
    if (!w) { closeSheet(false); return; }
    const c = cardOf(id);
    const starred = !!(c && c.starred);
    sheet.hidden = false;
    sheet.innerHTML = `<div class="sheet-backdrop" data-action="close-sheet"></div>
      <section class="sheet-panel" role="document">
        <div class="sheet-grip"></div>
        <header class="sheet-head">
          <div>
            <div class="sheet-term-row">
              <h2>${esc(w.term)}</h2>
              <button class="speak-btn small" type="button" data-action="speak" data-text="${esc(w.term)}" aria-label="朗读">${ICONS.speaker}</button>
            </div>
            <div class="sheet-pos">${esc(w.pos)} · <span class="tag">${kindLabel(w.kind)}</span></div>
          </div>
          <button class="icon-btn" type="button" data-action="close-sheet" aria-label="关闭">${ICONS.close}</button>
        </header>
        <div class="sheet-scroll">
          <div class="sheet-meaning">${esc(w.meaning_zh)}</div>
          ${w.definition_en || w.definition_zh ? `<div class="detail-block">
            <div class="detail-label">英文释义</div>
            ${w.definition_en ? `<p class="en-def">${esc(w.definition_en)}</p>` : ''}
            ${w.definition_zh ? `<p class="zh-def">${esc(w.definition_zh)}</p>` : ''}
          </div>` : ''}
          ${w.example_en || w.example_zh ? `<div class="example-box">
            <div class="detail-label">例句</div>
            ${w.example_en ? `<p class="example-en">${esc(w.example_en)}</p>` : ''}
            ${w.example_zh ? `<p class="example-zh">${esc(w.example_zh)}</p>` : ''}
          </div>` : ''}
          <div class="detail-block">
            <div class="detail-label">来源与状态</div>
            <div class="source-grid">
              <span>分类</span><strong>${w.tier === 'must' ? '必背（要会拼）' : '只要认识（不考拼写）'}</strong>
              <span>PDF 页码</span><strong>p.${w.page}</strong>
              <span>章节</span><strong>${esc(w.section)} · ${esc(w.section_title)}</strong>
              <span>学习状态</span><strong>${statusLabel(w.id)}</strong>
              <span>错词次数</span><strong>${c ? (c.wrong || 0) : 0}</strong>
              <span>拼写记录</span><strong>${c && ((c.spellCorrect || 0) + (c.spellWrong || 0)) ? `对 ${c.spellCorrect || 0} · 错 ${c.spellWrong || 0}` : '—'}</strong>
              <span>当前间隔</span><strong>${c && c.seen ? formatDays(c.interval || 0) : '—'}</strong>
            </div>
          </div>
        </div>
        <div class="sheet-actions">
          <button class="btn soft small" type="button" data-action="sheet-practice" data-id="${esc(w.id)}">立即复习这张</button>
          <button class="btn soft small" type="button" data-action="sheet-spell" data-id="${esc(w.id)}">拼写这张</button>
          <button class="btn ${starred ? 'gold' : 'soft'} small" type="button" data-action="toggle-star" data-id="${esc(w.id)}">${starred ? '已收藏' : '收藏'}</button>
          ${c && c.mistake ? `<button class="btn ghost small" type="button" data-action="sheet-clear-mistake" data-id="${esc(w.id)}">移出错词本</button>` : ''}
        </div>
      </section>`;
  }

  function handleConfirm() {
    const c = ui.confirm;
    if (!c) return;
    if (c.confirmAction === 'clear-mistakes') {
      for (const state of Object.values(store.cards)) if (state) state.mistake = false;
      saveStore();
      closeSheet(true);
      toast('错词本已清空');
    } else if (c.confirmAction === 'reset-progress') {
      store.cards = {};
      store.session = null;
      saveStore();
      ui.library = { query: '', kind: 'all', tier: 'all', chapter: 'all' };
      ui.bookTab = 'wrong';
      closeSheet(false);
      goTab('home');
      toast('学习进度已重置');
    }
  }

  /* ---------- event delegation ---------- */

  document.addEventListener('click', event => {
    if (event.target === sheet) { closeSheet(true); return; }
    const el = event.target.closest('[data-action]');
    if (!el) return;
    const action = el.dataset.action;

    switch (action) {
      case 'tab':
        closeSheet(false);
        goTab(el.dataset.tab);
        break;
      case 'open-chapter':
        closeSheet(false);
        openChapter(el.dataset.chapter);
        break;
      case 'start-all':
        startAllReview(false);
        break;
      case 'restart-all':
        startAllReview(true);
        break;
      case 'resume-session':
        if (isResumable()) startAllReview(false);
        break;
      case 'shuffle-random':
        startSession('flashcard', [WORDS[Math.floor(Math.random() * WORDS.length)].id], '随机一张', 'random');
        break;
      case 'start-random':
        startRandom();
        break;
      case 'start-quiz':
        startQuiz();
        break;
      case 'start-spelling':
        startSpelling();
        break;
      case 'start-mistakes':
        startMistakes();
        break;
      case 'start-starred':
        startStarred();
        break;
      case 'book-tab':
        ui.bookTab = el.dataset.tab === 'starred' ? 'starred' : 'wrong';
        render();
        break;
      case 'set-kind':
        ui.library.kind = el.dataset.kind || 'all';
        render();
        break;
      case 'set-tier':
        ui.library.tier = el.dataset.tier || 'all';
        render();
        break;
      case 'start-must-card':
        startMustCard();
        break;
      case 'start-must-spell':
        startMustSpell();
        break;
      case 'start-recognize':
        startRecognition();
        break;
      case 'recognize-reveal':
        recognizeReveal();
        break;
      case 'recognize-rate':
        recognizeRate(el.dataset.result);
        break;
      case 'clear-search':
        ui.library.query = '';
        render();
        break;
      case 'practice-filter':
        startFiltered(el.dataset.type || 'flashcard', Object.assign({}, ui.library));
        break;
      case 'open-sheet':
        openSheet(el.dataset.id);
        break;
      case 'close-sheet':
        closeSheet(true);
        break;
      case 'toggle-star':
        toggleStar(el.dataset.id);
        break;
      case 'confirm-yes':
        handleConfirm();
        break;
      case 'sheet-practice':
        closeSheet(false);
        startSingle(el.dataset.id);
        break;
      case 'sheet-spell':
      case 'spell-word':
        openSpellDrill(el.dataset.id);
        break;
      case 'drill-check':
        drillCheck(false);
        break;
      case 'drill-skip':
        drillCheck(true);
        break;
      case 'drill-hint':
        if (ui.drill && !ui.drill.checked) {
          ui.drill.hint = Math.min(2, (ui.drill.hint || 0) + 1);
          renderSheet();
          const input = document.getElementById('drill-input');
          if (input) input.focus();
        }
        break;
      case 'drill-again':
        if (ui.drill) {
          ui.drill.input = '';
          ui.drill.hint = 0;
          ui.drill.checked = false;
          ui.drill.correct = false;
          renderSheet();
          const input = document.getElementById('drill-input');
          if (input) input.focus();
        }
        break;
      case 'sheet-clear-mistake': {
        const id = el.dataset.id;
        if (cardOf(id)) cardOf(id).mistake = false;
        saveStore();
        renderSheet();
        if (ui.tab !== 'study') render();
        toast('已移出错词本');
        break;
      }
      case 'speak':
        speak(el.dataset.text || '');
        break;
      case 'reveal-card':
        revealCard();
        break;
      case 'rate':
        rateCard(el.dataset.rating);
        break;
      case 'quiz-answer':
        answerQuiz(el.dataset.index);
        break;
      case 'next-question':
        nextQuestion();
        break;
      case 'spell-check':
        checkSpelling(false);
        break;
      case 'spell-skip':
        checkSpelling(true);
        break;
      case 'spell-hint': {
        const s = store.session;
        if (s && s.current && s.current.kind === 'spelling' && !s.current.checked) {
          s.current.hint = Math.min(2, (s.current.hint || 0) + 1);
          saveStore();
          render();
          const input = document.getElementById('spell-input');
          if (input) input.focus();
        }
        break;
      }
      case 'exit-study':
        exitStudy();
        break;
      case 'retry-session':
        retrySession();
        break;
      case 'toggle-speech':
        toggleSpeech();
        break;
      case 'ask-clear-mistakes':
        openConfirm('清空错词本？', '所有词卡的“错词”标记会被清除，学习进度和收藏不受影响。', '清空', 'clear-mistakes');
        break;
      case 'ask-reset':
        openConfirm('重置学习进度？', '已学记录、错词、收藏和未完成的复习轮次都会被清除；朗读设置保留。这个操作不能撤销。', '确认重置', 'reset-progress');
        break;
      default:
        break;
    }
  });

  document.addEventListener('input', event => {
    if (event.target && event.target.id === 'library-search') {
      ui.library.query = event.target.value;
      updateLibraryList();
      return;
    }
    if (event.target && event.target.id === 'spell-input') {
      const s = store.session;
      if (s && s.current && s.current.kind === 'spelling') {
        s.current.input = event.target.value;
        saveStore();
      }
    }
    if (event.target && event.target.id === 'drill-input' && ui.drill) {
      ui.drill.input = event.target.value;
    }
  });

  document.addEventListener('change', event => {
    if (event.target && event.target.id === 'filter-chapter') {
      ui.library.chapter = event.target.value || 'all';
      render();
    }
  });

  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      if (!sheet.hidden) closeSheet(true);
      return;
    }
    const tag = (event.target && event.target.tagName) || '';
    const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
    const s = store.session;

    if (!sheet.hidden) {
      if (event.key === 'Enter' && ui.drill && !ui.drill.checked && event.target && event.target.id === 'drill-input') {
        event.preventDefault();
        drillCheck(false);
      } else if (event.key === 'Enter' && ui.drill && ui.drill.checked && tag !== 'INPUT') {
        event.preventDefault();
        closeSheet(true);
      }
      return;
    }

    if (typing) {
      if (event.key === 'Enter' && event.target && event.target.id === 'spell-input' && s && s.current && s.current.kind === 'spelling' && !s.current.checked) {
        event.preventDefault();
        checkSpelling(false);
      }
      return;
    }

    if (!s || s.finished || !s.current || ui.tab !== 'study') return;
    if (s.current.kind === 'flashcard') {
      if ((event.code === 'Space' || event.key === 'Enter') && !s.current.revealed) {
        event.preventDefault();
        revealCard();
      } else if (s.current.revealed && ['1', '2', '3', '4'].includes(event.key)) {
        event.preventDefault();
        rateCard(Number(event.key) - 1);
      }
    } else if (s.current.kind === 'quiz') {
      if (!s.current.answered && ['1', '2', '3', '4'].includes(event.key)) {
        event.preventDefault();
        answerQuiz(Number(event.key) - 1);
      } else if (s.current.answered && event.key === 'Enter') {
        event.preventDefault();
        nextQuestion();
      }
    } else if (s.current.kind === 'spelling') {
      if (s.current.checked && event.key === 'Enter') {
        event.preventDefault();
        nextQuestion();
      }
    } else if (s.current.kind === 'recognize') {
      if ((event.code === 'Space' || event.key === 'Enter') && !s.current.revealed) {
        event.preventDefault();
        recognizeReveal();
      } else if (s.current.revealed && (event.key === '1' || event.key === '2')) {
        event.preventDefault();
        recognizeRate(event.key === '1' ? 'unknown' : 'known');
      }
    }
  });

  /* ---------- PWA registration + iOS hint ---------- */

  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('./sw.js').catch(() => {});
    });
  }

  function setupInstallHint() {
    const box = document.getElementById('ios-install');
    const close = document.getElementById('ios-install-close');
    if (!box || !close) return;
    const standalone = window.navigator.standalone === true || window.matchMedia('(display-mode: standalone)').matches;
    const dismissed = (() => { try { return localStorage.getItem('academic-english-vocab-install-dismissed') === '1'; } catch (_) { return false; } })();
    const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    if (standalone || dismissed || !isIOS) return;
    setTimeout(() => { box.hidden = false; if (typeof syncChrome === 'function') syncChrome(); }, 1600);
    close.addEventListener('click', () => {
      box.hidden = true;
      try { localStorage.setItem('academic-english-vocab-install-dismissed', '1'); } catch (_) { /* ignore */ }
    });
  }

  /* ---------- boot ---------- */

  function render() {
    if (ui.tab === 'study' && !store.session) {
      ui.tab = 'home';
      setHash('#/home', false);
    }
    switch (ui.tab) {
      case 'library': renderLibrary(); break;
      case 'book': renderBook(); break;
      case 'stats': renderStats(); break;
      case 'study': renderStudy(); break;
      default: renderHome(); break;
    }
    syncChrome();
  }

  function syncChrome() {
    const box = document.getElementById('ios-install');
    if (box && !box.hidden) box.classList.toggle('suppress', ui.tab !== 'home' || !sheet.hidden);
  }

  function init() {
    const tab = parseTabFromHash();
    if (tab === 'study' && store.session) {
      ui.tab = 'study';
    } else if (tab === 'study') {
      setHash('#/home', false);
      ui.tab = 'home';
    } else {
      ui.tab = tab;
      if (location.hash !== '#/' + tab) setHash('#/' + tab, false);
    }
    render();
    setupInstallHint();
  }

  init();
})();
