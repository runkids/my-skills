// Extract: reads data off the page and hands it over as a download (or the clipboard).
// Use for: a table to CSV, every image URL, the links on a page as Markdown.

const rows = [...document.querySelectorAll('table tr')].map((tr) =>
  [...tr.cells].map((cell) => cell.innerText.trim()),
);
if (!rows.length) {
  toast('No table on this page');
  return;
}

const csv = rows
  .map((cells) => cells.map((v) => (/[",\n]/.test(v) ? `"${v.replaceAll('"', '""')}"` : v)).join(','))
  .join('\n');
// BOM so spreadsheet apps read UTF-8
const blob = new Blob(['\uFEFF', csv], { type: 'text/csv' });
const a = Object.assign(document.createElement('a'), {
  href: URL.createObjectURL(blob),
  download: `${document.title || 'table'}.csv`,
});
a.click();
setTimeout(() => URL.revokeObjectURL(a.href), 1000);
toast(`Saved ${rows.length} rows`);

function toast(text) {
  const el = document.createElement('div');
  el.textContent = text;
  el.style.cssText =
    'position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:2147483647;padding:8px 14px;border-radius:8px;background:#1f2328;color:#fff;font:13px system-ui,sans-serif';
  document.body.append(el);
  setTimeout(() => el.remove(), 2500);
}
