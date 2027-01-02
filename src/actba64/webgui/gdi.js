// GDI の代わり。ビットマップ 1 枚を canvas 1 枚にする。actba64 -js の出力のあとに読む
(function () {
'use strict';
var SCALE = Math.max(1, Math.min(2, Math.ceil(window.devicePixelRatio || 1)));   // 字がぼけないよう、細かい画面では 2 倍で描く
var objs = new Map(), nextObj = 0x10000;

function add(o) { objs.set(nextObj, o); return nextObj++; }
function obj(h) { return objs.get(h); }
function css(c) { return 'rgb(' + (c & 255) + ',' + ((c >> 8) & 255) + ',' + ((c >> 16) & 255) + ')'; }

function newBitmap(w, h, canvas) {
  var c = canvas || document.createElement('canvas');
  c.width = Math.max(1, w) * SCALE; c.height = Math.max(1, h) * SCALE;
  var ctx = c.getContext('2d');
  ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
  if (!canvas) { ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h); }
  ctx.save();   // SelectClipRgn は、ここへ戻してから切り抜く
  return { type: 'bitmap', canvas: c, ctx: ctx, keyed: null };
}
var stock = {};
function stockObj(n) {
  var b = { 0: 0xffffff, 1: 0xc0c0c0, 2: 0x808080, 3: 0x404040, 4: 0 }, o;
  if (stock[n]) return stock[n];
  if (n in b) o = { type: 'brush', color: b[n] };
  else if (n === 5) o = { type: 'brush', color: -1 };
  else if (n >= 6 && n <= 8) o = { type: 'pen', color: n === 6 ? 0xffffff : n === 7 ? 0 : -1, width: 1 };
  else o = { type: 'font', size: 16, weight: 400, italic: false, face: '' };
  o.stock = true;
  return stock[n] = add(o);
}
function newDC(bitmap) {
  return add({ type: 'dc', bitmap: bitmap, brush: stockObj(0), pen: stockObj(7), font: stockObj(13), x: 0, y: 0, color: 0, bkMode: 2, smooth: false });
}
// 描く先。絵が変わるので、TransparentBlt のために覚えておいた写しは捨てる
function target(hdc) { var b = obj(obj(hdc).bitmap); b.keyed = null; return b.ctx; }

// window.js から使う
GUI.screenDC = function (canvas, w, h) { return newDC(add(newBitmap(w, h, canvas))); };

W.CreateCompatibleDC = function () { ret32(newDC(add(newBitmap(1, 1)))); };
W.CreateCompatibleBitmap = function () { ret32(add(newBitmap(dx, r8))); };
// BMP ファイル（圧縮の無い 8・24・32 ビット）を、そのままの大きさで読む
W.LoadImageW = function () {
  if (r8 !== 0 || (argL(5) & 0x10) === 0) throw new Error('LoadImage は BMP ファイルだけです');
  var H = HOST_OVERRIDE, fd = H.open(wstr(dx), false), b, v;
  if (fd < 0) { ret32(0); return; }
  b = new Uint8Array(H.size(fd)); v = new DataView(b.buffer);
  H.read(fd, b, b.length); H.close(fd);
  if (b.length < 54 || v.getUint16(0, true) !== 0x4d42) { ret32(0); return; }
  var w = v.getInt32(18, true), rows = v.getInt32(22, true), h = Math.abs(rows), bytes = v.getUint16(28, true) / 8;
  var from = v.getUint32(10, true), line = (w * bytes + 3) & ~3, pal = 14 + v.getUint32(14, true);
  if ((bytes !== 1 && bytes !== 3 && bytes !== 4) || v.getUint32(30, true) !== 0) throw new Error('LoadImage は圧縮の無い 8・24・32 ビットの BMP だけです');
  if (w <= 0 || h === 0 || from + line * h > b.length) { ret32(0); return; }
  var c = document.createElement('canvas'), ctx, img, bmp, at, to = 0;
  c.width = w; c.height = h; ctx = c.getContext('2d'); img = ctx.createImageData(w, h);
  for (var y = 0; y < h; y++) for (var x = 0; x < w; x++, to += 4) {
    at = from + (rows > 0 ? h - 1 - y : y) * line + x * bytes;
    if (bytes === 1) at = pal + 4 * b[at];
    img.data[to] = b[at + 2]; img.data[to + 1] = b[at + 1]; img.data[to + 2] = b[at]; img.data[to + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  bmp = newBitmap(w, h);
  bmp.ctx.imageSmoothingEnabled = false;   // 混ざると、TransparentBlt で抜く色のふちが残る
  bmp.ctx.drawImage(c, 0, 0);
  ret32(add(bmp));
};
W.CreateSolidBrush = function () { ret32(add({ type: 'brush', color: cx & 0xffffff })); };
W.CreatePen = function () { ret32(add({ type: 'pen', color: cx === 5 ? -1 : r8 & 0xffffff, width: Math.max(1, dx) })); };
W.CreateRectRgn = function () { ret32(add({ type: 'region', x: cx, y: dx, w: r8 - cx, h: r9 - dx })); };
W.CreateFontW = function () {
  ret32(add({ type: 'font', size: Math.abs(cx), weight: argL(4) >= 550 ? 700 : 400, italic: argL(5) !== 0, face: wstr(argL(13)) }));
};
W.GetStockObject = function () { ret32(stockObj(cx)); };
W.DeleteObject = W.DeleteDC = function () {
  var o = obj(cx);
  if (o && !o.stock) objs.delete(cx);
  ret32(o ? 1 : 0);
};
W.SelectObject = function () {
  var dc = obj(cx), o = obj(dx), old;
  if (!dc || !o || !(o.type in dc)) { ret32(0); return; }
  old = dc[o.type]; dc[o.type] = dx;
  ret32(old);
};
W.SetTextColor = function () { var dc = obj(cx), old = dc.color; dc.color = dx & 0xffffff; ret32(old); };
W.SetBkMode = function () { var dc = obj(cx), old = dc.bkMode; dc.bkMode = dx; ret32(old); };
W.SetStretchBltMode = function () { var dc = obj(cx), old = dc.smooth ? 4 : 3; dc.smooth = dx === 4; ret32(old); };
W.SelectClipRgn = function () {
  var ctx = target(cx), r = obj(dx);
  ctx.restore(); ctx.save();
  if (r) { ctx.beginPath(); ctx.rect(r.x, r.y, r.w, r.h); ctx.clip(); }
  ret32(2);
};

W.FillRect = function () {
  var ctx = target(cx), p = dx, l = ld32(p), t = ld32(p + 4), b = obj(r8);
  if (b && b.color >= 0) { ctx.fillStyle = css(b.color); ctx.fillRect(l, t, ld32(p + 8) - l, ld32(p + 12) - t); }
  ret32(1);
};
// 今の道を、選んであるブラシで塗り、ペンでふちどる
function paint(hdc, ctx, fill) {
  var dc = obj(hdc), b = obj(dc.brush), p = obj(dc.pen);
  if (fill && b.color >= 0) {
    ctx.fillStyle = css(b.color); ctx.fill();
    // ペンが無いとき、となり合う図形のあいだに細いすき間が見えないよう、同じ色で少しだけ太らせる
    if (p.color < 0) { ctx.strokeStyle = ctx.fillStyle; ctx.lineWidth = 0.6; ctx.stroke(); }
  }
  if (p.color >= 0) { ctx.strokeStyle = css(p.color); ctx.lineWidth = p.width; ctx.lineCap = ctx.lineJoin = 'round'; ctx.stroke(); }
}
W.Polygon = function () {
  var ctx = target(cx), p = dx, n = r8;
  ctx.beginPath();
  for (var i = 0; i < n; i++) ctx.lineTo(ld32(p + 8 * i) + 0.5, ld32(p + 8 * i + 4) + 0.5);
  ctx.closePath();
  paint(cx, ctx, true);
  ret32(1);
};
W.Ellipse = function () {
  var ctx = target(cx), l = dx, t = r8, w = r9 - l, h = argL(4) - t;
  ctx.beginPath();
  ctx.ellipse(l + w / 2, t + h / 2, Math.max(0, w - 1) / 2, Math.max(0, h - 1) / 2, 0, 0, 2 * Math.PI);
  paint(cx, ctx, true);
  ret32(1);
};
W.MoveToEx = function () {
  var dc = obj(cx);
  if (r9) { st32(r9, dc.x); st32(r9 + 4, dc.y); }
  dc.x = dx; dc.y = r8;
  ret32(1);
};
W.LineTo = function () {
  var ctx = target(cx), dc = obj(cx);
  ctx.beginPath(); ctx.moveTo(dc.x + 0.5, dc.y + 0.5); ctx.lineTo(dx + 0.5, r8 + 0.5);
  paint(cx, ctx, false);
  dc.x = dx; dc.y = r8;
  ret32(1);
};

function copy(hdc, x, y, w, h, src, sx, sy, sw, sh) {
  var ctx = target(hdc);
  ctx.imageSmoothingEnabled = obj(hdc).smooth;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(src, sx * SCALE, sy * SCALE, sw * SCALE, sh * SCALE, x, y, w, h);
  ret32(1);
}
function needCopy(rop) { if (rop !== 0xcc0020) throw new Error('BitBlt / StretchBlt は SRCCOPY だけです'); }
function picture(hdc) { return obj(obj(hdc).bitmap); }
W.BitBlt = function () {
  needCopy(argL(8));
  copy(cx, dx, r8, r9, argL(4), picture(argL(5)).canvas, argL(6), argL(7), r9, argL(4));
};
W.StretchBlt = function () {
  needCopy(argL(10));
  copy(cx, dx, r8, r9, argL(4), picture(argL(5)).canvas, argL(6), argL(7), argL(8), argL(9));
};
// 色 key の点を透明にした写し
function keyed(b, key) {
  if (b.keyed && b.keyed.key === key) return b.keyed.canvas;
  var c = document.createElement('canvas'), ctx, img, d;
  c.width = b.canvas.width; c.height = b.canvas.height;
  ctx = c.getContext('2d');
  img = b.ctx.getImageData(0, 0, c.width, c.height); d = img.data;
  for (var i = 0; i < d.length; i += 4) if ((d[i] | (d[i + 1] << 8) | (d[i + 2] << 16)) === key) d[i + 3] = 0;
  ctx.putImageData(img, 0, 0);
  b.keyed = { key: key, canvas: c };
  return c;
}
W.TransparentBlt = function () {
  copy(cx, dx, r8, r9, argL(4), keyed(picture(argL(5)), argL(10) & 0xffffff), argL(6), argL(7), argL(8), argL(9));
};

// ---- 字 ----
// Meiryo UI の寸法（Windows の GDI で測った、大きさ 1 あたりの値）。
// ほかの字体しか無い環境では、幅がこれに合うよう横に縮める
var SAMPLE = '投げ槍を拾えばまた投げられる。', MEIRYO_WIDTH = { 400: 12.569, 700: 13.127 }, ASCENT = 1.06, HEIGHT = 1.27;
var FALLBACK = "'Meiryo UI', Meiryo, 'Hiragino Sans', 'Noto Sans JP', 'Noto Sans CJK JP', sans-serif";
function useFont(ctx, f) {
  ctx.font = (f.italic ? 'italic ' : '') + f.weight + ' ' + f.size + "px '" + f.face.replace(/['\\]/g, '') + "', " + FALLBACK;
  if (!f.squeeze) f.squeeze = f.face === 'Meiryo UI' ? Math.min(1, MEIRYO_WIDTH[f.weight] * f.size / ctx.measureText(SAMPLE).width) : 1;
}
// W 版と A 版は、字の読み方だけが違う
function measure(s) {
  var dc = obj(cx), ctx = picture(cx).ctx, f = obj(dc.font), out = r9;
  useFont(ctx, f);
  st32(out, Math.round(ctx.measureText(s).width * f.squeeze));
  st32(out + 4, Math.round(f.size * HEIGHT));
  ret32(1);
}
W.GetTextExtentPoint32W = function () { measure(wstrN(dx, r8)); };
W.GetTextExtentPoint32A = function () { measure(strN(dx, r8)); };
function wstrN(p, n) {
  var s = '';
  for (var i = 0; i < n; i++) s += String.fromCharCode(U8[p + 2 * i] | (U8[p + 2 * i + 1] << 8));
  return s;
}
function strN(p, n) {
  var s = '';
  for (var i = 0; i < n; i++) s += String.fromCharCode(U8[p + i]);
  return latin1ToStr(s);
}
W.TextOutW = function () { textOut(wstrN(r9, argL(4))); };
W.TextOutA = function () { textOut(strN(r9, argL(4))); };
function textOut(s) {
  var dc = obj(cx), ctx = target(cx), f = obj(dc.font), x = dx, y = r8;
  useFont(ctx, f);
  if (dc.bkMode === 2) { ctx.fillStyle = '#fff'; ctx.fillRect(x, y, ctx.measureText(s).width * f.squeeze, f.size * HEIGHT); }
  ctx.fillStyle = css(dc.color);
  if (f.squeeze > 0.99) ctx.fillText(s, x, y + f.size * ASCENT);
  else { ctx.save(); ctx.translate(x, 0); ctx.scale(f.squeeze, 1); ctx.fillText(s, 0, y + f.size * ASCENT); ctx.restore(); }
  ret32(1);
}
})();
