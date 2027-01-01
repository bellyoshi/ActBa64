// ---- actba64_jsrt.js : actba64 -js の実行時ライブラリー ----
// actba64 -js / -wasm がこのファイルをそのまま出力の先頭近くに入れる。
// メモリーは 1 つの ArrayBuffer。アドレス 0 から HEAPB までは大域変数と文字列、
// HEAPB からヒープ、いちばん上の STKSIZE バイトがスタック。
var MEMSIZE = typeof JSRT_MEM !== 'undefined' ? JSRT_MEM : 768 * 1024 * 1024;
var STKSIZE = typeof JSRT_STACK !== 'undefined' ? JSRT_STACK : 64 * 1024 * 1024;
// -wasm の出力では、wasm の中からも同じメモリーを使う（大きさは 64 KB の倍数）
var WMEM = typeof JSRT_WASM !== 'undefined' ? new WebAssembly.Memory({ initial: MEMSIZE / 65536, maximum: MEMSIZE / 65536 }) : null;
var MEM = WMEM ? WMEM.buffer : new ArrayBuffer(MEMSIZE);
var U8 = new Uint8Array(MEM);
var I32 = new Int32Array(MEM);
var STKTOP = MEMSIZE - 64;
var SPLIM = MEMSIZE - STKSIZE;
var HEAPEND = SPLIM - 4096;

// レジスター（64 ビットを下位 / 上位の 32 ビットずつ）とフラグ
var ax = 0, ah = 0, cx = 0, ch = 0, dx = 0, dh = 0, r8 = 0, r8h = 0, r9 = 0, r9h = 0;
var sp = 0, bp = 0, x0 = 0, HI = 0;
var zf = false, lt = false, ltu = false;
var A = [];
var CT = [];

function bad(what) { throw new Error('actba64 -js: unsupported ' + what); }
function stkovf() { throw new Error('actba64 -js: stack overflow'); }

function ld32(a) {
  if ((a & 3) === 0) return I32[a >> 2];
  return U8[a] | (U8[a + 1] << 8) | (U8[a + 2] << 16) | (U8[a + 3] << 24);
}
function st32(a, v) {
  if ((a & 3) === 0) { I32[a >> 2] = v; return; }
  U8[a] = v; U8[a + 1] = v >> 8; U8[a + 2] = v >> 16; U8[a + 3] = v >> 24;
}

// ---- 64 ビットの整数（結果の上位は HI）----
var TWO32 = 4294967296;
function add64(al, ah_, bl, bh) {
  var lo = (al >>> 0) + (bl >>> 0);
  HI = (ah_ + bh + (lo > 4294967295 ? 1 : 0)) | 0;
  return lo | 0;
}
function sub64(al, ah_, bl, bh) {
  var lo = (al >>> 0) - (bl >>> 0);
  HI = (ah_ - bh - (lo < 0 ? 1 : 0)) | 0;
  return lo | 0;
}
function mul64(al, ah_, bl, bh) {
  var a0 = al & 0xffff, a1 = al >>> 16, b0 = bl & 0xffff, b1 = bl >>> 16;
  var p00 = a0 * b0, p01 = a0 * b1, p10 = a1 * b0, p11 = a1 * b1;
  var mid = (p00 >>> 16) + (p01 & 0xffff) + (p10 & 0xffff);
  var lo = ((mid & 0xffff) << 16) | (p00 & 0xffff);
  var hi = p11 + (p01 >>> 16) + (p10 >>> 16) + Math.floor(mid / 65536);
  HI = (hi + Math.imul(al, bh) + Math.imul(ah_, bl)) | 0;
  return lo | 0;
}
function shl64(lo, hi, n) {
  if (n === 0) { HI = hi; return lo; }
  if (n < 32) { HI = (hi << n) | (lo >>> (32 - n)); return lo << n; }
  HI = lo << (n - 32); return 0;
}
function sar64(lo, hi, n) {
  if (n === 0) { HI = hi; return lo; }
  if (n < 32) { HI = hi >> n; return (lo >>> n) | (hi << (32 - n)); }
  HI = hi >> 31; return hi >> (n - 32);
}
function shr64(lo, hi, n) {
  if (n === 0) { HI = hi; return lo; }
  if (n < 32) { HI = hi >>> n; return ((lo >>> n) | (hi << (32 - n))) | 0; }
  HI = 0; return (hi >>> (n - 32)) | 0;
}
function cmp64(al, ah_, bl, bh) {
  var ul = (al >>> 0) < (bl >>> 0);
  zf = al === bl && ah_ === bh;
  lt = ah_ < bh || (ah_ === bh && ul);
  ltu = (ah_ >>> 0) < (bh >>> 0) || (ah_ === bh && ul);
}
// 64 ビットを数に（2^53 を超えると不正確）
function n64(lo, hi) { return hi * TWO32 + (lo >>> 0); }
function u64(lo, hi) { return (hi >>> 0) * TWO32 + (lo >>> 0); }
// 数（整数）を 64 ビットに。下位を返し、上位は HI
function fromN(v) {
  if (v >= 0) { var h = Math.floor(v / TWO32); HI = h | 0; return (v - h * TWO32) | 0; }
  var lo = fromN(-v); return sub64(0, 0, lo, HI);
}
function divbyzero() { throw new Error('actba64 -js: integer division by zero'); }
function divu32() {
  var d = cx >>> 0; if (d === 0) divbyzero();
  var n = (dx >>> 0) * TWO32 + (ax >>> 0);
  var q = Math.floor(n / d), r = n - q * d;
  if (r < 0) { q--; r += d; } else if (r >= d) { q++; r -= d; }
  ax = q | 0; ah = 0; dx = r | 0; dh = 0;
}
function idiv32() {
  if (cx === 0) divbyzero();
  var q = Math.trunc(ax / cx), r = ax % cx;
  ax = q | 0; ah = 0; dx = r | 0; dh = 0;
}
// 符号なし 64 ビットの割り算（1 ビットずつ引く）。商の下位を返し、上位は HI、余りは RLO / RHI
var RLO = 0, RHI = 0;
function udivmod64(al, ah_, bl, bh) {
  var ql = 0, qh = 0, rl = 0, rh = 0;
  for (var i = 63; i >= 0; i--) {
    rh = (rh << 1) | (rl >>> 31); rl = rl << 1;
    var bit = i >= 32 ? (ah_ >>> (i - 32)) & 1 : (al >>> i) & 1;
    rl = rl | bit;
    var ge = (rh >>> 0) > (bh >>> 0) || ((rh >>> 0) === (bh >>> 0) && (rl >>> 0) >= (bl >>> 0));
    if (ge) {
      rl = sub64(rl, rh, bl, bh); rh = HI;
      if (i >= 32) qh = qh | (1 << (i - 32)); else ql = ql | (1 << i);
    }
  }
  RLO = rl; RHI = rh; HI = qh; return ql;
}
function idiv64() {
  if (cx === 0 && ch === 0) divbyzero();
  var a = n64(ax, ah), b = n64(cx, ch);
  if (Math.abs(a) < 9007199254740992 && Math.abs(b) < 9007199254740992) {
    var q = Math.trunc(a / b), r = a - q * b;
    if (r !== 0 && (r < 0) !== (a < 0)) { if ((b < 0) === (a < 0)) { q--; r += b; } else { q++; r -= b; } }
    if (Math.abs(r) >= Math.abs(b)) { if ((b < 0) === (a < 0)) { q++; r -= b; } else { q--; r += b; } }
    ax = fromN(q); ah = HI; dx = fromN(r); dh = HI; return;
  }
  var na = ah < 0, nb = ch < 0;
  var al = ax, ahh = ah, bl = cx, bh = ch;
  if (na) { al = sub64(0, 0, al, ahh); ahh = HI; }
  if (nb) { bl = sub64(0, 0, bl, bh); bh = HI; }
  var ql = udivmod64(al, ahh, bl, bh), qh = HI, rl = RLO, rh = RHI;
  if (na !== nb) { ql = sub64(0, 0, ql, qh); qh = HI; }
  if (na) { rl = sub64(0, 0, rl, rh); rh = HI; }
  ax = ql; ah = qh; dx = rl; dh = rh;
}
function divu64() {
  if (cx === 0 && ch === 0) divbyzero();
  var a = u64(ax, ah), b = u64(cx, ch);
  if (a < 9007199254740992 && b < 9007199254740992) {
    var q = Math.floor(a / b), r = a - q * b;
    if (r < 0) { q--; r += b; } else if (r >= b) { q++; r -= b; }
    ax = fromN(q); ah = HI; dx = fromN(r); dh = HI; return;
  }
  ax = udivmod64(ax, ah, cx, ch); ah = HI; dx = RLO; dh = RHI;
}

// ---- 浮動小数点（rax に IEEE のビットで持つ）----
var SB = new ArrayBuffer(8), SF = new Float64Array(SB), SI = new Int32Array(SB), SF32 = new Float32Array(SB);
function dbl(lo, hi) { SI[0] = lo; SI[1] = hi; return SF[0]; }
function setd(x) { SF[0] = x; ax = SI[0]; ah = SI[1]; }
function f32b(x) { SF32[0] = x; return SI[0]; }
function f32v(b) { SI[0] = b; return SF32[0]; }
function d2i32(x) {
  if (x !== x || x >= 2147483648 || x <= -2147483649) return -2147483648;
  return Math.trunc(x) | 0;
}
function d2i64(x) {
  if (x !== x || x >= 9223372036854775808 || x < -9223372036854775808) { HI = -2147483648; return 0; }
  return fromN(Math.trunc(x));
}
function d2u64(x) {
  if (x >= 9223372036854775808) { var lo = d2i64(x - 9223372036854775808); HI = HI ^ -2147483648; return lo; }
  return d2i64(x);
}
function ucomisd(a, b) {
  var un = a !== a || b !== b;
  zf = un || a === b; ltu = un || a < b; lt = false;
}

// 関数ポインター
function callp(addr) {
  if (WMEM) { callpWasm(addr); return; }
  var lab = (addr - CODEB) / 16;
  var f = CT[lab];
  if (!f) throw new Error('actba64 -js: bad call target ' + addr);
  f(lab);
}

// ---- API の引数と戻り値 ----
// 0〜3 番の引数は rcx・rdx・r8・r9 そのもの（API の代わりの関数は、関数を呼ばずに cx などを直に読む）
function argL(i) {
  if (i === 0) return cx; if (i === 1) return dx; if (i === 2) return r8; if (i === 3) return r9;
  return ld32(sp + 8 * i);
}
function argH(i) {
  if (i === 0) return ch; if (i === 1) return dh; if (i === 2) return r8h; if (i === 3) return r9h;
  return ld32(sp + 8 * i + 4);
}
function ret32(v) { ax = v | 0; ah = 0; }
function retS(v) { ax = v | 0; ah = ax >> 31; }

// メモリーの文字列
function cstr(p) {
  var s = '';
  if (p === 0) return s;
  while (U8[p] !== 0) { s += String.fromCharCode(U8[p]); p++; }
  return s;
}
function cstrlen(p) { var n = 0; while (U8[p + n] !== 0) n++; return n; }
function putBytesZ(p, s) { for (var i = 0; i < s.length; i++) U8[p + i] = s.charCodeAt(i) & 255; U8[p + s.length] = 0; }
// UTF-8 のバイト列（JS の文字列は 1 文字 1 バイト）と普通の JS 文字列
// UTF-8 のバイト列（1 文字 1 バイトの文字列か配列）と JS の文字列（UTF-16）。Buffer を使わずに書く
function utf8Decode(b, n) {
  var s = '', i = 0;
  while (i < n) {
    var c = b[i];
    if (c < 0x80) { s += String.fromCharCode(c); i++; continue; }
    var k = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : c >= 0xc0 ? 1 : 0;
    if (k === 0 || i + k >= n) { s += '\ufffd'; i++; continue; }
    var cp = c & (0x3f >> k), ok = true;
    for (var j = 1; j <= k; j++) { var d = b[i + j]; if ((d & 0xc0) !== 0x80) { ok = false; break; } cp = cp * 64 + (d & 0x3f); }
    if (!ok) { s += '\ufffd'; i++; continue; }
    if (cp >= 0x10000) { cp -= 0x10000; s += String.fromCharCode(0xd800 + (cp >> 10), 0xdc00 + (cp & 0x3ff)); }
    else s += String.fromCharCode(cp);
    i += k + 1;
  }
  return s;
}
function utf8Encode(s) {
  var out = [];
  for (var i = 0; i < s.length; i++) {
    var c = s.charCodeAt(i);
    if (c >= 0xd800 && c < 0xdc00 && i + 1 < s.length) { var d = s.charCodeAt(i + 1); if (d >= 0xdc00 && d < 0xe000) { c = 0x10000 + ((c - 0xd800) << 10) + (d - 0xdc00); i++; } }
    if (c < 0x80) out.push(c);
    else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 63));
    else if (c < 0x10000) out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    else out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  return out;
}
function bytesToLatin1(b) { var s = ''; for (var i = 0; i < b.length; i++) s += String.fromCharCode(b[i]); return s; }
function latin1ToStr(s) { var b = []; for (var i = 0; i < s.length; i++) b.push(s.charCodeAt(i) & 255); return utf8Decode(b, b.length); }
function strToLatin1(s) { return bytesToLatin1(utf8Encode(s)); }

// ---- ヒープ ----
// 塊の前の 16 バイトに [種類, 頼まれた大きさ, 塊の大きさ, 使用中なら 1]。HeapWalk は HEAPB から塊の大きさずつたどる。種類は小さい塊なら 16 バイト単位の番号、大きい塊は -1
// 小さい塊（4 KB まで）は大きさごとの空きリスト。大きい塊はアドレス順の空きリストから最初に合うものを取り、
// 返すときは隣と合わせる。いちばん上の塊が空けばヒープの天井を下げる
var heapTop = 0, liveBytes = 0, allocCalls = 0;
var smallFree = [];
var bigFree = [];   // [addr, size, addr, size, ...]（アドレス順。addr は塊の頭 = ヘッダーの位置）
var SMALL_MAX = 4096;
function hdrSet(h, kind, n, size) { var i = h >> 2; I32[i] = kind; I32[i + 1] = n; I32[i + 2] = size; I32[i + 3] = 1; }
function hdrFree(h, size) { var i = h >> 2; I32[i + 2] = size; I32[i + 3] = 0; }
function heapOom(n) { throw new Error('actba64 -js: out of memory (heap) top=' + heapTop + ' ask=' + n + ' live=' + liveBytes); }
function bump(size, n) {
  if (heapTop + size > HEAPEND) heapOom(n);
  var h = heapTop; heapTop += size; return h;
}
function halloc(n, zero) {
  if (n < 1) n = 1;
  var size = ((n + 15) & ~15) + 16, h, p;
  allocCalls++;
  if (size <= SMALL_MAX) {
    var k = size >> 4, fl = smallFree[k];
    if (fl && fl.length > 0) h = fl.pop(); else h = bump(size, n);
    hdrSet(h, k, n, size);
  } else {
    h = -1;
    for (var i = 0; i < bigFree.length; i += 2) {
      if (bigFree[i + 1] >= size) {
        h = bigFree[i];
        var rest = bigFree[i + 1] - size;
        if (rest >= SMALL_MAX) { bigFree[i] = h + size; bigFree[i + 1] = rest; hdrFree(h + size, rest); }
        else { size = bigFree[i + 1]; bigFree.splice(i, 2); }
        break;
      }
    }
    if (h < 0) h = bump(size, n);
    hdrSet(h, -1, n, size);
  }
  p = h + 16;
  if (zero) U8.fill(0, p, h + size);
  liveBytes += size;
  return p;
}
function bigInsert(h, size) {
  var lo = 0, hi = bigFree.length >> 1;
  while (lo < hi) { var mid = (lo + hi) >> 1; if (bigFree[2 * mid] < h) lo = mid + 1; else hi = mid; }
  var i = 2 * lo;
  // 後ろと合わせる
  if (i < bigFree.length && h + size === bigFree[i]) { size += bigFree[i + 1]; bigFree.splice(i, 2); }
  // 前と合わせる
  if (i >= 2 && bigFree[i - 2] + bigFree[i - 1] === h) { h = bigFree[i - 2]; size += bigFree[i - 1]; bigFree.splice(i - 2, 2); i -= 2; }
  if (h + size === heapTop) { heapTop = h; return; }
  hdrFree(h, size);
  bigFree.splice(i, 0, h, size);
}
function hfree(p) {
  if (p === 0) return;
  var h = p - 16, k = I32[h >> 2], size = I32[(h >> 2) + 2];
  liveBytes -= size;
  if (k >= 0) {
    hdrFree(h, size);
    if (!smallFree[k]) smallFree[k] = [];
    smallFree[k].push(h);
  } else bigInsert(h, size);
}
// PROCESS_HEAP_ENTRY の番地 e を次の塊に進める。終わりなら 0
function hwalk(e) {
  var p = I32[e >> 2], h = HEAPB;
  if (p !== 0) { h = p - 16; h += I32[(h >> 2) + 2]; }
  if (h >= heapTop) return 0;
  var i = h >> 2;
  I32[e >> 2] = h + 16; I32[(e >> 2) + 1] = 0;
  I32[(e >> 2) + 2] = I32[i + 1];
  I32[(e >> 2) + 3] = (I32[i + 3] !== 0 ? 4 : 0) << 16;
  return 1;
}
function hsize(p) { return I32[((p - 16) >> 2) + 1]; }
function hrealloc(p, n, zero) {
  if (p === 0) return halloc(n, zero);
  var h = p - 16, cap = I32[(h >> 2) + 2] - 16, old = I32[(h >> 2) + 1];
  if (n <= cap) {
    if (zero && n > old) U8.fill(0, p + old, p + n);
    I32[(h >> 2) + 1] = n; return p;
  }
  var q = halloc(n, zero);
  U8.copyWithin(q, p, p + old);
  hfree(p);
  return q;
}

// ---- ホスト（ファイルと出力）。node 用。ブラウザーでは HOST を差し替える ----
var HOST = typeof HOST_OVERRIDE !== 'undefined' ? HOST_OVERRIDE : typeof require !== 'function' ? null : (function () {
  var fs = require('fs'), path = require('path');
  var pos = {};   // 開いたファイルの、次に読み書きする位置
  return {
    args: function () { return process.argv.slice(2); },
    exePath: function () { return path.resolve(process.argv[1]).replace(/\.js$/i, '.exe'); },
    cwd: function () { return process.cwd(); },
    write: function (fd, bytes) { fs.writeSync(fd, bytes); },
    // keep: 書くために開くとき、今の中身を残す
    open: function (name, write, keep) {
      try {
        var fd = fs.openSync(name, !write ? 'r' : keep && fs.existsSync(name) ? 'r+' : 'w+');
        pos[fd] = 0; return fd;
      } catch (e) { return -1; }
    },
    read: function (fd, buf, n) {
      if (fd === 0) return fs.readSync(fd, buf, 0, n, null);
      var m = fs.readSync(fd, buf, 0, n, pos[fd]); pos[fd] += m; return m;
    },
    writeFd: function (fd, buf) { var m = fs.writeSync(fd, buf, 0, buf.length, pos[fd]); pos[fd] += m; return m; },
    // from: 0 = 先頭から、1 = 今の位置から、2 = 終わりから
    seek: function (fd, off, from) {
      var p = off + (from === 1 ? pos[fd] : from === 2 ? fs.fstatSync(fd).size : 0);
      return p < 0 ? -1 : (pos[fd] = p);
    },
    close: function (fd) { fs.closeSync(fd); },
    size: function (fd) { return fs.fstatSync(fd).size; },
    attr: function (name) {
      try { return fs.statSync(name).isDirectory() ? 16 : 128; } catch (e) { return -1; }
    },
    remove: function (name) { try { fs.unlinkSync(name); return true; } catch (e) { return false; } },
    mtime: function (name) { try { return Math.floor(fs.statSync(name).mtimeMs); } catch (e) { return 0; } },
    screen: function () { var o = process.stdout; return o.isTTY ? { cols: o.columns, rows: o.rows } : null; },
    exit: function (code) { process.exitCode = code; }
  };
})();

// ---- Windows API の代わり ----
var files = {};      // ハンドル → { fd }
var nextHandle = 0x100;
var lastError = 0;
var cmdLinePtr = 0;
var EXIT = { exit: true };
function exeName() { return HOST.exePath(); }
function quoteArg(a) { return /[\s"]/.test(a) || a === '' ? '"' + a + '"' : a; }

var W = {};
W.GetCommandLineA = function () {
  if (cmdLinePtr === 0) {
    var s = strToLatin1([exeName()].concat(HOST.args()).map(quoteArg).join(' '));
    cmdLinePtr = halloc(s.length + 1, true);
    putBytesZ(cmdLinePtr, s);
  }
  ret32(cmdLinePtr);
};
W.GetModuleFileNameA = function () {
  var buf = dx, n = r8;
  var s = strToLatin1(exeName());
  if (s.length + 1 > n) s = s.substring(0, n - 1);
  putBytesZ(buf, s);
  ret32(s.length);
};
W.GetModuleHandleA = W.GetModuleHandleW = function () { ret32(cx === 0 ? 0x400000 : 0); };
W.GetStdHandle = function () { var k = cx; ret32(k === -10 ? 0x10 : k === -11 ? 0x11 : 0x12); };
W.ExitProcess = function () { HOST.exit(cx); throw EXIT; };
W.GetLastError = function () { ret32(lastError); };
W.SetLastError = function () { lastError = cx; };
W.GetProcessHeap = function () { ret32(0x1000); };
W.HeapAlloc = function () { ret32(halloc(r8, (dx & 8) !== 0)); };
W.HeapFree = function () { hfree(r8); ret32(1); };
W.HeapReAlloc = function () { var p = r8; ret32(p === 0 ? 0 : hrealloc(p, r9, (dx & 8) !== 0)); };
W.HeapLock = W.HeapUnlock = function () { ret32(1); };
W.HeapWalk = function () { ret32(hwalk(dx)); };
W.HeapSize = function () { ret32(hsize(r8)); };
W.lstrlenA = function () { ret32(cstrlen(cx)); };
W.lstrcpyA = function () { var d = cx, s = dx, n = cstrlen(s); U8.copyWithin(d, s, s + n + 1); ret32(d); };
W.lstrcatA = function () { var d = cx, s = dx, n = cstrlen(s), e = d + cstrlen(d); U8.copyWithin(e, s, s + n + 1); ret32(d); };
W.lstrcmpA = function () { var a = cstr(cx), b = cstr(dx); ret32(a < b ? -1 : a > b ? 1 : 0); };
W.lstrcmpiA = function () { var a = cstr(cx).toLowerCase(), b = cstr(dx).toLowerCase(); ret32(a < b ? -1 : a > b ? 1 : 0); };
W.RtlMoveMemory = function () { var d = cx, s = dx, n = r8; U8.copyWithin(d, s, s + n); };
W.RtlZeroMemory = function () { var d = cx; U8.fill(0, d, d + dx); };
W.RtlFillMemory = function () { var d = cx; U8.fill(r8 & 255, d, d + dx); };
W.RtlCompareMemory = function () {
  var a = cx, b = dx, n = r8, i = 0;
  while (i < n && U8[a + i] === U8[b + i]) i++;
  ret32(i);
};
W.GetTickCount = function () { ret32(Date.now()); };
// 待つ。HOST.sleep があればそれを使う（ブラウザーでは、待つ前にたまった出力を出すため）
function sleepMs(ms) {
  if (HOST.sleep) { HOST.sleep(ms); return; }
  if (typeof SharedArrayBuffer !== 'undefined') { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms); return; }
  for (var end = Date.now() + ms; Date.now() < end;) { }
}
W.Sleep = function () { sleepMs(cx >>> 0); };
// Include の Sleep はメッセージを待つ形で待つ。JS にメッセージは無いので、眠って WAIT_TIMEOUT を返すだけ
W.MsgWaitForMultipleObjects = function () { sleepMs(r9 >>> 0); ret32(0x102); };
W.PeekMessageA = function () { ret32(0); };
W.GetLocalTime = function () {
  var p = cx, d = new Date();
  [d.getFullYear(), d.getMonth() + 1, d.getDay(), d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds(), d.getMilliseconds()]
    .forEach(function (v, i) { U8[p + 2 * i] = v; U8[p + 2 * i + 1] = v >> 8; });
};
W.GetConsoleOutputCP = function () { ret32(65001); };
W.SetConsoleOutputCP = function () { ret32(1); };
W.GetConsoleCP = function () { ret32(65001); };
W.SetConsoleCP = function () { ret32(1); };
W.GetACP = function () { ret32(65001); };
W.CreateFileA = function () {
  var name = latin1ToStr(cstr(cx)), access = dx >>> 0, disp = argL(4);
  var write = (access & 0x40000000) !== 0;
  var fd = HOST.open(name, write);
  if (fd < 0) { lastError = 2; ax = -1; ah = -1; return; }
  var h = nextHandle; nextHandle += 4;
  files[h] = { fd: fd };
  ret32(h);
};
W.CloseHandle = function () {
  var f = files[cx];
  if (f) { HOST.close(f.fd); files[cx] = null; }
  ret32(1);
};
W.GetFileSize = function () {
  var f = files[cx], hiP = dx;
  if (!f) { ret32(-1); return; }
  if (hiP) st32(hiP, 0);
  ret32(HOST.size(f.fd));
};
W.SetFilePointer = function () {
  var f = files[cx];
  ret32(f && HOST.seek ? HOST.seek(f.fd, dx | 0, r9) : -1);
};
W.ReadFile = function () {
  var h = cx, buf = dx, n = r8, outP = r9;
  var f = files[h];
  var got = 0;
  if (h === 0x10) f = { fd: 0 };
  if (f) { try { got = HOST.read(f.fd, U8.subarray(buf, buf + n), n); } catch (e) { got = 0; } }
  if (outP) st32(outP, got);
  ret32(f ? 1 : 0);
};
W.WriteFile = function () {
  var h = cx, buf = dx, n = r8, outP = r9;
  var bytes = U8.slice(buf, buf + n);
  if (h === 0x11) HOST.write(1, bytes);
  else if (h === 0x12) HOST.write(2, bytes);
  else { var f = files[h]; if (!f) { ret32(0); return; } HOST.writeFd(f.fd, bytes); }
  if (outP) st32(outP, n);
  ret32(1);
};
W.GetFileAttributesA = function () { ret32(HOST.attr(latin1ToStr(cstr(cx)))); };
W.DeleteFileA = function () { ret32(HOST.remove(latin1ToStr(cstr(cx))) ? 1 : 0); };
W.GetCurrentDirectoryA = function () {
  var n = cx, buf = dx, s = strToLatin1(HOST.cwd());
  if (s.length + 1 > n) { ret32(s.length + 1); return; }
  putBytesZ(buf, s); ret32(s.length);
};

W.GetFileType = function () { var h = cx; ret32(h >= 0x10 && h <= 0x12 ? 2 : files[h] ? 1 : 0); };
W.GetConsoleMode = function () { ret32(0); };

// 画面（Cls / Locate）。HOST.screen が返す大きさの画面へ、エスケープシーケンスで書く。
// 画面が無い（HOST.screen が無いか null を返す）ときは、出力をファイルへ向けたときの Windows と同じく失敗（0）を返す
function screenOf(h) { return h === 0x11 && HOST.screen ? HOST.screen() : null; }
function screenWrite(s) { HOST.write(1, new Uint8Array(utf8Encode(s))); }
// 文字の色。下の 4 ビットが文字、次の 4 ビットが背景（それぞれ 1 = 青、2 = 緑、4 = 赤、8 = 明るい）
var textAttr = 7;
var ANSI_COLOR = [0, 4, 2, 6, 1, 5, 3, 7];
W.SetConsoleTextAttribute = function () {
  var a = dx & 255, f = a & 15, b = a >> 4;
  if (!screenOf(cx)) { ret32(0); return; }
  textAttr = a;
  screenWrite(a === 7 ? '\x1b[0m' : '\x1b[' + ((f & 8 ? 90 : 30) + ANSI_COLOR[f & 7]) + ';' + ((b & 8 ? 100 : 40) + ANSI_COLOR[b & 7]) + 'm');
  ret32(1);
};
// キーを 1 つ待つ（msvcrt）。HOST.getch が無ければ標準入力から 1 バイト読む
W._getch = function () {
  if (HOST.getch) { ret32(HOST.getch()); return; }
  var b = new Uint8Array(1), n = 0;
  try { n = HOST.read(0, b, 1); } catch (e) { n = 0; }
  ret32(n ? b[0] : -1);
};
// 32 以下は失敗。何を開けるかは HOST.shell が決める
function shellExec(file, params) { ret32(HOST.shell ? HOST.shell(file, params) : 2); }
W.ShellExecuteA = function () { shellExec(latin1ToStr(cstr(r8)), latin1ToStr(cstr(r9))); };
W.ShellExecuteW = function () { shellExec(wstr(r8), wstr(r9)); };
function screenGoto(coord) { return '\x1b[' + ((coord >>> 16) + 1) + ';' + ((coord & 0xffff) + 1) + 'H'; }
// 大きさ（dwSize と srWindow、dwMaximumWindowSize）だけ入れる。今のカーソル位置は分からないので 0
W.GetConsoleScreenBufferInfo = function () {
  var s = screenOf(cx), p = dx;
  if (!s) { ret32(0); return; }
  [s.cols, s.rows, 0, 0, textAttr, 0, 0, s.cols - 1, s.rows - 1, s.cols, s.rows]
    .forEach(function (v, i) { U8[p + 2 * i] = v; U8[p + 2 * i + 1] = v >> 8; });
  ret32(1);
};
W.SetConsoleCursorPosition = function () {
  var s = screenOf(cx), c = dx;
  if (!s || (c & 0xffff) >= s.cols || (c >>> 16) >= s.rows) { ret32(0); return; }
  screenWrite(screenGoto(c));
  ret32(1);
};
W.FillConsoleOutputCharacterA = function () {
  var s = screenOf(cx), ch = dx & 255, c = r9, outP = argL(4);
  if (!s) { ret32(0); return; }
  var n = Math.min(r8 >>> 0, s.cols * s.rows - (c >>> 16) * s.cols - (c & 0xffff));
  if (n < 0) n = 0;
  if (ch === 32 && c === 0 && n === s.cols * s.rows) screenWrite('\x1b[2J');
  else {
    // カーソルは動かさない（ESC 7 で覚えて ESC 8 で戻す）
    var t = '\x1b7', x = c & 0xffff, y = c >>> 16, left = n;
    while (left > 0) {
      var m = Math.min(left, s.cols - x);
      t += screenGoto((y << 16) | x) + new Array(m + 1).join(String.fromCharCode(ch));
      left -= m; x = 0; y++;
    }
    screenWrite(t + '\x1b8');
  }
  if (outP) st32(outP, n);
  ret32(1);
};

// UTF-16 の文字列
function wstr(p) {
  var s = '';
  if (p === 0) return s;
  while (true) { var c = U8[p] | (U8[p + 1] << 8); if (c === 0) break; s += String.fromCharCode(c); p += 2; }
  return s;
}
function wstrlen(p) { var n = 0; while ((U8[p + 2 * n] | U8[p + 2 * n + 1]) !== 0) n++; return n; }
function putWZ(p, s) {
  for (var i = 0; i < s.length; i++) { var c = s.charCodeAt(i); U8[p + 2 * i] = c; U8[p + 2 * i + 1] = c >> 8; }
  U8[p + 2 * s.length] = 0; U8[p + 2 * s.length + 1] = 0;
}
var cmdLineWPtr = 0;
W.GetCommandLineW = function () {
  if (cmdLineWPtr === 0) {
    var s = [exeName()].concat(HOST.args()).map(quoteArg).join(' ');
    cmdLineWPtr = halloc(2 * s.length + 2, true);
    putWZ(cmdLineWPtr, s);
  }
  ret32(cmdLineWPtr);
};
W.GetModuleFileNameW = function () {
  var buf = dx, n = r8, s = exeName();
  if (s.length + 1 > n) s = s.substring(0, n - 1);
  putWZ(buf, s); ret32(s.length);
};
function openFile(name) {
  var access = dx >>> 0;
  var write = (access & 0x40000000) !== 0, disp = argL(4);
  if (disp === 3 && HOST.attr(name) === -1) { lastError = 2; ax = -1; ah = -1; return; }   // OPEN_EXISTING
  var fd = HOST.open(name, write, disp === 3 || disp === 4);   // 4 = OPEN_ALWAYS
  if (fd < 0) { lastError = 2; ax = -1; ah = -1; return; }
  var h = nextHandle; nextHandle += 4;
  files[h] = { fd: fd };
  ret32(h);
}
W.CreateFileA = function () { openFile(latin1ToStr(cstr(cx))); };
W.CreateFileW = function () { openFile(wstr(cx)); };
W.GetFileAttributesW = function () { ret32(HOST.attr(wstr(cx))); };
W.DeleteFileW = function () { ret32(HOST.remove(wstr(cx)) ? 1 : 0); };
W.GetCurrentDirectoryW = function () {
  var n = cx, buf = dx, s = HOST.cwd();
  if (s.length + 1 > n) { ret32(s.length + 1); return; }
  putWZ(buf, s); ret32(s.length);
};
// ファイルを名前で探す。1 つのファイル（かフォルダー）だけで、* と ? は使えない
// 書いた日時は HOST.mtime（1970 年からのミリ秒）。無ければ今
function findFile(name, putName) {
  var p = dx, attr, lo, hi, fd;
  if (/[*?]/.test(name)) throw new Error('actba64 -js: FindFirstFile does not support wildcards: ' + name);
  attr = HOST.attr(name);
  if (attr === -1) { lastError = 2; ax = -1; ah = -1; return; }
  U8.fill(0, p, p + 44);
  st32(p, attr);
  lo = fromN((HOST.mtime ? HOST.mtime(name) : Date.now()) + 11644473600000);   // FILETIME は 1601 年から 100 ナノ秒ごと
  lo = mul64(lo, HI, 10000, 0); hi = HI;
  [4, 12, 20].forEach(function (at) { st32(p + at, lo); st32(p + at + 4, hi); });
  fd = attr & 16 ? -1 : HOST.open(name, false);
  if (fd >= 0) { st32(p + 32, HOST.size(fd)); HOST.close(fd); }
  putName(p + 44, name.replace(/^.*[\\/]/, ''));
  ret32(0x900);
}
W.FindFirstFileA = function () { findFile(latin1ToStr(cstr(cx)), function (p, s) { putBytesZ(p, strToLatin1(s)); }); };
W.FindFirstFileW = function () { findFile(wstr(cx), putWZ); };
W.FindNextFileA = W.FindNextFileW = function () { lastError = 18; ret32(0); };
W.FindClose = function () { ret32(1); };
function ftimeMs(p) { return n64(udivmod64(ld32(p), ld32(p + 4), 10000, 0), HI) - 11644473600000; }
W.FileTimeToLocalFileTime = function () {
  var ms = ftimeMs(cx), out = dx, lo = fromN(ms - new Date(ms).getTimezoneOffset() * 60000 + 11644473600000);
  lo = mul64(lo, HI, 10000, 0);
  st32(out, lo); st32(out + 4, HI); ret32(1);
};
W.FileTimeToSystemTime = function () {
  var d = new Date(ftimeMs(cx)), p = dx;
  [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDay(), d.getUTCDate(), d.getUTCHours(), d.getUTCMinutes(), d.getUTCSeconds(), d.getUTCMilliseconds()]
    .forEach(function (v, i) { U8[p + 2 * i] = v; U8[p + 2 * i + 1] = v >> 8; });
  ret32(1);
};
W.GetFullPathNameW = function () {
  var name = wstr(cx).replace(/\//g, '\\'), cap = dx, buf = r8, part = r9, out = [], cwd = HOST.cwd().replace(/\//g, '\\');
  if (/^\\/.test(name)) name = cwd.slice(0, 2) + name;
  else if (!/^[A-Za-z]:/.test(name)) name = cwd + '\\' + name;
  name.split('\\').forEach(function (p, i, all) { if (p === '..') { if (out.length > 1) out.pop(); } else if (p !== '.' && (p !== '' || i === 0 || i === all.length - 1)) out.push(p); });
  name = out.length > 1 ? out.join('\\') : out[0] + '\\';
  if (name.length + 1 > cap) { ret32(name.length + 1); return; }
  putWZ(buf, name);
  if (part) { st32(part, buf + 2 * (name.lastIndexOf('\\') + 1)); st32(part + 4, 0); }
  ret32(name.length);
};
W.lstrlenW = function () { ret32(wstrlen(cx)); };
W.lstrcpyW = function () { var d = cx, s = dx, n = wstrlen(s); U8.copyWithin(d, s, s + 2 * n + 2); ret32(d); };
W.lstrcatW = function () { var d = cx, s = dx, n = wstrlen(s), e = d + 2 * wstrlen(d); U8.copyWithin(e, s, s + 2 * n + 2); ret32(d); };
// cp: 65001 (UTF-8) か 0 / 932 など。JS では UTF-8 と Latin-1 だけを区別する
var HAS_SJIS = typeof TextDecoder !== 'undefined';
function mbDecode(cp, bytes) {
  if (cp === 65001) return utf8Decode(bytes, bytes.length);
  if ((cp === 932 || cp === 0 || cp === 3) && HAS_SJIS) {
    try { return new TextDecoder('shift_jis').decode(bytes); } catch (e) { }
  }
  return bytesToLatin1(bytes);
}
function mbEncode(cp, s) {
  if (cp === 65001) return utf8Encode(s);
  if ((cp === 932 || cp === 0 || cp === 3) && HAS_SJIS) return sjisEncode(s);
  var b = []; for (var i = 0; i < s.length; i++) b.push(s.charCodeAt(i) & 255); return b;
}
var sjisTable = null;
function sjisEncode(s) {
  if (sjisTable === null) {
    sjisTable = {};
    var dec = new TextDecoder('shift_jis');
    for (var hb = 0x81; hb <= 0xfc; hb++) {
      if (hb > 0x9f && hb < 0xe0) continue;
      for (var lb = 0x40; lb <= 0xfc; lb++) {
        if (lb === 0x7f) continue;
        var ch = dec.decode(new Uint8Array([hb, lb]));
        if (ch.length === 1 && ch !== '\ufffd' && sjisTable[ch] === undefined) sjisTable[ch] = [hb, lb];
      }
    }
    for (var k = 0xa1; k <= 0xdf; k++) sjisTable[dec.decode(new Uint8Array([k]))] = [k];
  }
  var out = [];
  for (var i = 0; i < s.length; i++) {
    var c = s.charCodeAt(i);
    if (c < 0x80) { out.push(c); continue; }
    var t = sjisTable[s[i]];
    if (t) { for (var j = 0; j < t.length; j++) out.push(t[j]); } else out.push(0x3f);
  }
  return out;
}
W.MultiByteToWideChar = function () {
  var cp = cx, src = r8, n = r9, dst = argL(4), cap = argL(5);
  var len = n === -1 ? cstrlen(src) + 1 : n;
  var s = mbDecode(cp, U8.slice(src, src + len));
  if (cap === 0) { ret32(s.length); return; }
  var m = Math.min(s.length, cap);
  for (var i = 0; i < m; i++) { var c = s.charCodeAt(i); U8[dst + 2 * i] = c; U8[dst + 2 * i + 1] = c >> 8; }
  ret32(m);
};
W.WideCharToMultiByte = function () {
  var cp = cx, src = r8, n = r9, dst = argL(4), cap = argL(5);
  var len = n === -1 ? wstrlen(src) + 1 : n;
  var s = '';
  for (var i = 0; i < len; i++) s += String.fromCharCode(U8[src + 2 * i] | (U8[src + 2 * i + 1] << 8));
  var b = mbEncode(cp, s);
  if (cap === 0) { ret32(b.length); return; }
  var m = Math.min(b.length, cap);
  for (var j = 0; j < m; j++) U8[dst + j] = b[j];
  ret32(m);
};

function api(dll, name) {
  var f = W[name];
  if (f) return f;
  return function () { throw new Error('actba64 -js: API not implemented: ' + dll + ' ' + name); };
}

// 2 回目からは、メモリーと状態を最初と同じにしてから動かす（ブラウザーのページで何度もコンパイルするため）
var runCount = 0;
function run(main) {
  if (runCount++ > 0) {
    U8.fill(0, 0, heapTop > HEAPB ? heapTop : HEAPB);
    U8.fill(0, SPLIM, MEMSIZE);
    smallFree = []; bigFree = []; liveBytes = 0; allocCalls = 0;
    files = {}; nextHandle = 0x100; lastError = 0; cmdLinePtr = 0; cmdLineWPtr = 0; textAttr = 7;
    ax = ah = cx = ch = dx = dh = r8 = r8h = r9 = r9h = 0; x0 = 0; HI = 0;
    zf = lt = ltu = false;
  }
  for (var i = 0; i < STRDATA.length; i++) U8[STRB + i] = STRDATA.charCodeAt(i);
  heapTop = HEAPB;
  sp = STKTOP; bp = 0;
  sp -= 8;
  try {
    main(-1);
  } catch (e) {
    if (e !== EXIT) throw e;
  }
}
// JSRT_NORUN が真なら、すぐには動かさず JSRT_MAIN に入れておく（ページから run(JSRT_MAIN) で動かす）
var JSRT_MAIN = null;
function start(main) {
  if (typeof JSRT_NORUN !== 'undefined' && JSRT_NORUN) { JSRT_MAIN = main; return; }
  run(main);
}

// ---- -wasm ----
// レジスターは wasm の中では i64。JS の側（API の代わりの関数）には、今までどおり大域の cx・ch などで渡す
var WTAB = null;
function big(lo, hi) { return BigInt.asIntN(64, (BigInt(hi) << 32n) | BigInt(lo >>> 0)); }
function setAx(v) { ax = Number(BigInt.asIntN(32, v)); ah = Number(BigInt.asIntN(32, v >> 32n)); }
// JS から関数ポインターを呼ぶ。rsp は -js の手続きと同じく、戻ると 8 増える
function callpWasm(addr) {
  var lab = (addr - CODEB) / 16, f = lab >= 0 && lab < WTAB.length ? WTAB.get(lab) : null, s = sp;
  if (!f) throw new Error('actba64 -wasm: bad call target ' + addr);
  setAx(f(0, s, big(cx, ch), big(dx, dh), big(r8, r8h), big(r9, r9h)));
  sp = s + 8;
}
// wasm から呼ぶ API。戻り値の上位は 16 番地に書く（wasm の側が読む）
function wasmApi(dll, name) {
  var f = null;
  return function (cl, chh, dl, dhh, e, eh, n, nh, s) {
    cx = cl; ch = chh; dx = dl; dh = dhh; r8 = e; r8h = eh; r9 = n; r9h = nh; sp = s;
    if (f === null) f = api(dll, name);
    f();
    I32[4] = ah;
    return ax;
  };
}
function wasmBytes(b64) {
  var s = atob(b64), b = new Uint8Array(s.length);
  for (var i = 0; i < s.length; i++) b[i] = s.charCodeAt(i);
  return b;
}
function startWasm(b64) {
  var mod = new WebAssembly.Module(wasmBytes(b64)), imp = {};
  WebAssembly.Module.imports(mod).forEach(function (m) {
    if (!imp[m.module]) imp[m.module] = {};
    if (m.module !== '$') imp[m.module][m.name] = wasmApi(m.module, m.name);
  });
  imp.$ = { ov: stkovf, bad: bad, x0: function () { return x0; }, mem: WMEM, top: STKTOP, lim: SPLIM };
  var ex = new WebAssembly.Instance(mod, imp).exports;
  WTAB = ex.tab;
  start(function () { ex.main(0, sp, 0n, 0n, 0n, 0n); });
}
// ---- ここまで actba64_jsrt.js ----
