// The whole page in Node: the real scripts over a small DOM, the runs handed in.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const assets = path.join(__dirname, '../dirtywork/dashboard_assets');
const read = name => fs.readFileSync(path.join(assets, name), 'utf8');

class Node {
  constructor(tag, document) {
    this.tagName = tag.toUpperCase(); this.ownerDocument = document; this.children = []; this.parentNode = null;
    this.dataset = {}; this.style = {}; this.attributes = {}; this.listeners = {};
    this.className = ''; this._hidden = false; this.disabled = false; this.value = ''; this.writes = 0; this._text = '';
    const names = () => this.className.split(' ').filter(Boolean);
    const keep = list => { this.className = list.join(' '); };
    this.classList = {
      contains: name => names().includes(name),
      add: name => keep([...new Set([...names(), name])]),
      remove: name => keep(names().filter(other => other !== name)),
      toggle: (name, on = !names().includes(name)) => this.classList[on ? 'add' : 'remove'](name),
    };
  }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { this.replaceChildren(); this._text = String(value ?? ''); this.writes++; }
  get hidden() { return this._hidden; }
  // As in Chrome, a control that is hidden while it has the focus drops it at once.
  set hidden(value) {
    this._hidden = value;
    if (value && this.ownerDocument.activeElement === this) this.ownerDocument.activeElement = this.ownerDocument.body;
  }
  get firstChild() { return this.children[0] || null; }
  get nextSibling() { return this.parentNode?.children[this.parentNode.children.indexOf(this) + 1] || null; }
  remove() {
    this.parentNode?.children.splice(this.parentNode.children.indexOf(this), 1);
    this.parentNode = null;
  }
  insertBefore(node, before) {
    node.remove();
    this.children.splice(before ? this.children.indexOf(before) : this.children.length, 0, node);
    node.parentNode = this;
    return node;
  }
  append(...nodes) { for (const node of nodes) this.insertBefore(node, null); }
  replaceChildren(...nodes) {
    for (const child of [...this.children]) child.remove();
    this._text = ''; this.append(...nodes);
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name] ?? null; }
  removeAttribute(name) { delete this.attributes[name]; }
  addEventListener(name, listener) { this.listeners[name] = listener; }
  querySelectorAll(selector) {
    const [, tag, className, attribute, , value] = selector.match(/^(\w+)?(?:\.([\w-]+))?(?:\[([\w-]+)(="([^"]*)")?\])?$/) || [];
    const data = attribute?.startsWith('data-') && attribute.slice(5);
    const found = node => (!tag || node.tagName === tag.toUpperCase()) && (!className || node.classList.contains(className)) &&
      (!attribute || (value === undefined ? node[attribute] : data ? node.dataset[data] : node[attribute]) === (value ?? true));
    return this.children.flatMap(child => [...(found(child) ? [child] : []), ...child.querySelectorAll(selector)]);
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  closest() { return null; }
  contains(node) { return node === this || this.children.some(child => child.contains(node)); }
  focus() { this.ownerDocument.activeElement = this; }
  getClientRects() { return this.hidden ? [] : [this.getBoundingClientRect()]; }
  scrollIntoView() { this.ownerDocument.scrolled = this; }
  getBoundingClientRect() { return {top: 0, bottom: 0, left: 0}; }
  click() { return this.listeners.click?.({target: this}); }
}

const settle = () => new Promise(resolve => setImmediate(resolve));

// The next refresh reads `server.runs` and `server.summary`; `server.lost` gives no answer, `server.error` an error answer.
// `server.post(run, body)` changes a run as a review request would (a promise holds back its answer);
// `server.now` is the browser's clock.
// `server.away` takes the focus from the window; `server.Notification` is the browser's, none by default.
// `server.stored` is what the browser's storage holds at the start; the opened page gives that storage back as `stored`.
async function openPage(server) {
  const nodes = new Map();
  const listeners = {};
  // Two scripts may listen for the same event.
  const listen = heard => (name, listener) => {
    const first = heard[name];
    heard[name] = first ? event => { first(event); listener(event); } : listener;
  };
  const windowListeners = {};
  const document = {hidden: false, activeElement: null, listeners,
    createElement: tag => new Node(tag, document),
    getElementById: id => nodes.get(id) || document.body.querySelector(`[id="${id}"]`),
    querySelectorAll: () => [],
    hasFocus: () => !server.away,
    addEventListener: listen(listeners)};
  document.body = new Node('body', document);
  document.documentElement = new Node('html', document);
  for (const [, tag, rest] of read('index.html').matchAll(/<(\w+)([^>]*\sid="[^"]*"[^>]*)>/g)) {
    const node = new Node(tag, document);
    node.id = rest.match(/\sid="([^"]*)"/)[1];
    node.hidden = /\shidden(\s|$)/.test(rest);
    node.disabled = /\sdisabled(\s|$)/.test(rest);
    node.className = rest.match(/\sclass="([^"]*)"/)?.[1] || '';
    nodes.set(node.id, node);
  }
  // The options written in index.html: a browser's select takes only the value of an option it has.
  for (const [, id, options] of read('index.html').matchAll(/<select id="([^"]*)"[^>]*>((?:<option[^>]*>[^<]*<\/option>)+)/g)) {
    for (const [, value, text] of options.matchAll(/<option value="([^"]*)">([^<]*)/g)) {
      const option = new Node('option', document);
      option.value = value; option.textContent = text;
      nodes.get(id).append(option);
    }
    let chosen = nodes.get(id).children[0].value;
    Object.defineProperty(nodes.get(id), 'value', {get: () => chosen,
      set: value => { chosen = nodes.get(id).querySelectorAll('option').some(option => option.value === value) ? value : ''; }});
  }
  const summary = {total: 0, active: 0, awaiting_review: 0, demos_without_verdict: 0, cleanup: 0, rejected: 0, ...server.summary};
  const answer = (url, options) => {
    if (server.lost) return Promise.reject(new TypeError('Failed to fetch'));
    if (server.error) return Promise.resolve({ok: false, status: 500, json: async () => ({error: server.error})});
    if (server.changes && url.endsWith('/changes')) return Promise.resolve({ok: true, status: 200, json: async () => ({message: '', files: server.changes})});
    const posted = options?.method === 'POST' && url.match(/^\/api\/runs\/([^/]+)\//)?.[1];
    const held = posted ? server.post(server.runs.find(run => run.slug === decodeURIComponent(posted)), JSON.parse(options.body)) : null;
    const slug = posted || url.match(/^\/api\/runs\/([^/]+)$/)?.[1];
    const body = slug ? {warnings: [], activity: [], ...server.runs.find(run => run.slug === decodeURIComponent(slug))}
      : {runs: server.runs, repositories: server.repositories || [], models: [], warnings: [], task_type_options: [], csrf_token: 'token',
        updated_at: new Date().toISOString(), runs_dir: '/runs', summary: {...summary, ...server.summary}};
    return Promise.resolve(held).then(() => ({ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(posted ? {run: body} : body))}));
  };
  const stored = new Map(Object.entries(server.stored || {}));
  const storage = {getItem: key => stored.get(key) ?? null, setItem: (key, value) => stored.set(key, String(value)),
    removeItem: key => stored.delete(key)};
  const intervals = [];
  class Clock extends Date { static now() { return server.now ?? Date.now(); } }
  const context = vm.createContext({document, console, Intl, Date: Clock, AbortSignal, encodeURIComponent,
    requestAnimationFrame: listener => listener(), getComputedStyle: () => ({position: 'sticky'}),
    scrollBy: (x, y) => { document.scrolledBy = y; },
    fetch: (url, options) => answer(url, options), localStorage: storage, sessionStorage: storage, innerWidth: 1320, innerHeight: 900,
    addEventListener: listen(windowListeners), focus: () => {}, matchMedia: () => ({matches: false}), setTimeout: () => 0, clearTimeout: () => {},
    setInterval: (listener, every) => intervals.push({listener, every})});
  context.window = context;
  if (server.Notification) context.Notification = server.Notification;
  for (const script of ['wopr.js', 'presentation.js', 'attention.js', 'app.js']) vm.runInContext(read(script), context);
  await settle();
  const $ = id => document.getElementById(id);
  const tick = async every => { for (const interval of intervals) if (interval.every === every) interval.listener(); await settle(); };
  return {$, document, windowListeners, stored, tick, refresh: () => tick(3000),
    press: async id => { $(id).focus(); $(id).click(); await settle(); },
    rows: () => $('run-list').children.filter(node => node.dataset.slug),
    choose: async slug => { $('run-list').children.find(node => node.dataset.slug === slug).click(); await settle(); }, settle};
}

// A run as the server lists it; `days` counts back from today.
function run(slug, days = 0, more = {}) {
  const started = new Date();
  started.setDate(started.getDate() - days);
  started.setHours(12, 0, 0, 0);
  return {slug, task: `Task ${slug}.`, status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true,
    verdict: null, model: 'qwen', repo: '/projects/atlas', worktree: `/projects/atlas/.worktrees/${slug}`, branch: `dirtywork/${slug}`,
    started: started.toISOString(), duration_s: 95, ...more};
}

module.exports = {assets, openPage, run};
