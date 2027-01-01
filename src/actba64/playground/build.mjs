// ActBa64 プレイグラウンドのページ（index.html・files.js・page.js・data.js）を作る
//
//   node build.mjs <actba64 -wasm の出力（コンパイラー自身。-js でもよい）> [出力フォルダー]
//   node build.mjs --serve <作ったフォルダー> [ポート]
//
// --serve は、実行中に Input へ打ち込めるようにするヘッダー（COOP / COEP）を付けて配る。
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const cc = path.join(here, '..');
const include = path.join(here, '..', '..', 'Include');
export const text = (f) => fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, '');

function walk(dir, prefix, files) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.isDirectory()) walk(path.join(dir, e.name), prefix + e.name + '/', files);
    else files[prefix + e.name] = text(path.join(dir, e.name));
  }
  return files;
}

// #include "..." で読むファイルを、その先まで集める。標準ヘッダーなど、同じフォルダーに無いものは入れない
function includes(dir, source, files) {
  for (const [, f] of source.matchAll(/^[ \t]*#include[ \t]+"([^"]+)"/gim)) {
    if (f in files || /[\\/]/.test(f) || !fs.existsSync(path.join(dir, f))) continue;
    files[f] = text(path.join(dir, f));
    includes(dir, files[f], files);
  }
  return files;
}

// playground/samples の外にあるサンプル
const OUTSIDE = [{ name: '6-daifugo.abp', file: path.join(cc, 'samples', 'daifugo', 'daifugo.abp') }];

// コンパイラーの隣に置くファイル
export function compilerFiles() {
  const files = walk(include, 'Include/', {});
  files['actba64_jsrt.js'] = text(path.join(cc, 'actba64_jsrt.js'));
  files['actba_lang_ja.csv'] = text(path.join(cc, 'actba_lang_ja.csv'));
  return files;
}

// file:// でも読めるよう、JSON ではなくスクリプトにする
export function writeData(out, data) {
  fs.mkdirSync(out, { recursive: true });
  const js = path.join(out, 'data.js');
  fs.writeFileSync(js, '// build.mjs が作ったファイル。手で直さない\nvar DATA = ' + JSON.stringify(data) + ';\n');
  console.log(`${js}: ${(fs.statSync(js).size / 1048576).toFixed(1)} MB`);
}

function build(compiler, out) {
  const dir = path.join(here, 'samples');
  const list = fs.readdirSync(dir).filter((f) => f.endsWith('.abp')).sort().map((f) => ({ name: f, file: path.join(dir, f) }));
  const samples = [...list, ...OUTSIDE].map(({ name, file }) => {
    const stdin = file.replace(/\.abp$/, '.txt'), source = text(file);
    return { name, source, files: includes(path.dirname(file), source, {}), stdin: fs.existsSync(stdin) ? text(stdin) : '' };
  });
  const gui = Object.fromEntries(['page.html', 'host.js', 'gdi.js', 'window.js'].map((f) => [f, text(path.join(cc, 'webgui', f))]));
  const data = { worker: text(path.join(here, 'worker.js')), compiler: text(compiler), files: compilerFiles(), samples, gui };
  writeData(out, data);
  fs.writeFileSync(path.join(out, 'index.html'), text(path.join(here, 'page.html')));
  for (const f of ['files.js', 'page.js']) fs.writeFileSync(path.join(out, f), text(path.join(here, f)));
}

export function serve(dir, port) {
  http.createServer((req, res) => {
    const name = req.url.replace(/[?#].*$/, '').slice(1) || 'index.html';
    if (!['index.html', 'files.js', 'page.js', 'data.js'].includes(name)) { res.writeHead(404).end(); return; }
    res.writeHead(200, {
      'Content-Type': (name.endsWith('.js') ? 'text/javascript' : 'text/html') + '; charset=utf-8',
      'Cross-Origin-Opener-Policy': 'same-origin',
      'Cross-Origin-Embedder-Policy': 'require-corp',
    });
    fs.createReadStream(path.join(dir, name)).pipe(res);
  }).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}/`));
}

// リンク（ジャンクションなど）越しに起動されても分かるよう、実際の場所で比べる
const a = process.argv[1] && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url)) ? process.argv.slice(2) : null;
if (a === null) { /* playground-n88 が読んだだけ */ }
else if (a[0] === '--serve' && a[1]) serve(a[1], Number(a[2] || 8064));
else if (a[0]) build(a[0], a[1] || path.join(here, 'out'));
else { console.error('usage: node build.mjs <actba64.js> [outdir] | --serve <outdir> [port]'); process.exit(2); }
