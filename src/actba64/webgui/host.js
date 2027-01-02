// 窓のプログラムをブラウザーで動かすための、ファイル・音・土台。gdi.js と window.js より先に読む
// ファイルは localStorage に置く。使えないとき（容量や設定）は、ページを閉じるまでメモリーに置く
'use strict';
var JSRT_NORUN = true, JSRT_MEM = 256 * 1048576, JSRT_STACK = 16 * 1048576;
// 使うページが替えられるもの（playground は、自分のページの側でファイルを預かり、終わりとエラーを受け取る）
var GUI = {
  name: 'app',
  files: {},   // プログラムに付いてくるファイル（画像など）。exe のフォルダーからの名前 → base64。読むだけ
  notice: function (s) { console.warn(s); },
  store: {
    get: function (k) { return localStorage.getItem(k); },
    set: function (k, s) { localStorage.setItem(k, s); },
    remove: function (k) { localStorage.removeItem(k); }
  },
  write: function (bytes) { console.log(new TextDecoder().decode(bytes)); },
  error: function (e) { GUI.notice('エラーで止まりました: ' + (e && e.message || e) + '　ページを読み直してください。'); },
  quit: function (code) { }
};

var HOST_OVERRIDE = (function () {
  var memory = {}, fds = {}, next = 10, exitCode = 0;
  function norm(name) {
    var s = name.replace(/\\/g, '/').toLowerCase(), out = [];
    if (!/^[a-z]:\//.test(s)) s = 'c:/app/' + s.replace(/^\/+/, '');
    s.split('/').forEach(function (p) { if (p === '..') out.pop(); else if (p !== '.' && p !== '') out.push(p); });
    return 'actba64/' + GUI.name + '/' + out.join('/');
  }
  function bundled(k) {
    var dir = 'actba64/' + GUI.name + '/c:/app/';
    var f = Object.keys(GUI.files).find(function (n) { return dir + n.toLowerCase() === k; });
    return f === undefined ? null : memory[k] = { time: 0, data: atob(GUI.files[f]) };
  }
  // { time: 書いた日時, data: 1 文字 1 バイトの文字列 } か null
  function load(name) {
    var k = norm(name), s = null;
    if (memory[k]) return memory[k];
    try { s = GUI.store.get(k); } catch (e) { /* 記録は無いものとする */ }
    try { return s === null ? bundled(k) : JSON.parse(s); } catch (e) { return null; }
  }
  function save(name, data) {
    var k = norm(name), f = { time: Date.now(), data: data };
    try { GUI.store.set(k, JSON.stringify(f)); delete memory[k]; } catch (e) {
      memory[k] = f;
      GUI.notice('このブラウザーには記録を残せません。ページを閉じると、記録は消えます。');
    }
  }
  return {
    args: function () { return []; },
    exePath: function () { return 'C:\\app\\' + GUI.name + '.exe'; },
    cwd: function () { return 'C:\\app'; },
    write: function (fd, bytes) { GUI.write(bytes); },
    open: function (name, write, keep) {
      var f = load(name);
      if (!write && !f) return -1;
      if (write && !(keep && f)) { f = { data: '' }; save(name, ''); }
      fds[next] = { name: name, write: write, pos: 0, data: f.data };
      return next++;
    },
    read: function (fd, buf, n) {
      var f = fds[fd];
      if (!f) return 0;
      var m = Math.max(0, Math.min(n, f.data.length - f.pos));
      for (var i = 0; i < m; i++) buf[i] = f.data.charCodeAt(f.pos + i);
      f.pos += m;
      return m;
    },
    writeFd: function (fd, bytes) {
      var f = fds[fd], s = '';
      if (!f.write) return 0;
      for (var i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
      f.data = f.data.slice(0, f.pos).padEnd(f.pos, '\0') + s + f.data.slice(f.pos + s.length);
      f.pos += s.length;
      return s.length;
    },
    seek: function (fd, off, from) {
      var f = fds[fd], p = off + (from === 1 ? f.pos : from === 2 ? f.data.length : 0);
      return p < 0 ? -1 : (f.pos = p);
    },
    close: function (fd) { var f = fds[fd]; delete fds[fd]; if (f && f.write) save(f.name, f.data); },
    size: function (fd) { return fds[fd].data.length; },
    attr: function (name) { return load(name) ? 128 : /^actba64\/[^/]*\/(c:|c:\/app)$/.test(norm(name)) ? 16 : -1; },
    mtime: function (name) { var f = load(name); return f ? f.time : 0; },
    remove: function (name) {
      if (!load(name)) return false;
      delete memory[norm(name)];
      try { GUI.store.remove(norm(name)); } catch (e) { /* メモリーの分だけ消えればよい */ }
      return true;
    },
    screen: function () { return null; },
    exit: function (code) { exitCode = code; },
    exitCode: function () { return exitCode; }
  };
})();
