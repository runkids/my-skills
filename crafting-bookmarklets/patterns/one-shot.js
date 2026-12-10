// One-shot: does its job and leaves nothing behind but a toast that removes itself.
// Use for: copy the page's title and link, clean up a page for printing, fill a form you fill daily.

const text = `${document.title.trim() || location.hostname}\n${location.href}`;
copy(text).then(
  () => toast('Copied title and link'),
  () => toast('Could not copy on this page'),
);

// The clipboard API needs a secure page and focus; the hidden textarea covers the rest
function copy(value) {
  if (navigator.clipboard?.writeText) return navigator.clipboard.writeText(value).catch(() => legacyCopy(value));
  return legacyCopy(value);
}
function legacyCopy(value) {
  const area = Object.assign(document.createElement('textarea'), { value });
  area.style.cssText = 'position:fixed;opacity:0';
  document.body.append(area);
  area.select();
  const ok = document.execCommand('copy');
  area.remove();
  return ok ? Promise.resolve() : Promise.reject(new Error('copy failed'));
}

function toast(text) {
  const el = document.createElement('div');
  el.textContent = text;
  el.style.cssText =
    'position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:2147483647;padding:8px 14px;border-radius:8px;background:#1f2328;color:#fff;font:13px system-ui,sans-serif;box-shadow:0 4px 16px rgb(0 0 0/.2)';
  document.body.append(el);
  setTimeout(() => el.remove(), 2500);
}
