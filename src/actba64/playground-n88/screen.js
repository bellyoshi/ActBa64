// 640x480 の画面を、自前の画素で描く（GDI の代わり）。実行用の Worker の中で、actba64 -js の出力のあとに読む
//
// canvas を使わないのは、待っている間やループの途中でも絵を送るためと、線の色をぼかさず PAINT を正しく止めるため。
// 字だけは OffscreenCanvas で形を作り、覚えておく。
var SCR = (function () {
'use strict';
var WIDTH = 640, HEIGHT = 480, CW = 8, CH = 16;
var objs = new Map(), nextObj = 0x10000;
function add(o) { objs.set(nextObj, o); return nextObj++; }
function obj(h) { return objs.get(h); }
// COLORREF（0x00BBGGRR）→ 画素（ImageData と同じ並び。リトルエンディアンで ABGR）
function pix(c) { return (c | 0xff000000) >>> 0; }

function surface(w, h) { return { type: 'bitmap', w: w, h: h, px: new Uint32Array(w * h).fill(0xff000000) }; }
var front = surface(WIDTH, HEIGHT), changed = true;
function newDC(bitmap) {
  return add({ type: 'dc', bitmap: bitmap, pen: stock(7), brush: stock(0), font: 0, x: 0, y: 0, color: 0, bk: 0xffffff, bkMode: 2 });
}
var stocks = {};
function stock(n) {
  if (stocks[n]) return stocks[n];
  var c = { 0: 0xffffff, 4: 0, 5: -1 }[n];
  return stocks[n] = add(c === undefined ? { type: n < 10 ? 'pen' : 'font', color: 0, width: 1, stock: true } : { type: 'brush', color: c, stock: true });
}
function surf(dc) { var s = obj(dc.bitmap); if (s === front) changed = true; return s; }

function fill(s, l, t, r, b, c) {
  l = Math.max(0, l); r = Math.min(s.w, r); t = Math.max(0, t); b = Math.min(s.h, b);
  if (l < r) for (var y = t; y < b; y++) s.px.fill(c, y * s.w + l, y * s.w + r);
}
// 太さ w の点。GDI の太さ 2 の線は、左と上に 1 点ふくらむ
function dot(s, x, y, w, c) { var k = w >> 1; if (w === 1) { if (x >= 0 && y >= 0 && x < s.w && y < s.h) s.px[y * s.w + x] = c; } else fill(s, x - k, y - k, x - k + w, y - k + w, c); }
function line(s, x0, y0, x1, y1, w, c) {
  var m = 32 * Math.max(s.w, s.h);   // とても遠い点へ引いても終わるように
  x0 = Math.max(-m, Math.min(m, x0)); x1 = Math.max(-m, Math.min(m, x1)); y0 = Math.max(-m, Math.min(m, y0)); y1 = Math.max(-m, Math.min(m, y1));
  var dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, e = dx + dy;
  for (;;) {
    dot(s, x0, y0, w, c);
    if (x0 === x1 && y0 === y1) return;
    var e2 = 2 * e;
    if (e2 >= dy) { e += dy; x0 += sx; }
    if (e2 <= dx) { e += dx; y0 += sy; }
  }
}
function polyFill(s, p, c) {
  var top = Infinity, bottom = -Infinity;
  p.forEach(function (q) { top = Math.min(top, q[1]); bottom = Math.max(bottom, q[1]); });
  for (var y = Math.max(0, Math.floor(top)); y <= Math.min(s.h - 1, bottom); y++) {
    var xs = [];
    for (var i = 0; i < p.length; i++) {
      var a = p[i], b = p[(i + 1) % p.length], v = y + 0.001;
      if ((a[1] <= v) !== (b[1] <= v)) xs.push(a[0] + (v - a[1]) * (b[0] - a[0]) / (b[1] - a[1]));
    }
    xs.sort(function (m, n) { return m - n; });
    for (var k = 0; k + 1 < xs.length; k += 2) fill(s, Math.round(xs[k]), y, Math.round(xs[k + 1]) + 1, y + 1, c);
  }
}
// 点の並び p を、ブラシで塗ってペンで結ぶ
function shape(dc, p, closed) {
  var s = surf(dc), b = obj(dc.brush), n = obj(dc.pen);
  if (closed && b.color >= 0) polyFill(s, p, pix(b.color));
  for (var i = closed ? 0 : 1; i < p.length; i++) {
    var a = p[(i || p.length) - 1], q = p[i];
    line(s, a[0], a[1], q[0], q[1], n.width, pix(n.color));
  }
}
// だ円の上の点。a0 から反時計回り（画面で見て）に a1 まで
function ellipse(l, t, r, b, a0, a1) {
  r -= 0.5; b -= 0.5;   // GDI の枠は右と下の端を含まない。Windows の絵と比べて、いちばん近かった値
  var mx = (l + r) / 2, my = (t + b) / 2, rx = (r - l) / 2, ry = (b - t) / 2, n = Math.max(8, Math.ceil((a1 - a0) * Math.min(4000, Math.max(rx, ry)))), p = [];
  for (var i = 0; i <= n; i++) { var a = a0 + (a1 - a0) * i / n; p.push([Math.round(mx + rx * Math.cos(a)), Math.round(my - ry * Math.sin(a))]); }
  return p;
}
function angle(l, t, r, b, x, y) { return Math.atan2(((t + b) / 2 - y) * (r - l), (x - (l + r) / 2) * (b - t)); }

// ---- 字 ----
// 1 マスは 8x16（全角は 2 マス）。はみ出す字体のときは、横に縮めてマスに入れる
var WIDE = /[\u1100-\u115f\u2e80-\u303e\u3041-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe6f\uff00-\uff60\uffe0-\uffe6\u{1f300}-\u{1faff}\u{20000}-\u{3fffd}]/u;
var glyphs = new Map(), gctx = null;
// 窓に出すとき、UTF-8 で 2 バイト以上の字はどれも 2 マス進む（n88graph.abp の N88_CellAt と同じ）
function cells(ch, n88) { return n88 ? (ch.codePointAt(0) >= 0x80 ? 2 : 1) : WIDE.test(ch) ? 2 : 1; }
function glyph(ch, w) {
  var k = ch + w, g = glyphs.get(k);
  if (g) return g;
  if (!gctx) {
    gctx = new OffscreenCanvas(CH * 2, CH).getContext('2d', { willReadFrequently: true });
    gctx.font = "16px 'MS Gothic', 'ＭＳ ゴシック', 'Osaka-Mono', 'Noto Sans Mono CJK JP', 'BIZ UDGothic', monospace";
    gctx.fillStyle = '#fff';
  }
  gctx.clearRect(0, 0, CH * 2, CH);
  var m = gctx.measureText(ch).width, z = Math.min(1, w * CW / m);
  gctx.save(); gctx.scale(z, 1); gctx.fillText(ch, 0, 14); gctx.restore();
  var d = gctx.getImageData(0, 0, w * CW, CH).data;
  g = new Uint8Array(w * CW * CH);
  for (var i = 0; i < g.length; i++) g[i] = d[i * 4 + 3];
  glyphs.set(k, g);
  return g;
}
function mix(a, b, k) { return a + ((b - a) * k / 255 | 0); }
function putChar(s, x, y, ch, w, color, back) {
  var g = glyph(ch, w), gw = w * CW, r = color & 255, gr = (color >> 8) & 255, b = (color >> 16) & 255;
  if (back >= 0) fill(s, x, y, x + gw, y + CH, pix(back));
  for (var j = 0; j < CH; j++) for (var i = 0; i < gw; i++) {
    var k = g[j * gw + i], px = x + i, py = y + j;
    if (k === 0 || px < 0 || py < 0 || px >= s.w || py >= s.h) continue;
    var at = py * s.w + px, o = s.px[at];
    s.px[at] = (0xff000000 | mix((o >> 16) & 255, b, k) << 16 | mix((o >> 8) & 255, gr, k) << 8 | mix(o & 255, r, k)) >>> 0;
  }
}

// ---- API ----
W.CreateCompatibleDC = function () { ret32(newDC(add(surface(1, 1)))); };
W.CreateCompatibleBitmap = function () { ret32(add(surface(Math.max(1, dx), Math.max(1, r8)))); };
W.CreateSolidBrush = function () { ret32(add({ type: 'brush', color: cx & 0xffffff })); };
W.CreatePen = function () { ret32(add({ type: 'pen', color: r8 & 0xffffff, width: Math.max(1, dx) })); };
W.CreateFontA = W.CreateFontW = function () { ret32(add({ type: 'font' })); };
W.GetStockObject = function () { ret32(stock(cx)); };
W.DeleteObject = W.DeleteDC = function () { var o = obj(cx); if (o && !o.stock) objs.delete(cx); ret32(o ? 1 : 0); };
W.SelectObject = function () {
  var dc = obj(cx), o = obj(dx), old = 0;
  if (dc && o && o.type in dc) { old = dc[o.type]; dc[o.type] = dx; }
  ret32(old || (o ? stock(13) : 0));
};
W.SetTextColor = function () { var dc = obj(cx), old = dc.color; dc.color = dx & 0xffffff; ret32(old); };
W.SetBkColor = function () { var dc = obj(cx), old = dc.bk; dc.bk = dx & 0xffffff; ret32(old); };
W.SetBkMode = function () { var dc = obj(cx), old = dc.bkMode; dc.bkMode = dx; ret32(old); };
W.FillRect = function () {
  var s = surf(obj(cx)), p = dx, b = obj(r8);
  if (b && b.color >= 0) fill(s, ld32(p), ld32(p + 4), ld32(p + 8), ld32(p + 12), pix(b.color));
  ret32(1);
};
W.MoveToEx = function () { var dc = obj(cx); if (r9) { st32(r9, dc.x); st32(r9 + 4, dc.y); } dc.x = dx; dc.y = r8; ret32(1); };
W.LineTo = function () { var dc = obj(cx); shape(dc, [[dc.x, dc.y], [dx, r8]], false); dc.x = dx; dc.y = r8; ret32(1); };
W.Rectangle = function () { var r = r9 - 1, b = argL(4) - 1; shape(obj(cx), [[dx, r8], [r, r8], [r, b], [dx, b]], true); ret32(1); };
W.Ellipse = function () { shape(obj(cx), ellipse(dx, r8, r9, argL(4), 0, 2 * Math.PI), true); ret32(1); };
function arc(pie) {
  var l = dx, t = r8, r = r9, b = argL(4), a0 = angle(l, t, r, b, argL(5), argL(6)), a1 = angle(l, t, r, b, argL(7), argL(8));
  while (a1 <= a0) a1 += 2 * Math.PI;
  var p = ellipse(l, t, r, b, a0, a1);
  if (pie) p.push([Math.round((l + r) / 2), Math.round((t + b) / 2)]);
  shape(obj(cx), p, pie);
  ret32(1);
}
W.Arc = function () { arc(false); };
W.Pie = function () { arc(true); };
W.SetPixel = function () { dot(surf(obj(cx)), dx, r8, 1, pix(r9 & 0xffffff)); ret32(r9); };
W.GetPixel = function () { var s = obj(obj(cx).bitmap); ret32(dx < 0 || r8 < 0 || dx >= s.w || r8 >= s.h ? -1 : s.px[r8 * s.w + dx] & 0xffffff); };
// r9 の色の線まで塗る（FLOODFILLBORDER）。type が 1（FLOODFILLSURFACE）なら、同じ色の続くところを塗る
W.ExtFloodFill = function () {
  var dc = obj(cx), s = surf(dc), x = dx, y = r8, edge = pix(r9 & 0xffffff), same = argL(4) === 1, c = pix(obj(dc.brush).color), w = s.w, px = s.px;
  var seen = new Uint8Array(w * s.h), st = [y * w + x];
  function open(i) { return !seen[i] && (px[i] === edge) === same; }
  ret32(0);
  if (x < 0 || y < 0 || x >= w || y >= s.h || !open(st[0])) return;
  while (st.length) {
    var i = st.pop(), row = i - i % w, l = i, r = i;
    if (seen[i]) continue;
    while (l > row && open(l - 1)) l--;
    while (r < row + w - 1 && open(r + 1)) r++;
    for (var k = l; k <= r; k++) {
      seen[k] = 1;
      if (row > 0 && open(k - w) && (k === l || !open(k - w - 1))) st.push(k - w);
      if (row + w < px.length && open(k + w) && (k === l || !open(k + w - 1))) st.push(k + w);
    }
    px.fill(c, l, r + 1);
  }
  ret32(1);
};
W.BitBlt = function () {
  var d = surf(obj(cx)), x = dx, y = r8, w = r9, h = argL(4), s = obj(obj(argL(5)).bitmap), sx = argL(6), sy = argL(7);
  if (argL(8) !== 0xcc0020) throw new Error('BitBlt は SRCCOPY だけです');
  for (var j = 0; j < h; j++) for (var i = 0; i < w; i++) {
    if (x + i >= 0 && y + j >= 0 && x + i < d.w && y + j < d.h && sx + i >= 0 && sy + j >= 0 && sx + i < s.w && sy + j < s.h) d.px[(y + j) * d.w + x + i] = s.px[(sy + j) * s.w + sx + i];
  }
  ret32(1);
};
W.TextOutW = function () {
  var dc = obj(cx), s = surf(dc), x = dx, y = r8, p = r9, n = argL(4), str = '';
  for (var i = 0; i < n; i++) str += String.fromCharCode(U8[p + 2 * i] | (U8[p + 2 * i + 1] << 8));
  for (var ch of str) { var c = cells(ch, true); putChar(s, x, y, ch, c, dc.color, dc.bkMode === 2 ? dc.bk : -1); x += c * CW; }
  ret32(1);
};

return {
  W: WIDTH, H: HEIGHT, CW: CW, CH: CH, cells: cells,
  dc: newDC(add(front)),
  fill: function (l, t, r, b, c) { changed = true; fill(front, l, t, r, b, pix(c)); },
  text: function (x, y, ch, w, c, back) { changed = true; putChar(front, x, y, ch, w, c, back); },
  // n ドット上へ送る
  scroll: function (n) { changed = true; front.px.copyWithin(0, n * WIDTH); front.px.fill(0xff000000, (HEIGHT - n) * WIDTH); },
  // 前に取ってから変わっていれば、画素の写し
  take: function () { if (!changed) return null; changed = false; return front.px.slice(); }
};
})();
