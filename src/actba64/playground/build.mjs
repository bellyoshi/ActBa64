// ActBa64 プレイグラウンドのページ（index.html・files.js・page.js・data.js と、画像などを使うサンプルの assets-*.js）を作る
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
// UTF-8 でなければ Shift_JIS として読む
export const text = (f) => {
  const b = fs.readFileSync(f);
  try { return new TextDecoder('utf-8', { fatal: true }).decode(b); } catch { return new TextDecoder('shift_jis', { fatal: true }).decode(b); }
};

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

// playground/samples の外にあるサンプル。assets は、プログラムが読む画像などのフォルダー（ソースの隣）
const OUTSIDE = [
  { name: '6-daifugo.abp', file: path.join(cc, 'samples', 'daifugo', 'daifugo.abp') },
  { name: '7-rpg.abp', file: path.join(cc, 'samples', 'rpg', 'rpg.abp'), assets: 'assets' },
];

// ソースに名前が出てくるファイルだけを、base64 で入れる
export function assetsOf(dir, folder, sources) {
  const all = sources.join('\n'), list = fs.readdirSync(path.join(dir, folder)).filter((f) => all.includes('"' + f + '"'));
  return Object.fromEntries(list.map((f) => [folder + '/' + f, fs.readFileSync(path.join(dir, folder, f), 'base64')]));
}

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
  const samples = [...list, ...OUTSIDE].map(({ name, file, assets }) => {
    const stdin = file.replace(/\.abp$/, '.txt'), source = text(file), dir = path.dirname(file), files = includes(dir, source, {});
    const sample = { name, source, files, stdin: fs.existsSync(stdin) ? text(stdin) : '' };
    if (!assets) return sample;
    // 大きいので data.js とは分けて、実行するときに読む。file:// でも読めるよう、これもスクリプトにする
    const js = 'assets-' + name.replace(/\.abp$/, '.js'), data = assetsOf(dir, assets, [source, ...Object.values(files)]);
    fs.mkdirSync(out, { recursive: true });
    fs.writeFileSync(path.join(out, js), `// build.mjs が作ったファイル。手で直さない\nDATA.assets[${JSON.stringify(js)}] = ${JSON.stringify(data)};\n`);
    return { ...sample, assets: js };
  });
  const gui = Object.fromEntries(['page.html', 'host.js', 'gdi.js', 'window.js'].map((f) => [f, text(path.join(cc, 'webgui', f))]));
  const data = { worker: text(path.join(here, 'worker.js')), compiler: text(compiler), files: compilerFiles(), samples, assets: {}, gui };
  writeData(out, data);
  fs.writeFileSync(path.join(out, 'index.html'), text(path.join(here, 'page.html')));
  for (const f of ['files.js', 'page.js']) fs.writeFileSync(path.join(out, f), text(path.join(here, f)));
}

export function serve(dir, port) {
  http.createServer((req, res) => {
    const name = req.url.replace(/[?#].*$/, '').slice(1) || 'index.html';
    if (!/^(index\.html|(files|page|data|assets-[\w-]+)\.js)$/.test(name)) { res.writeHead(404).end(); return; }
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
