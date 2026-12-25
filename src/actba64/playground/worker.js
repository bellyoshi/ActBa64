// ActBa64 プレイグラウンドの Worker。コンパイラー用とプログラム実行用の両方に使う
// ページが「メモリーの設定 + このファイル + actba64 -js の出力」をつないで 1 つの Worker にする。
// （file:// では Worker の中からページの Blob を importScripts できないため）
'use strict';
var JSRT_NORUN = true, HOST_OVERRIDE;
(function () {
var vfs = {};        // 小文字・/ 区切りの絶対パス → Uint8Array
var argv = [];
var input = null;    // { lines: [...] } か { sab: Int32Array, bytes: Uint8Array }
var pending = [], pendingSize = 0, lastPost = 0;
var stdinRest = new Uint8Array(0);
var exitCode = 0;
var SCREEN = { cols: 120, rows: 30 };   // Cls / Locate の画面。page.html の ROWS と合わせる

function flush() {
  if (pending.length === 0) return;
  postMessage({ type: 'out', chunks: pending });
  pending = []; pendingSize = 0; lastPost = Date.now();
}
function emit(bytes) {
  pending.push(bytes); pendingSize += bytes.length;
  if (pendingSize > 65536 || Date.now() - lastPost > 50) flush();
}
function norm(name) {
  var s = name.replace(/\\/g, '/').toLowerCase();
  if (!/^[a-z]:\//.test(s)) s = 'c:/work/' + s.replace(/^\/+/, '');
  var out = [];
  s.split('/').forEach(function (p) { if (p === '..') out.pop(); else if (p !== '.' && p !== '') out.push(p); });
  return out.join('/');
}
// 1 行もらうまで待つ。先に書いてある入力がなくなれば null（EOF）
function readLine() {
  if (input.lines) return input.lines.length ? input.lines.shift() : null;
  flush();
  postMessage({ type: 'input' });
  Atomics.wait(input.sab, 0, 0);
  var n = Atomics.load(input.sab, 1);
  Atomics.store(input.sab, 0, 0);
  return new TextDecoder().decode(input.bytes.slice(0, n));
}

function makeHost() {
  var fds = {}, next = 10;
  return {
    args: function () { return argv; },
    exePath: function () { return 'C:\\actba64\\actba64.exe'; },
    cwd: function () { return 'C:\\work'; },
    write: function (fd, bytes) { emit(bytes); },
    screen: function () { return SCREEN; },
    open: function (name, write) {
      var k = norm(name);
      if (write) vfs[k] = new Uint8Array(0); else if (!vfs[k]) return -1;
      fds[next] = { key: k, pos: 0, chunks: [] };
      return next++;
    },
    read: function (fd, buf, n) {
      if (fd === 0) {
        if (stdinRest.length === 0) {
          var line = readLine();
          if (line === null) return 0;
          stdinRest = new TextEncoder().encode(line + '\r\n');
          emit(stdinRest);   // 端末と同じく、打った行を画面にも出す
        }
        var m = Math.min(n, stdinRest.length);
        buf.set(stdinRest.subarray(0, m));
        stdinRest = stdinRest.subarray(m);
        return m;
      }
      var f = fds[fd], d = vfs[f.key], k = Math.min(n, d.length - f.pos);
      buf.set(d.subarray(f.pos, f.pos + k)); f.pos += k;
      return k;
    },
    writeFd: function (fd, bytes) { fds[fd].chunks.push(bytes); return bytes.length; },
    close: function (fd) {
      var f = fds[fd]; delete fds[fd];
      if (!f || f.chunks.length === 0) return;
      var size = f.chunks.reduce(function (a, c) { return a + c.length; }, 0), all = new Uint8Array(size), p = 0;
      f.chunks.forEach(function (c) { all.set(c, p); p += c.length; });
      vfs[f.key] = all;
    },
    size: function (fd) { return vfs[fds[fd].key].length; },
    attr: function (name) {
      var k = norm(name);
      if (vfs[k]) return 128;
      return Object.keys(vfs).some(function (p) { return p.indexOf(k + '/') === 0; }) ? 16 : -1;
    },
    remove: function (name) { return delete vfs[norm(name)]; },
    sleep: function (ms) {
      flush();
      if (input && input.sab) { Atomics.wait(input.sab, 2, 0, ms); return; }
      for (var end = Date.now() + ms; Date.now() < end;) { }
    },
    exit: function (code) { exitCode = code; }
  };
}

function runMain() {
  exitCode = 0;
  try { run(JSRT_MAIN); } catch (e) { flush(); return { code: -1, error: String(e && e.message || e) }; }
  flush();
  return { code: exitCode, error: null };
}

onmessage = function (ev) {
  var m = ev.data, r;
  if (m.type === 'initCompiler') {
    Object.keys(m.files).forEach(function (k) { vfs[norm('C:/actba64/' + k)] = new TextEncoder().encode(m.files[k]); });
    postMessage({ type: 'ready' });
  } else if (m.type === 'compile') {
    vfs[norm('main.abp')] = new TextEncoder().encode(m.source);
    delete vfs[norm('main.js')];
    argv = ['main.abp', '-js', '-X', '-o', 'main.js'];
    r = runMain();
    postMessage({ type: 'compiled', js: vfs[norm('main.js')] || null, code: r.code, error: r.error });
  } else if (m.type === 'run') {
    input = m.sab ? { sab: new Int32Array(m.sab, 0, 4), bytes: new Uint8Array(m.sab, 16) } : { lines: m.lines };
    r = runMain();
    postMessage({ type: 'done', code: r.code, error: r.error });
  }
};
HOST_OVERRIDE = makeHost();
})();
