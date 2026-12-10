# Limits: size, CSP, Trusted Types, browsers and phones

Check each one against the actual target page before promising it works there.

## Size

- Chrome caps URLs, bookmarks included, at 2 MB; `build.mjs` warns past it. Other browsers may store less: test the install there before promising support.
- Base64 grows binary assets by a third, and URL encoding grows it again (about 1.4× overall for base64). Code is rarely the problem; assets are.
- Shrink assets before dropping quality: mono, a sample rate the use needs, a sensible bitrate. Re-encoding audio far down (say 16 kHz at 20 kbps AAC) is audibly noisy; listen before shipping.
- Still too large: move the tool behind the loader pattern, or make a browser extension.

## Content Security Policy

Read the target's policy: `curl -sI <url> | grep -i content-security-policy`, plus any `<meta http-equiv="Content-Security-Policy">` in its HTML. No policy: nothing below applies.

What a strict policy tends to block is not the click itself but what the bookmarklet reaches for:

| Directive | Blocks |
|---|---|
| `script-src` | the loader pattern's `<script src>`, and any `eval` / `new Function` |
| `connect-src` | `fetch` to other origins (the page's own origin is usually allowed) |
| `style-src` | `<style>` elements and `style` attributes, when `'unsafe-inline'` is absent |
| `img-src` / `media-src` | `data:` and `blob:` URLs for images or audio you inject |

Whether the bookmarklet's own code runs under a strict `script-src` differs by browser and version. Test on the real page; when blocked, the fallback is a browser extension or a userscript manager.

## Trusted Types

Pages sending `require-trusted-types-for 'script'` reject string HTML: `innerHTML`, `insertAdjacentHTML`, `outerHTML` throw. Build the DOM with `createElement` and `textContent` (the panel and overlay patterns do), which works everywhere.

## Page styles and globals

- The page's CSS reaches into anything you append to its DOM. Put UI in a Shadow DOM (panel, overlay patterns); a `fixed` host with a top `z-index` stays above the page.
- The page may have replaced globals (`fetch`, `Array.prototype.*`, `JSON`). Rarely matters; when results are odd, suspect it.
- Prefix every id and class you add (`bm-…`) so re-runs find your own elements and nothing else.

## Browsers and phones

- Desktop Chrome, Edge, Firefox and Safari all run bookmarklets from the bookmarks bar (toggle it with ⌘⇧B / Ctrl⇧B). Test the ones the users have.
- Phones and tablets have no drag-and-drop install; the install page's "Copy the code" button and steps cover it. iOS Safari: bookmark any page, edit that bookmark and paste the `javascript:` code as its address, then open it from Bookmarks. Android Chrome: same edit, then type the bookmark's name in the address bar and tap it in the suggestions. Mobile browsers may refuse a long address: keep phone tools small or use the loader.
- Write the hand-over steps for the browsers the users actually have.

## When a bookmarklet is the wrong tool

- It must run without a click (on every page load, in the background, across tabs): a browser extension or userscript.
- Many people depend on it long term and it keeps growing: an extension, or a bookmarklet framework with a build and release process.
- It needs privileges the page lacks (other origins' cookies, tabs, downloads without a click): an extension.
