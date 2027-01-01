// ActBa64 プレイグラウンドの Worker。コンパイラー用とプログラム実行用の両方に使う
// ページが「メモリーの設定 + このファイル + actba64 -js / -wasm の出力」をつないで 1 つの Worker にする。
// （file:// では Worker の中からページの Blob を importScripts できないため）
'use strict';
var JSRT_NORUN = true, HOST_OVERRIDE;
(function () {
var vfs = {};        // 小文字・/ 区切りの絶対パス → Uint8Array
var argv = [];
var input = null;    // { lines: [...] } か { sab: Int32Array, bytes: Uint8Array }
var pending = [], pendingSize = 0, lastPost = 0;
var stdinRest = new Uint8Array(0);
var keys = '';
var exitCode = 0;
var sources = [];    // コンパイルするソース（vfs の名前）
var SCREEN = { cols: 120, rows: 30 };   // Cls / Locate の画面。page.js の ROWS と合わせる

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
    open: function (name, write, keep) {
      var k = norm(name), old = vfs[k];
      if (!write && !old) return -1;
      if (!write || !keep || !old) old = write ? new Uint8Array(0) : old;
      // buf は len より長いことがある（書き足すたびに作り直さないため）。閉じるときに vfs へ入れる
      fds[next] = { key: k, pos: 0, write: write, buf: old, len: old.length };
      if (write && !vfs[k]) vfs[k] = old;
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
      var f = fds[fd], k = Math.max(0, Math.min(n, f.len - f.pos));
      buf.set(f.buf.subarray(f.pos, f.pos + k)); f.pos += k;
      return k;
    },
    writeFd: function (fd, bytes) {
      var f = fds[fd], end = f.pos + bytes.length;
      if (!f.write) return 0;
      if (!f.own || end > f.buf.length) {
        var b = new Uint8Array(Math.max(end, f.len * 2, 256));
        b.set(f.buf.subarray(0, f.len)); f.buf = b; f.own = true;
      }
      f.buf.set(bytes, f.pos); f.pos = end; f.len = Math.max(f.len, end);
      return bytes.length;
    },
    seek: function (fd, off, from) {
      var f = fds[fd], p = off + (from === 1 ? f.pos : from === 2 ? f.len : 0);
      return p < 0 ? -1 : (f.pos = p);
    },
    close: function (fd) {
      var f = fds[fd]; delete fds[fd];
      if (!f || !f.write) return;
      vfs[f.key] = f.buf.slice(0, f.len);
      if (input) postMessage({ type: 'file', key: f.key, data: vfs[f.key] });   // ページが覚えて、次の実行に渡す
    },
    closeAll: function () { Object.keys(fds).forEach(function (fd) { HOST_OVERRIDE.close(fd); }); },
    size: function (fd) { return fds[fd].len; },
    attr: function (name) {
      var k = norm(name);
      if (vfs[k]) return 128;
      return Object.keys(vfs).some(function (p) { return p.indexOf(k + '/') === 0; }) ? 16 : -1;
    },
    remove: function (name) {
      var k = norm(name);
      if (!vfs[k]) return false;
      delete vfs[k];
      if (input) postMessage({ type: 'file', key: k, data: null });
      return true;
    },
    getch: function () {
      if (input.lines) {   // 先に書いてある入力を、1 文字ずつ押したことにする
        while (keys === '' && input.lines.length) keys = input.lines.shift();
        if (keys === '') throw new Error('キーの入力が足りません。「Input に渡す入力」に、押すキーを続けて書いてください。');
        var c = keys.charCodeAt(0); keys = keys.slice(1);
        return c;
      }
      flush();
      postMessage({ type: 'key' });
      Atomics.wait(input.sab, 0, 0);
      var code = Atomics.load(input.sab, 1);
      Atomics.store(input.sab, 0, 0);
      return code;
    },
    // メモ帳だけ。窓は出せないので、開くファイルの中身を画面に出す
    shell: function (file, params) {
      var name = params.replace(/^\s*"?|"?\s*$/g, ''), d = vfs[norm(name)];
      if (!/(^|[\\/])notepad(\.exe)?$/i.test(file) || !d) return 2;
      emit(new TextEncoder().encode('\r\n―― メモ帳: ' + name + ' ――\r\n'));
      emit(d);
      emit(new TextEncoder().encode('\r\n――――――――\r\n'));
      return 42;
    },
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
  try { run(JSRT_MAIN); } catch (e) { HOST_OVERRIDE.closeAll(); flush(); return { code: -1, error: String(e && e.message || e) }; }
  HOST_OVERRIDE.closeAll();
  flush();
  return { code: exitCode, error: null };
}

onmessage = function (ev) {
  var m = ev.data, r;
  if (m.type === 'initCompiler') {
    Object.keys(m.files).forEach(function (k) { vfs[norm('C:/actba64/' + k)] = new TextEncoder().encode(m.files[k]); });
    postMessage({ type: 'ready' });
  } else if (m.type === 'compile') {
    sources.forEach(function (k) { delete vfs[k]; });   // 前のサンプルのファイルを #include できてしまわないように
    sources = Object.keys(m.files).map(function (f) { vfs[norm(f)] = new TextEncoder().encode(m.files[f]); return norm(f); });
    delete vfs[norm('main.js')];
    argv = ['main.abp'].concat(m.options || [], ['-js', '-X', '-o', 'main.js']);   // options は playground-n88 の -pN88 / -pAB2
    r = runMain();
    postMessage({ type: 'compiled', js: vfs[norm('main.js')] || null, code: r.code, error: r.error });
  } else if (m.type === 'run') {
    input = m.sab ? { sab: new Int32Array(m.sab, 0, 4), bytes: new Uint8Array(m.sab, 16) } : { lines: m.lines };
    Object.keys(m.files || {}).forEach(function (k) { vfs[k] = m.files[k]; });
    r = runMain();
    postMessage({ type: 'done', code: r.code, error: r.error });
  }
};
HOST_OVERRIDE = makeHost();
})();
