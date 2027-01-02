// actba64 -js の出力（窓のプログラム）から、ブラウザーで開ける HTML を 1 つ作る
//
//   node build.mjs <actba64 -js の出力> [作る HTML] [題名] [付けるファイルのフォルダー]
//
// 付けるファイル（画像など）は、そのフォルダーの名前ごと、exe の隣にあるものとして読める。
// 名前（localStorage の置き場所にも使う）は、-js の出力のファイル名から決める。
// 題名は検索結果や共有のときに出るもの。動きだすと、窓の題名に替わる。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const text = (f) => fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, '');
// HTML の中に置くので、スクリプトの終わりやコメントに見える並びを崩す（どちらも文字列の中では同じ意味）
const script = (js) => `<script>\n${js.replace(/<\/(script)/gi, '<\\/$1').replace(/<!--/g, '<\\!--')}\n</script>`;

const [program, out = program?.replace(/\.js$/i, '') + '.html', title = path.basename(program ?? '', '.js'), dir] = process.argv.slice(2);
if (!program) { console.error('usage: node build.mjs <program.js> [out.html] [title] [dir]'); process.exit(2); }

const name = path.basename(program).replace(/\.js$/i, '');
// プレイグラウンドも使う形（exe のフォルダーからの名前 → base64）
const files = dir ? Object.fromEntries(fs.readdirSync(dir).map((f) => [path.basename(dir) + '/' + f, fs.readFileSync(path.join(dir, f), 'base64')])) : {};
const setup = `GUI.name = ${JSON.stringify(name)};
GUI.files = ${JSON.stringify(files)};
GUI.notice = function (s) { var p = document.getElementById('notice'); p.textContent = s; p.hidden = false; };`;
const scripts = [text(path.join(here, 'host.js')), setup, text(program),
  text(path.join(here, 'gdi.js')), text(path.join(here, 'window.js')), 'GUI.start();'].map(script).join('\n');
const html = text(path.join(here, 'page.html')).replace('@TITLE@', () => title.replace(/&/g, '&amp;').replace(/</g, '&lt;')).replace('@SCRIPTS@', () => scripts);
fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
fs.writeFileSync(out, html);
console.log(`${out}: ${(html.length / 1048576).toFixed(1)} MB`);
