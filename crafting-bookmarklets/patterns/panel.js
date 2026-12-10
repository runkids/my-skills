// Panel: a floating tool window, isolated from the page's CSS in a Shadow DOM. Clicking again closes it.
// Use for: anything with several actions, inputs or live readouts (word counter, timer, glossary, quiz).
// The DOM is built with createElement, so pages enforcing Trusted Types still accept it.

const HOST_ID = 'bm-panel';
const existing = document.getElementById(HOST_ID);
if (existing) {
  existing.close();
  return;
}

const shadowHost = document.createElement('div');
shadowHost.id = HOST_ID;
shadowHost.style.cssText = 'position:fixed;top:12px;right:12px;width:300px;max-height:calc(100vh - 24px);z-index:2147483647';
const root = shadowHost.attachShadow({ mode: 'open' });

const style = document.createElement('style');
style.textContent = `
  * { box-sizing: border-box; }
  .panel { display: flex; flex-direction: column; max-height: calc(100vh - 24px); background: #fff; color: #1f2328;
    border: 1px solid #d0d7de; border-radius: 10px; box-shadow: 0 8px 28px rgb(0 0 0 / .18);
    font: 13px/1.5 system-ui, -apple-system, sans-serif; overflow: hidden; }
  header { display: flex; justify-content: space-between; align-items: center; padding: 8px 12px; border-bottom: 1px solid #d0d7de; }
  h1 { margin: 0; font-size: 14px; }
  .body { padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
  .row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  button, input { font: inherit; }
  button { height: 28px; padding: 0 10px; border: 1px solid #d0d7de; border-radius: 6px; background: #f6f8fa; cursor: pointer; }
  button:hover { border-color: #2563eb; }
  input { height: 28px; padding: 0 8px; border: 1px solid #d0d7de; border-radius: 6px; flex: 1; }
  ol { margin: 0; padding-left: 18px; font-size: 12px; max-height: 120px; overflow-y: auto; }
  .bad { color: #cf222e; }
  .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; text-align: center; }
  .stats b { display: block; font-size: 18px; }
  .hint { margin: 0; color: #59636e; font-size: 12px; }
`;

// h('button', { onclick }, 'Label'): props go on the element, strings become text
function h(tag, props = {}, ...children) {
  const el = Object.assign(document.createElement(tag), props);
  el.append(...children);
  return el;
}

const logList = h('ol');
function log(text, ok = true) {
  logList.prepend(h('li', { className: ok ? '' : 'bad' }, `${new Date().toLocaleTimeString()} ${text}`));
}
async function step(label, action) {
  try {
    await action();
    log(label);
  } catch (error) {
    log(`${label}: ${error.message}`, false);
  }
}

// Live counts of whatever text is selected on the page. CJK characters count one each,
// other scripts count by word; reading time assumes ~250 words or ~400 CJK characters a minute.
const CJK = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/gu;
function measure(text) {
  const cjk = (text.match(CJK) ?? []).length;
  const words = (text.replace(CJK, ' ').match(/[\p{L}\p{N}]+(?:['’-][\p{L}\p{N}]+)*/gu) ?? []).length;
  const chars = [...text.replace(/\s/g, '')].length;
  const minutes = Math.max(1, Math.ceil(words / 250 + cjk / 400));
  return { count: cjk + words, chars, minutes };
}
const cells = { count: h('b', {}, '0'), chars: h('b', {}, '0'), minutes: h('b', {}, '–') };
let last = '';
function update() {
  const selection = getSelection();
  // Selecting inside the panel itself changes nothing
  if (selection.anchorNode && shadowHost.contains(selection.anchorNode)) return;
  const text = selection.toString();
  if (!text.trim()) return;
  last = text;
  const m = measure(text);
  cells.count.textContent = m.count;
  cells.chars.textContent = m.chars;
  cells.minutes.textContent = `${m.minutes} min`;
}
document.addEventListener('selectionchange', update);
// Removing the panel also stops listening
const close = () => {
  document.removeEventListener('selectionchange', update);
  shadowHost.remove();
};

root.append(
  style,
  h('div', { className: 'panel' },
    h('header', {},
      h('h1', {}, 'Word count'),
      h('button', { ariaLabel: 'Close', onclick: close }, '✕'),
    ),
    h('div', { className: 'body' },
      h('p', { className: 'hint' }, 'Select text on the page.'),
      h('div', { className: 'stats' },
        h('span', {}, cells.count, 'words'),
        h('span', {}, cells.chars, 'characters'),
        h('span', {}, cells.minutes, 'to read'),
      ),
      h('div', { className: 'row' },
        h('button', {
          onclick: () => step('Copied the counts', () => {
            if (!last.trim()) throw new Error('select some text first');
            const m = measure(last);
            return navigator.clipboard.writeText(`${m.count} words, ${m.chars} characters, ${m.minutes} min read`);
          }),
        }, 'Copy counts'),
      ),
      logList,
    ),
  ),
);
shadowHost.close = close;
document.body.append(shadowHost);
