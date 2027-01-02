// 窓・入力・タイマー・音の代わり。窓は 1 つだけで、ページの canvas がその中身になる
//
// ブラウザーでは待ち続けられないので、GetMessage に来たら例外（PUMP）でプログラムから抜ける。
// そのあとは、ブラウザーのイベントが来るたびに窓の手続きを直に呼ぶ。GetMessage より後ろの文は実行しない。
(function () {
'use strict';
var PUMP = { pump: true };
var HWND = 0x100, canvas = document.getElementById('screen');
var classes = {}, proc = 0, dc = 0, width = 0, height = 0;
var baseSp = 0;           // GetMessage を呼んだときのスタックの位置
var dirty = false, painting = false, stopped = false, timers = {};
var mouse = { x: -1000, y: -1000, inside: false }, buttons = 0;

function stop(e) {
  stopped = true;
  Object.keys(timers).forEach(function (id) { clearInterval(timers[id]); });
  console.error(e);
  GUI.error(e);
}
// 窓の手続きを呼ぶ。API の中から呼ばれることもあるので、スタックの位置を戻す
function send(msg, wp, lp) {
  var sp0 = sp, bp0 = bp, r;
  sp = ((sp - 32) & ~15) - 8;
  cx = HWND; ch = 0; dx = msg; dh = 0; r8 = wp | 0; r8h = 0; r9 = lp | 0; r9h = r9 >> 31;
  callp(proc);
  r = ax; sp = sp0; bp = bp0;
  return r;
}
// ブラウザーのイベントから
function post(msg, wp, lp) {
  if (stopped || !proc || !baseSp) return;
  sp = baseSp;
  try { send(msg, wp, lp); } catch (e) { stop(e); }
}

function astr(p) { return latin1ToStr(cstr(p)); }   // A 版の字（UTF-8）
function register(name) { classes[name.toLowerCase()] = ld32(cx + 8); ret32(1); }
W.RegisterClassExW = function () { register(wstr(ld32(cx + 64))); };
W.RegisterClassExA = function () { register(astr(ld32(cx + 64))); };
W.CreateWindowExW = function () { create(wstr(dx), wstr(r8)); };
W.CreateWindowExA = function () { create(astr(dx), astr(r8)); };
function create(name, title) {
  var p = classes[name.toLowerCase()];
  if (!p || proc) throw new Error(p ? '窓は 1 つしか作れません' : '窓のクラスがありません: ' + name);
  proc = p; width = argL(6); height = argL(7);
  document.title = title;
  dc = GUI.screenDC(canvas, width, height);
  layout();
  send(1, 0, 0);   // WM_CREATE（CREATESTRUCT は渡さない）
  ret32(HWND);
}
W.DestroyWindow = function () { send(2, 0, 0); ret32(1); };   // WM_DESTROY
W.SetWindowTextW = function () { document.title = wstr(dx); ret32(1); };
// 知らせるだけのもの（OK のボタン 1 つ）。閉じるのを待てないので、帯に出してすぐ戻る
W.MessageBoxW = function () {
  if ((r9 & 15) !== 0) throw new Error('MessageBox は OK だけのものしか使えません');
  GUI.notice(wstr(dx)); ret32(1);
};
W.DefWindowProcW = W.DefWindowProcA = W.TranslateMessage = W.DispatchMessageW = W.DispatchMessageA = function () { ret32(0); };
W.AdjustWindowRect = function () { ret32(1); };   // 枠は無い
W.LoadCursorA = function () { ret32(1); };
// 次に描けるときに WM_PAINT を送る
function repaint() {
  dirty = true;
  if (!painting) { painting = true; requestAnimationFrame(function () { painting = false; if (dirty) post(15, 0, 0); }); }
}
W.ShowWindow = function () { repaint(); ret32(0); };
W.UpdateWindow = function () { if (dirty) send(15, 0, 0); ret32(1); };
W.InvalidateRect = function () { repaint(); ret32(1); };
W.BeginPaint = function () {
  var p = dx;
  U8.fill(0, p, p + 72);
  st32(p, dc); st32(p + 20, width); st32(p + 24, height);
  dirty = false;
  ret32(dc);
};
W.EndPaint = W.ReleaseDC = function () { ret32(1); };
W.GetDC = function () { ret32(dc); };
W.GetForegroundWindow = function () { ret32(mouse.inside && document.hasFocus() ? HWND : 0); };
W.GetCursorPos = function () { st32(cx, mouse.x); st32(cx + 4, mouse.y); ret32(1); };
W.ScreenToClient = function () { ret32(1); };   // 画面の座標も canvas の座標にしてある
W.SetTimer = function () {
  var id = dx;
  clearInterval(timers[id]);
  timers[id] = setInterval(function () { post(0x113, id, 0); }, r8);
  ret32(id || 1);
};
W.KillTimer = function () { clearInterval(timers[dx]); delete timers[dx]; ret32(1); };
W.PostQuitMessage = function () { stopped = true; GUI.quit(cx); ret32(0); };
W.GetMessageW = W.GetMessageA = function () { baseSp = sp; throw PUMP; };

// ---- 音 ----
var audio = null, playing = null;
function wakeAudio() {
  var Ctx = window.AudioContext || window.webkitAudioContext;
  if (!audio && Ctx) audio = new Ctx();
  if (audio && audio.state === 'suspended') audio.resume();
}
// メモリーにある WAV（8 ビット、モノラル）を鳴らす。前の音は止める（PlaySound と同じ）
W.PlaySoundW = function () {
  var p = cx, at = p + 12, n;
  if (p !== 0 && (r8 & 4) === 0) throw new Error('PlaySound は SND_MEMORY だけです');
  if (playing) { playing.stop(); playing = null; }
  ret32(1);
  if (p === 0 || !audio || audio.state !== 'running') return;
  if (U8[p + 22] !== 1 || U8[p + 34] !== 8) throw new Error('PlaySound は 8 ビットのモノラルだけです');
  while (ld32(at) !== 0x61746164) at += 8 + ld32(at + 4);   // "data"
  n = ld32(at + 4);
  var b = audio.createBuffer(1, n, ld32(p + 24)), d = b.getChannelData(0), s = audio.createBufferSource();
  for (var i = 0; i < n; i++) d[i] = (U8[at + 8 + i] - 128) / 128;
  s.buffer = b; s.connect(audio.destination); s.start();
  playing = s;
};

// ---- 画面の大きさと入力 ----
// 縦横の比を保って、窓いっぱいに広げる
function layout() {
  if (!width) return;
  var k = Math.min(window.innerWidth / width, window.innerHeight / height);
  canvas.style.width = Math.floor(width * k) + 'px';
  canvas.style.height = Math.floor(height * k) + 'px';
}
window.addEventListener('resize', layout);

function moved(e) {
  var r = canvas.getBoundingClientRect();
  mouse.x = Math.floor((e.clientX - r.left) * width / r.width);
  mouse.y = Math.floor((e.clientY - r.top) * height / r.height);
  mouse.inside = true;
}
function lparam() { return (mouse.y << 16) | (mouse.x & 0xffff); }
function mk(e) { return buttons | (e.shiftKey ? 4 : 0) | (e.ctrlKey ? 8 : 0); }
var DOWN = { 0: 0x201, 1: 0x207, 2: 0x204 }, BIT = { 0: 1, 1: 0x10, 2: 2 };
function press(button, e) { buttons |= BIT[button]; post(DOWN[button], mk(e), lparam()); }
function release(button, e) { buttons &= ~BIT[button]; post(DOWN[button] + 1, mk(e), lparam()); }

// 指では、離したときに左を押したことにする。長く押したら右。なぞっている間は、左を押したまま動かしたことにする
var touch = null, LONG = 500, SLOP = 10;
canvas.addEventListener('pointerdown', function (e) {
  e.preventDefault(); canvas.focus(); wakeAudio();
  canvas.setPointerCapture(e.pointerId);
  moved(e); post(0x200, mk(e), lparam());
  if (e.pointerType === 'touch') { touch = { x: e.clientX, y: e.clientY, t: Date.now(), drag: false }; return; }
  if (e.button in DOWN) press(e.button, e);
});
canvas.addEventListener('pointermove', function (e) {
  moved(e);
  if (touch && Math.hypot(e.clientX - touch.x, e.clientY - touch.y) > SLOP) touch.drag = true;
  post(0x200, mk(e) | (touch && touch.drag ? 1 : 0), lparam());
});
canvas.addEventListener('pointerup', function (e) {
  moved(e);
  if (!touch) { if (e.button in DOWN) release(e.button, e); return; }
  var t = touch, button = Date.now() - t.t < LONG ? 0 : 2;
  touch = null;
  if (!t.drag) { press(button, e); release(button, e); }
  mouse.inside = false;
});
canvas.addEventListener('pointercancel', function () { touch = null; buttons = 0; mouse.inside = false; });
canvas.addEventListener('pointerleave', function () { mouse.inside = false; });
canvas.addEventListener('contextmenu', function (e) { e.preventDefault(); });
canvas.addEventListener('wheel', function (e) {
  if (e.ctrlKey) return;   // ページの拡大
  e.preventDefault(); moved(e);
  var side = Math.abs(e.deltaX) > Math.abs(e.deltaY), d = side ? e.deltaX : e.deltaY;
  d = Math.round(-d * (e.deltaMode === 0 ? 1.2 : 40));
  post(0x20a, (d << 16) | mk(e) | (side ? 4 : 0), lparam());
}, { passive: false });

// 日本語入力が入っていると keyCode が 229 になるので、キーの場所から決める
function vkOf(e) {
  var m = /^(?:Key([A-Z])|Digit([0-9]))$/.exec(e.code), k = { Space: 32, Enter: 13, Escape: 27, Tab: 9 };
  return m ? (m[1] || m[2]).charCodeAt(0) : k[e.code] || e.keyCode;
}
function key(e, msg, lp) {
  if (e.ctrlKey || e.altKey || e.metaKey || /^F\d+$/.test(e.key)) return;   // ブラウザーの操作に任せる
  e.preventDefault(); wakeAudio();
  post(msg, vkOf(e), lp);
}
canvas.addEventListener('keydown', function (e) { key(e, 0x100, e.repeat ? 0x40000001 : 1); });
canvas.addEventListener('keyup', function (e) { key(e, 0x101, 0xc0000001); });
canvas.addEventListener('blur', function () { buttons = 0; post(8, 0, 0); });
canvas.addEventListener('focus', function () { post(7, 0, 0); });

GUI.start = function () {
  canvas.focus();
  try { run(JSRT_MAIN); } catch (e) { if (e !== PUMP) stop(e); return; }
  GUI.quit(HOST_OVERRIDE.exitCode());   // メッセージを待たずに終わった
};
})();
