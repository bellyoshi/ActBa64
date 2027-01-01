// N88 の窓（UI スレッド・キー・カーソル）とコンソールの代わり。実行用の Worker の中で、screen.js のあとに読む
//
// Include\N88BASIC は、窓とメッセージのループを UI スレッドに置く。ここでは CreateThread が、その手続きを
// GetMessage に来るまでその場で動かし、例外（PUMP）で抜けて本体へ戻る。そのあとのメッセージは、本体が
// 待つところ（Input・Inkey$・Sleep）で、窓の手続きを直に呼んで渡す。
(function () {
'use strict';
var PUMP = { pump: true }, HWND = 0x100, WM_CHAR = 0x102, WM_KEYDOWN = 0x100;
var ctl = null;           // { keys: Int32Array | null, lines: [...] }
var events = {}, nextEvent = 0x9000, closedEv = 0, proc = 0;   // events[h] = { on, manual }
var caret = null, caretX = 0, caretY = 0, lastFrame = 0, lastCaret = '';

// ---- 画面を送る ----
function show() {
  var px = SCR.take(), c = caret ? caretX + ',' + caretY : '';
  lastFrame = Date.now();
  if (c !== lastCaret) { lastCaret = c; postMessage({ type: 'caret', at: caret ? [caretX, caretY] : null }); }
  if (px) postMessage({ type: 'frame', px: px }, [px.buffer]);
}
function tick() { if (Date.now() - lastFrame >= 16) show(); }
// 描いたら、16 ms に 1 回まで送る。残りは、待つところと終わりで送る
['FillRect', 'LineTo', 'Rectangle', 'Ellipse', 'Arc', 'Pie', 'SetPixel', 'ExtFloodFill', 'TextOutW'].forEach(function (n) {
  var f = W[n];
  W[n] = function () { f(); tick(); };
});

// ---- キー ----
// 共有メモリーの輪。[0] 書いた数 [1] 読んだ数 [2] 眠るとき用 [4..] (メッセージ, 値) の組が RING 個
var RING = 256;
function take() {
  var k = ctl.keys, r;
  if (!k) return null;
  r = Atomics.load(k, 1);
  if (r === Atomics.load(k, 0)) return null;
  var at = 4 + (r % RING) * 2, m = [k[at], k[at + 1]];
  Atomics.store(k, 1, r + 1);
  return m;
}
function waitKey(ms) { var n = Atomics.load(ctl.keys, 0); if (n === Atomics.load(ctl.keys, 1)) Atomics.wait(ctl.keys, 0, n, ms); }
function send(msg, wp) {
  var sp0 = sp, bp0 = bp;
  sp = ((sp - 64) & ~15) - 8;
  cx = HWND; ch = 0; dx = msg; dh = 0; r8 = wp; r8h = 0; r9 = r9h = 0;
  callp(proc);
  sp = sp0; bp = bp0;
}
function pump() { for (var m; (m = take());) send(m[0], m[1]); }
// 先に書いてある入力の次の 1 行。無ければエラーで止める
function nextLine() {
  if (ctl.lines.length === 0) throw new Error('入力が足りません。「先に書いておく入力」に、1 行ずつ書いてください。');
  return ctl.lines.shift();
}

// ---- 窓とスレッド ----
var one = function () { ret32(1); };
['InitializeCriticalSection', 'EnterCriticalSection', 'LeaveCriticalSection', 'TranslateMessage', 'DispatchMessageA', 'ShowWindow', 'UpdateWindow',
  'AdjustWindowRect', 'LoadCursorA', 'ReleaseDC', 'EndPaint', 'ShowCaret', 'HideCaret', 'CloseHandle'].forEach(function (n) { if (!W[n]) W[n] = one; });
W.RegisterClassExW = function () { proc = ld32(cx + 8); ret32(1); };
W.CreateWindowExA = W.CreateWindowExW = function () { if (!proc) throw new Error('この窓は使えません（N88 の画面だけです）'); ret32(HWND); };
W.DefWindowProcW = W.ImmGetContext = function () { ret32(0); };
W.GetDC = W.BeginPaint = function () { ret32(SCR.dc); };
W.GetClientRect = function () { st32(dx, 0); st32(dx + 4, 0); st32(dx + 8, SCR.W); st32(dx + 12, SCR.H); ret32(1); };
W.PostMessageA = W.PostMessageW = function () { send(dx, r8); ret32(1); };
W.GetMessageA = W.GetMessageW = function () { throw PUMP; };
// Include の Sleep は、待ったあとに PeekMessageA を呼ぶ。そこではキーを渡さず、読むところ（Inkey$・Input$・Input）まで取っておく
var slept = false, msgWait = W.MsgWaitForMultipleObjects;
W.MsgWaitForMultipleObjects = function () { msgWait(); slept = true; };
// 呼ばれるたびに 1 つ渡す。Input$ は 1 つずつ受け取り、Inkey$ は 0 が返るまで呼んで最後のキーを使う
W.PeekMessageA = function () {
  var sent = false, m;
  tick();
  if (slept) slept = false;
  else if (proc) {
    feed();
    while (!sent && (m = take())) { send(m[0], m[1]); sent = m[0] === WM_KEYDOWN; }
  }
  ret32(sent ? 1 : 0);
};
W.CreateEventA = function () { events[++nextEvent] = { on: r8 !== 0, manual: dx !== 0 }; ret32(nextEvent); };
W.SetEvent = function () { if (events[cx]) events[cx].on = true; ret32(1); };
// Input が始まるところ。それまでに打ったキーは、Windows と同じく Input には入れない
W.ResetEvent = function () { if (events[cx]) events[cx].on = false; while (take()); ret32(1); };
W.CreateThread = function () {
  var sp0 = sp, bp0 = bp, f = r8;
  cx = r9; ch = r9h; sp = ((sp - 256) & ~15) - 8;
  try { callp(f); } catch (e) { if (e !== PUMP) throw e; }
  sp = sp0; bp = bp0;
  // N88 の窓ができた。直前に作ったイベントは、順に 準備・閉じた・1 行（n88thread.abp の N88_OpenEvents）
  if (proc && !closedEv) closedEv = nextEvent - 1;
  ret32(0x8000);
};
W.WaitForSingleObject = function () {
  var h = cx, ms = dx >>> 0, e = events[h];
  if (!e) { ret32(0); return; }   // スレッド。CreateThread の中で終わりまで動いている
  while (!e.on) {
    show();
    if (h === closedEv) throw EXIT;   // プログラムが終わって、窓が閉じられるのを待つところ
    if (!caret) {                     // Input ではない。待っている間に SetEvent する人はいない
      if (ms === 0xffffffff) throw new Error('WaitForSingleObject: SetEvent されないイベントを待っています。');
      HOST_OVERRIDE.sleep(ms); ret32(0x102); return;
    }
    if (ctl.keys) { waitKey(); pump(); }
    else (nextLine() + '\r').split('').forEach(function (c) { send(WM_CHAR, c.charCodeAt(0)); });
  }
  if (!e.manual) e.on = false;
  ret32(0);
};
W.CreateCaret = function () { caret = true; ret32(1); };
W.DestroyCaret = function () { caret = null; ret32(1); };
W.SetCaretPos = function () { caretX = cx; caretY = dx; ret32(1); };
W.Beep = function () { postMessage({ type: 'beep', hz: cx, ms: dx }); HOST_OVERRIDE.sleep(dx); ret32(1); };
W.MessageBeep = function () { postMessage({ type: 'beep', hz: 880, ms: 120 }); ret32(1); };

// 実行中に打てないとき、Inkey$ / Input$ には、書いてある入力を 0.1 秒に 1 文字ずつ渡す
var fed = 0, rest = '';
function feed() {
  if (ctl.keys || Date.now() - fed < 100) return;
  fed = Date.now();
  if (rest === '' && ctl.lines.length) rest = ctl.lines.shift();
  if (rest === '') return;
  send(WM_KEYDOWN, rest.toUpperCase().charCodeAt(0) & 255); rest = rest.slice(1);
}

// ---- コンソール（-pAB2 の #console）。同じ画面に 80 桁 × 30 行で書く ----
var COLS = 80, ROWS = 30, col = 0, row = 0, saved = [0, 0], attr = 7, dec = new TextDecoder(), esc = '';
var COLORS = [0x0c0c0c, 0xe06f3b, 0x0ea113, 0xdd963a, 0x1f0fc5, 0xb83aa8, 0x009cc1, 0xcccccc,
  0x767676, 0xff783b, 0x0cc616, 0xd6d661, 0x5648e7, 0xc040d0, 0xa5f1f9, 0xffffff];
function newLine() { if (++row >= ROWS) { SCR.scroll(SCR.CH); row = ROWS - 1; } }
function put(c) {
  var w = SCR.cells(c, false);
  if (col + w > COLS) { col = 0; newLine(); }
  SCR.text(col * SCR.CW, row * SCR.CH, c, w, COLORS[attr & 15], attr >> 4 ? COLORS[attr >> 4] : 0);
  col += w;
}
function setColor(ps) {
  ps.forEach(function (p) {   // エスケープシーケンスの色は 1 = 赤、4 = 青。Windows は逆
    var n = +p, c = [0, 4, 2, 6, 1, 5, 3, 7][n % 10], t = n - n % 10;
    if (n === 0) attr = 7;
    else if (t === 30 || t === 90) attr = (attr & 0xf0) | c | (t === 90 ? 8 : 0);
    else if (t === 40 || t === 100) attr = (attr & 15) | ((c | (t === 100 ? 8 : 0)) << 4);
  });
}
function control(t) {
  var end = t.slice(-1), p = t.slice(2, -1).split(';');
  if (end === 'm') setColor(p);
  else if (end === 'H') { row = Math.min(ROWS, p[0] || 1) - 1; col = Math.min(COLS, p[1] || 1) - 1; }
  else if (end === 'J') { SCR.fill(0, 0, SCR.W, SCR.H, 0); row = col = 0; }
  else if (end === '7') saved = [row, col];
  else if (end === '8') { row = saved[0]; col = saved[1]; }
}
function print(s) {
  s.split(/(\x1b\[[\d;]*[A-Za-z]|\x1b[78])/).forEach(function (t, i) {
    if (i % 2) { control(t); return; }
    for (var c of t) {
      if (c === '\n') { col = 0; newLine(); }
      else if (c === '\r') col = 0;
      else if (c === '\b') col = Math.max(0, col - 1);
      else if (c === '\t') { do put(' '); while (col % 8); }
      else if (c >= ' ') put(c);
    }
  });
}
function conCaret(on) { caret = on || null; caretX = col * SCR.CW; caretY = row * SCR.CH; show(); }
// 1 行打つ。Backspace で 1 文字消す。始まる前に打ってあったキーも、Windows のコンソールと同じく使う
function editLine() {
  var s = [], m;
  for (;;) {
    conCaret(true);
    waitKey();
    while ((m = take())) {
      if (m[0] !== WM_CHAR) continue;
      if (m[1] === 13) { conCaret(false); print('\r\n'); return s.join(''); }
      if (m[1] === 8) { var c = s.pop(); if (c) erase(SCR.cells(c, false)); }
      else if (m[1] >= 0xdc00 && m[1] < 0xe000 && s.length) { c = s.pop() + String.fromCharCode(m[1]); s.push(c); put(c); }
      else if (m[1] >= 32) { c = String.fromCharCode(m[1]); s.push(c); if (m[1] < 0xd800 || m[1] > 0xdbff) put(c); }
    }
  }
}
function erase(w) {
  if (col === 0 && row > 0) { row--; col = COLS; }
  col = Math.max(0, col - w);
  SCR.fill(col * SCR.CW, row * SCR.CH, (col + w) * SCR.CW, (row + 1) * SCR.CH, 0);
}

var H = HOST_OVERRIDE, fileRead = H.read, stdin = new Uint8Array(0);
// ReadFile は HOST.read の例外を「0 バイト読めた」にするので、入力が足りないエラーは外で投げ直す
var readError = null, readFile = W.ReadFile;
W.ReadFile = function () { readFile(); var e = readError; readError = null; if (e) throw e; };
H.screen = function () { return { cols: COLS, rows: ROWS }; };
H.write = function (fd, bytes) { print(dec.decode(bytes, { stream: true })); tick(); };
H.read = function (fd, buf, n) {
  if (fd !== 0) return fileRead(fd, buf, n);
  if (stdin.length === 0) {
    var s;
    try { s = ctl.keys ? editLine() : nextLine(); } catch (e) { readError = e; throw e; }
    if (!ctl.keys) print(s + '\r\n');
    stdin = new TextEncoder().encode(s + '\r\n');
  }
  var m = Math.min(n, stdin.length);
  buf.set(stdin.subarray(0, m)); stdin = stdin.subarray(m);
  return m;
};
H.getch = function () {
  show();
  if (!ctl.keys) { if (rest === '') rest = nextLine() || '\r'; var c = rest.charCodeAt(0); rest = rest.slice(1); return c; }
  for (;;) { for (var m; (m = take());) if (m[0] === WM_CHAR) return m[1]; waitKey(); }
};
H.sleep = function (ms) {
  show();
  if (ctl.keys) { Atomics.wait(ctl.keys, 2, 0, ms); return; }
  for (var end = Date.now() + ms; Date.now() < end;) { }
};

// worker.js の onmessage に、キーの輪と、終わりの画面を足す
var base = onmessage;
onmessage = function (ev) {
  var m = ev.data;
  ctl = { keys: m.keys ? new Int32Array(m.keys) : null, lines: m.lines || [] };
  var post = postMessage;
  self.postMessage = function (r, t) { if (r.type === 'done') { caret = null; show(); } post.call(self, r, t || []); };
  base(ev);
};
})();
