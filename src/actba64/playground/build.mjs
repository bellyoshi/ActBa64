// ActBa64 プレイグラウンドを 1 つの HTML にまとめる
//
//   node build.mjs <actba64 -js の出力（コンパイラー自身）> [出力.html]
//   node build.mjs --serve <作った.html> [ポート]
//
// --serve は、実行中に Input へ打ち込めるようにするヘッダー（COOP / COEP）を付けて配る。
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const cc = path.join(here, '..');
const include = path.join(here, '..', '..', 'Include');
const text = (f) => fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, '');

function walk(dir, prefix, files) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.isDirectory()) walk(path.join(dir, e.name), prefix + e.name + '/', files);
    else files[prefix + e.name] = text(path.join(dir, e.name));
  }
  return files;
}

function build(compiler, out) {
  const files = walk(include, 'Include/', {});
  files['actba64_jsrt.js'] = text(path.join(cc, 'actba64_jsrt.js'));
  files['actba_lang_ja.csv'] = text(path.join(cc, 'actba_lang_ja.csv'));
  const dir = path.join(here, 'samples');
  const samples = fs.readdirSync(dir).filter((f) => f.endsWith('.abp')).sort().map((f) => {
    const stdin = path.join(dir, f.replace(/\.abp$/, '.txt'));
    return { name: f, source: text(path.join(dir, f)), stdin: fs.existsSync(stdin) ? text(stdin) : '' };
  });
  const data = { worker: text(path.join(here, 'worker.js')), compiler: text(compiler), files, samples };
  const json = JSON.stringify(data).replace(/</g, '\\u003c');
  fs.writeFileSync(out, text(path.join(here, 'page.html')).replace('/*DATA*/', () => json));
  console.log(`${out}: ${(fs.statSync(out).size / 1048576).toFixed(1)} MB`);
}

function serve(file, port) {
  http.createServer((req, res) => {
    res.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Cross-Origin-Opener-Policy': 'same-origin',
      'Cross-Origin-Embedder-Policy': 'require-corp',
    });
    fs.createReadStream(file).pipe(res);
  }).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}/`));
}

const a = process.argv.slice(2);
if (a[0] === '--serve' && a[1]) serve(a[1], Number(a[2] || 8064));
else if (a[0]) build(a[0], a[1] || path.join(here, 'playground.html'));
else { console.error('usage: node build.mjs <actba64.js> [out.html] | --serve <out.html> [port]'); process.exit(2); }
