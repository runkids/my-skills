// Loader: the bookmark holds only this; the tool itself is a script you host and update freely.
// Use for: a tool that changes often, or one too large to inline. Costs: it needs a host the
// page's CSP allows in script-src, and everyone running it trusts whoever controls that URL.

const APP_URL = 'https://tools.example.com/my-tool.js';
const script = document.createElement('script');
// Defeat the cache so an update reaches everyone on their next click
script.src = `${APP_URL}?t=${Date.now()}`;
script.onerror = () => console.error(`[bookmarklet] could not load ${APP_URL} (offline, or blocked by CSP)`);
document.head.append(script);
