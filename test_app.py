import re, json, sys
import quickjs

html = open('index.html', encoding='utf-8').read()
m = re.search(r'<script>\n(.*?)\n</script>', html, re.S)
assert m, "script block not found"
src = m.group(1)
print("script chars:", len(src))

harness = r"""
// ---- minimal DOM/browser mocks -------------------------------------------
function makeEl(id) {
  const el = {
    id: id, style: {}, dataset: {}, children: [], _html: "",
    textContent: "", value: "", className: "", onclick: null, onchange: null,
    classList: {
      _s: new Set(),
      add(c) { this._s.add(c); },
      remove(c) { this._s.delete(c); },
      toggle(c, force) { if (force === undefined) { this._s.has(c) ? this._s.delete(c) : this._s.add(c); } else if (force) this._s.add(c); else this._s.delete(c); },
      contains(c) { return this._s.has(c); }
    },
    appendChild(c) { this.children.push(c); return c; },
    removeChild(c) { return c; },
    setAttribute() {}, getAttribute() { return null; }, removeAttribute() {},
    addEventListener() {}, removeEventListener() {},
    querySelectorAll() { return []; }, querySelector() { return null; },
    focus() {}, select() {}, click() {}, setSelectionRange() {},
    setPointerCapture() {},
    getBoundingClientRect() { return { left: 0, top: 0, width: 300, height: 20 }; },
    get innerHTML() { return this._html; },
    set innerHTML(v) { this._html = String(v); }
  };
  return el;
}
const __els = {};
globalThis.document = {
  getElementById(id) { return __els[id] || (__els[id] = makeEl(id)); },
  createElement(t) { return makeEl('new-' + t); },
  querySelectorAll() { return []; },
  querySelector() { return null; },
  addEventListener() {},
  body: makeEl('body'), head: makeEl('head'), title: "",
  execCommand() { return true; },
  documentElement: makeEl('html')
};
globalThis.window = globalThis;
globalThis.location = { protocol: 'https:', origin: 'https://seungmeenjeon-collab.github.io', pathname: '/songform-tracker/', hash: '', search: '' };
globalThis.history = { replaceState() {} };
globalThis.localStorage = {
  _d: {},
  getItem(k) { return Object.prototype.hasOwnProperty.call(this._d, k) ? this._d[k] : null; },
  setItem(k, v) { this._d[k] = String(v); },
  removeItem(k) { delete this._d[k]; }
};
globalThis.navigator = { share: undefined };
globalThis.requestAnimationFrame = function () { return 1; };
globalThis.cancelAnimationFrame = function () {};
globalThis.setTimeout = function () { return 1; };
globalThis.clearTimeout = function () {};
globalThis.setInterval = function () { return 1; };
globalThis.clearInterval = function () {};
globalThis.alert = function () {};
globalThis.confirm = function () { return true; };

const __b64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
globalThis.btoa = function (bin) {
  let out = '';
  for (let i = 0; i < bin.length; i += 3) {
    const c1 = bin.charCodeAt(i), c2 = bin.charCodeAt(i + 1), c3 = bin.charCodeAt(i + 2);
    const e1 = c1 >> 2, e2 = ((c1 & 3) << 4) | (isNaN(c2) ? 0 : c2 >> 4);
    const e3 = isNaN(c2) ? 64 : (((c2 & 15) << 2) | (isNaN(c3) ? 0 : c3 >> 6));
    const e4 = isNaN(c3) ? 64 : (c3 & 63);
    out += __b64[e1] + __b64[e2] + (e3 === 64 ? '=' : __b64[e3]) + (e4 === 64 ? '=' : __b64[e4]);
  }
  return out;
};
globalThis.atob = function (b64) {
  const s = String(b64).replace(/[=\s]/g, '');
  let bin = '';
  for (let i = 0; i < s.length; i += 4) {
    const n = (__b64.indexOf(s[i]) << 18) | (__b64.indexOf(s[i + 1]) << 12) |
              ((s[i + 2] ? __b64.indexOf(s[i + 2]) : 0) << 6) | (s[i + 3] ? __b64.indexOf(s[i + 3]) : 0);
    bin += String.fromCharCode((n >> 16) & 255);
    if (s[i + 2]) bin += String.fromCharCode((n >> 8) & 255);
    if (s[i + 3]) bin += String.fromCharCode(n & 255);
  }
  return bin;
};
globalThis.TextEncoder = class {
  encode(str) {
    const utf8 = unescape(encodeURIComponent(str));
    const a = new Uint8Array(utf8.length);
    for (let i = 0; i < utf8.length; i++) a[i] = utf8.charCodeAt(i);
    return a;
  }
};
globalThis.TextDecoder = class {
  decode(bytes) {
    let s = '';
    for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
    return decodeURIComponent(escape(s));
  }
};
// ---- application ---------------------------------------------------------
globalThis.__loadApp = function () {
"""
harness += src + r"""
globalThis.__api = {
  getSongs: () => songs,
  getSong: getSong,
  totalDuration: totalDuration,
  fmtTime: fmtTime,
  parseTime: parseTime,
  extractYoutubeId: extractYoutubeId,
  activeSectionIndex: activeSectionIndex,
  slimSong: slimSong,
  expandSong: expandSong,
  bytesToB64url: bytesToB64url,
  b64urlToBytes: b64urlToBytes,
  shareTokenFromLocation: shareTokenFromLocation,
  escapeHtml: escapeHtml,
  safeType: safeType,
  encodeShare: encodeShare,
  decodeShare: decodeShare,
  getActiveId: () => activeSongId
};
};
globalThis.__results = {};
"""

ctx = quickjs.Context()
ctx.eval(harness)
res = ctx.eval("typeof __loadApp")
print("loadApp:", res)
try:
    ctx.eval("__loadApp()")
    print("app executed OK")
except Exception as e:
    print("APP RUNTIME ERROR:", e)
    sys.exit(1)

# drain pending microtasks (async init)
drained = 0
while True:
    try:
        pending = ctx.execute_pending_job()
    except Exception as e:
        print("microtask error:", e)
        break
    if not pending:
        break
    drained += 1
print("microtasks drained:", drained)

checks = {
    "songs length": "__api.getSongs().length",
    "active song title": "__api.getSong().title",
    "sections count": "__api.getSong().sections.length",
    "totalDuration": "__api.totalDuration(__api.getSong())",
    "fmtTime(322)": "__api.fmtTime(322)",
    "parseTime(5:22)": "__api.parseTime('5:22')",
    "extractYoutubeId": "__api.extractYoutubeId('https://youtu.be/4KDP6E2Kezo?t=30')",
    "activeSectionIndex@60": "__api.activeSectionIndex(__api.getSong(), 60)",
    "slim keys": "Object.keys(__api.slimSong(__api.getSong())).join(',')",
    "expanded sections": "__api.expandSong(__api.slimSong(__api.getSong())).sections.length",
    "expanded memos": "__api.expandSong(__api.slimSong(__api.getSong())).sections[0].memos.length",
    "expanded type": "__api.expandSong(__api.slimSong(__api.getSong())).sections[0].type",
    "base64 roundtrip": "new TextDecoder().decode(__api.b64urlToBytes(__api.bytesToB64url(new TextEncoder().encode('빛으로 비추시네 ABC 123'))))",
    "slim json bytes": "new TextEncoder().encode(JSON.stringify(__api.slimSong(__api.getSong()))).length",
    "b64 token len": "__api.bytesToB64url(new TextEncoder().encode(JSON.stringify(__api.slimSong(__api.getSong())))).length",
    "shareToken empty": "__api.shareTokenFromLocation()",
    "escapeHtml": "__api.escapeHtml('<b>&\"x\"')",
    "safeType fallback": "__api.safeType('weird')"
}
for label, expr in checks.items():
    try:
        print(f"  {label}: {ctx.eval(expr)}")
    except Exception as e:
        print(f"  {label}: ERROR {e}")

# share encode/decode round trip through the real (async) functions
rt = ctx.eval("""
(function () {
  globalThis.__shareTest = 'pending';
  __api.encodeShare(__api.getSong()).then(function (token) {
    return __api.decodeShare(token).then(function (slim) {
      const song = __api.expandSong(slim);
      globalThis.__shareTest = JSON.stringify({
        tokenPrefix: token.charAt(0),
        tokenLen: token.length,
        title: song.title,
        youtube_id: song.youtube_id,
        bpm: song.bpm,
        team_key: song.team_key,
        sections: song.sections.length,
        firstTag: song.sections[0].tag,
        firstMemo: song.sections[0].memos[0] ? song.sections[0].memos[0].role + ':' + song.sections[0].memos[0].text : null,
        lastSectionEnd: song.sections[song.sections.length - 1].end_sec
      });
    });
  }).catch(function (e) { globalThis.__shareTest = 'ERR ' + e; });
  return 'started';
})()
""")
while True:
    try:
        if not ctx.execute_pending_job():
            break
    except Exception as e:
        print("microtask error:", e)
        break
print("share roundtrip:", ctx.eval("globalThis.__shareTest"))

# URL-hash import path
ctx.eval("location.hash = '#s=' + __api.bytesToB64url(new TextEncoder().encode(JSON.stringify(__api.slimSong(__api.getSong()))))")
print("token found in hash:", ctx.eval("__api.shareTokenFromLocation().length > 0"))
