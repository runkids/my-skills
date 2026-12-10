#!/usr/bin/env node
// Packs a bookmarklet source, and any assets it needs, into one install page.
//
//   node build.mjs <source.js> [--asset name=path]... [--title T] [--about A]
//                  [--lang en|zh-Hant|zh-Hans] [--out page.html] [--emit-js run.js]
//
// The source runs as the body of a function, so a top-level `return` ends it. It sees:
//   ASSETS            name → parsed JSON (.json), text (.txt .css .svg .html .md),
//                     or { type, base64 } for anything else
//   assetBlob(name)   a binary asset as a Blob
// No string in the source is replaced, so a comment can mention anything.
import { readFileSync, writeFileSync } from 'node:fs';
import { basename, extname } from 'node:path';
import { parseArgs } from 'node:util';

const USAGE =
  'usage: node build.mjs <source.js> [--asset name=path]... [--title T] [--about A] [--lang en|zh-Hant|zh-Hans] [--out page.html] [--emit-js run.js]';
const CHROME_URL_LIMIT = 2 * 1024 * 1024;
const TEXT = new Set(['.txt', '.css', '.svg', '.html', '.md']);
const MIME = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.m4a': 'audio/mp4',
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav',
  '.ogg': 'audio/ogg',
  '.webm': 'audio/webm',
  '.mp4': 'video/mp4',
  '.pdf': 'application/pdf',
  '.woff2': 'font/woff2',
};

const COPY = {
  en: {
    drag: 'Drag the button below to your bookmarks bar.',
    steps: [
      'Drag the button to the bookmarks bar (no bar? <code>⌘ ⇧ B</code> / <code>Ctrl ⇧ B</code>).',
      'Open the page you want to use it on.',
      'Click the bookmark there.',
    ],
    note: 'Clicking the button on this page does nothing: it runs on the page you open. Updating? Delete the old bookmark and drag the new one.',
    phone: 'On a phone or tablet',
    copy: 'Copy the code',
    copied: 'Copied',
    phoneSteps: [
      'Tap “Copy the code”.',
      'Bookmark this page, then edit that bookmark: replace its address with the copied code and save.',
      'Open the page you want to use it on. iPhone and iPad (Safari): open Bookmarks and tap it. Android (Chrome): type the bookmark’s name in the address bar and tap it in the suggestions.',
    ],
  },
  'zh-Hant': {
    drag: '把下面的按鈕拖到書籤列。',
    steps: [
      '把按鈕拖到書籤列（看不到書籤列：<code>⌘ ⇧ B</code> / <code>Ctrl ⇧ B</code>）。',
      '打開要使用的網頁。',
      '在那一頁點書籤。',
    ],
    note: '在這頁直接點按鈕沒有作用，要在目標網頁點書籤。更新版本時，先刪掉舊書籤再重新拖一次。',
    phone: '用手機或平板',
    copy: '複製程式碼',
    copied: '已複製',
    phoneSteps: [
      '點「複製程式碼」。',
      '把這一頁加入書籤，再編輯那個書籤：網址換成剛剛複製的程式碼，儲存。',
      '打開要使用的網頁。iPhone、iPad（Safari）：打開書籤點它。Android（Chrome）：在網址列輸入書籤名稱，從建議清單點它。',
    ],
  },
  'zh-Hans': {
    drag: '把下面的按钮拖到书签栏。',
    steps: [
      '把按钮拖到书签栏（看不到书签栏：<code>⌘ ⇧ B</code> / <code>Ctrl ⇧ B</code>）。',
      '打开要使用的网页。',
      '在那一页点书签。',
    ],
    note: '在这页直接点按钮没有作用，要在目标网页点书签。更新版本时，先删掉旧书签再重新拖一次。',
    phone: '用手机或平板',
    copy: '复制代码',
    copied: '已复制',
    phoneSteps: [
      '点「复制代码」。',
      '把这一页加入书签，再编辑那个书签：网址换成刚刚复制的代码，保存。',
      '打开要使用的网页。iPhone、iPad（Safari）：打开书签点它。Android（Chrome）：在地址栏输入书签名称，从建议列表点它。',
    ],
  },
};

function fail(message) {
  console.error(message);
  process.exit(2);
}

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    asset: { type: 'string', multiple: true, default: [] },
    title: { type: 'string' },
    about: { type: 'string', default: '' },
    lang: { type: 'string', default: 'en' },
    out: { type: 'string' },
    'emit-js': { type: 'string' },
  },
});
if (positionals.length !== 1) fail(USAGE);
const copy = COPY[values.lang] ?? fail(`--lang must be one of ${Object.keys(COPY).join(', ')}`);
const [sourcePath] = positionals;
const name = basename(sourcePath, extname(sourcePath));
const title = values.title ?? name;
const out = values.out ?? `${name}.html`;

const assets = Object.fromEntries(
  values.asset.map((spec) => {
    const eq = spec.indexOf('=');
    if (eq < 1) fail(`--asset ${spec}: expected name=path`);
    const path = spec.slice(eq + 1);
    const ext = extname(path).toLowerCase();
    const bytes = readFileSync(path);
    const value =
      ext === '.json'
        ? JSON.parse(bytes.toString('utf8'))
        : TEXT.has(ext)
          ? bytes.toString('utf8')
          : { type: MIME[ext] ?? 'application/octet-stream', base64: bytes.toString('base64') };
    return [spec.slice(0, eq), value];
  }),
);

const script = `(() => {
const ASSETS = ${JSON.stringify(assets)};
const assetBlob = (name) => new Blob([Uint8Array.from(atob(ASSETS[name].base64), (c) => c.charCodeAt(0))], { type: ASSETS[name].type });
${readFileSync(sourcePath, 'utf8')}
})();`;
// Encoded, line breaks survive, so `//` comments in the source are safe
const href = `javascript:${encodeURIComponent(script)}`;

const escape = (text) =>
  text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

writeFileSync(
  out,
  `<!doctype html>
<html lang="${values.lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escape(title)}</title>
<style>
body{max-width:640px;margin:48px auto;padding:0 20px;font:15px/1.7 system-ui,-apple-system,"PingFang TC","PingFang SC",sans-serif;color:#1f2328}
.bookmarklet{display:inline-block;padding:10px 18px;border-radius:8px;background:#2563eb;color:#fff;font-weight:600;text-decoration:none;cursor:grab}
li{margin:6px 0}
code{background:#f0f2f5;border-radius:4px;padding:1px 6px}
.note{color:#57606a;font-size:13px}
h2{font-size:17px;margin-top:32px}
button{font:inherit;min-height:44px;padding:0 16px;border:1px solid #d0d7de;border-radius:8px;background:#f6f8fa;cursor:pointer}
</style>
</head>
<body>
<h1>${escape(title)}</h1>
${values.about ? `<p>${escape(values.about)}</p>\n` : ''}<p>${copy.drag}</p>
<p><a class="bookmarklet" href="${escape(href)}">${escape(title)}</a></p>
<ol>
${copy.steps.map((step) => `<li>${step}</li>`).join('\n')}
</ol>
<p class="note">${copy.note}</p>
<h2>${copy.phone}</h2>
<p><button type="button" id="copy-code">${copy.copy}</button></p>
<ol>
${copy.phoneSteps.map((step) => `<li>${step}</li>`).join('\n')}
</ol>
<script>
document.getElementById('copy-code').addEventListener('click', async (event) => {
  await navigator.clipboard.writeText(document.querySelector('.bookmarklet').getAttribute('href'));
  event.target.textContent = ${JSON.stringify(copy.copied)};
});
</script>
</body>
</html>
`,
);
if (values['emit-js']) writeFileSync(values['emit-js'], script);

const kb = (n) => `${Math.round(n / 1024)} KB`;
console.log(`${out}: bookmarklet ${kb(href.length)}`);
if (href.length > CHROME_URL_LIMIT)
  console.warn(`warning: over Chrome's 2 MB URL limit (${kb(href.length)}); shrink the assets or use the loader pattern`);
