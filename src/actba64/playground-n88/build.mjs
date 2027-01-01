// N88 プレイグラウンドのページ（index.html・files.js・page.js・data.js）を作る
//
//   node build.mjs <actba64 -wasm の出力（コンパイラー自身）> [出力フォルダー]
//   node build.mjs --serve <作ったフォルダー> [ポート]
//
// コンパイラーを動かす Worker と Include の集め方、配り方は ../playground と同じ物を使う。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { compilerFiles, serve, text, writeData } from '../playground/build.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));

// samples/*.bas。1 行目に ActiveBasic 2.62 とあれば -pAB2、同じ名前の .txt は「先に書いておく入力」
function samples() {
  const dir = path.join(here, 'samples');
  return fs.readdirSync(dir).filter((f) => f.endsWith('.bas')).sort().map((f) => {
    const source = text(path.join(dir, f)).replace(/\r\n/g, '\n'), lines = path.join(dir, f.replace(/\.bas$/, '.txt'));
    return { name: f.replace(/\.bas$/, ''), source, mode: /ActiveBasic 2\.62/.test(source.split('\n')[0]) ? '-pAB2' : '-pN88',
      lines: fs.existsSync(lines) ? text(lines).replace(/\r\n/g, '\n') : '' };
  });
}

const a = process.argv.slice(2);
if (a[0] === '--serve' && a[1]) serve(a[1], Number(a[2] || 8088));
else if (a[0]) {
  const out = a[1] || path.join(here, 'out');
  writeData(out, { worker: text(path.join(here, '..', 'playground', 'worker.js')), screen: text(path.join(here, 'screen.js')), run: text(path.join(here, 'run.js')),
    compiler: text(a[0]), files: compilerFiles(), samples: samples() });
  for (const [f, to] of [['page.html', 'index.html'], ['../playground/files.js', 'files.js'], ['page.js', 'page.js']]) fs.writeFileSync(path.join(out, to), text(path.join(here, f)));
} else { console.error('usage: node build.mjs <actba64.js> [outdir] | --serve <outdir> [port]'); process.exit(2); }
