// Overlay: marks elements on the page with boxes and labels, kept in place on scroll and resize.
// Use for: show where each link really goes, highlight a word on the page, flag images without alt.
// Clicking again removes the marks and their listeners.

const HOST_ID = 'bm-overlay';
const existing = document.getElementById(HOST_ID);
if (existing) {
  existing.cleanup();
  return;
}

const shadowHost = document.createElement('div');
shadowHost.id = HOST_ID;
// The overlay never takes a click from the page
shadowHost.style.cssText = 'position:absolute;inset:0 auto auto 0;pointer-events:none;z-index:2147483647';
const root = shadowHost.attachShadow({ mode: 'open' });
const style = document.createElement('style');
style.textContent = `
  .box { position: absolute; outline: 2px solid #d97706; background: rgb(217 119 6 / .08); }
  .label { position: absolute; top: -18px; left: 0; padding: 0 4px; background: #d97706; color: #fff;
    font: 11px/16px system-ui, sans-serif; white-space: nowrap; }
`;
root.append(style);
document.body.append(shadowHost);

// Links that leave this site, labelled with the site they lead to
const targets = [...document.querySelectorAll('a[href]')].filter(
  (a) => /^https?:$/.test(a.protocol) && a.hostname !== location.hostname && a.getClientRects().length,
);
const boxes = targets.map((el) => {
  const box = document.createElement('div');
  box.className = 'box';
  const label = document.createElement('span');
  label.className = 'label';
  label.textContent = el.hostname;
  box.append(label);
  root.append(box);
  return box;
});

function place() {
  targets.forEach((el, i) => {
    const r = el.getBoundingClientRect();
    Object.assign(boxes[i].style, {
      left: `${r.left + scrollX}px`,
      top: `${r.top + scrollY}px`,
      width: `${r.width}px`,
      height: `${r.height}px`,
    });
  });
}
let frame = 0;
const schedule = () => {
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(place);
};
addEventListener('resize', schedule);
addEventListener('scroll', schedule, true);
shadowHost.cleanup = () => {
  removeEventListener('resize', schedule);
  removeEventListener('scroll', schedule, true);
  shadowHost.remove();
};
place();
toast(targets.length ? `${targets.length} links lead to other sites` : 'No links to other sites');

function toast(text) {
  const el = document.createElement('div');
  el.textContent = text;
  el.style.cssText =
    'position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:2147483647;padding:8px 14px;border-radius:8px;background:#1f2328;color:#fff;font:13px system-ui,sans-serif';
  document.body.append(el);
  setTimeout(() => el.remove(), 2500);
}
