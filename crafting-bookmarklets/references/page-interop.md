# Acting on the page like a user

A bookmarklet runs in the page's own origin, with its cookies and storage. Drive the page through the same doors a user would, so its own validation, state and network code run.

## Typing into inputs

Frameworks (React, Vue, Svelte) keep the value in their own state. A plain `input.value = 'x'` changes the DOM but not that state, and the next render puts the old value back. Set it through the prototype's setter, then fire the event the framework listens to:

```js
function typeInto(el, text) {
  const proto = Object.getPrototypeOf(el); // HTMLInputElement / HTMLTextAreaElement / HTMLSelectElement prototype
  Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text);
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
}
```

- Checkbox or radio: set `checked` through the same descriptor trick, then fire `click` or `change`.
- `contenteditable` editors: focus the element, then `document.execCommand('insertText', false, text)`. Deprecated, still the one path most editors observe.
- After typing, give the framework a tick before clicking submit: `await new Promise((r) => setTimeout(r, 50))`. Buttons enabled by the new value are still disabled in the same tick.

## Clicking and finding

- Find controls by what a user reads: `aria-label`, button text, `name`. Those survive restyles; generated class names do not.
- Check `disabled` before clicking, and report why when it is (the input's placeholder often says).
- Elements that appear later: poll with a deadline rather than a fixed sleep.

```js
async function waitFor(selector, ms = 5000) {
  const end = Date.now() + ms;
  for (;;) {
    const el = document.querySelector(selector);
    if (el) return el;
    if (Date.now() > end) throw new Error(`${selector} did not appear`);
    await new Promise((r) => setTimeout(r, 100));
  }
}
```

## Files

Hand a file to the page's own `<input type="file">`, so its upload code runs:

```js
const input = document.querySelector('input[type=file]');
const transfer = new DataTransfer();
transfer.items.add(new File([assetBlob('photo')], 'photo.png', { type: 'image/png' }));
input.files = transfer.files;
input.dispatchEvent(new Event('change', { bubbles: true }));
```

## The page's own API

When there is no UI for an action, call the page's API from the page: `fetch` to the same origin carries its cookies, and CORS treats it as the page. Read what the page itself uses (a non-HttpOnly token cookie, a config file it fetches, `localStorage`), read it inside the call, and send it only to that page's own backend. Return results to the user without the secret in them.

## Opening and leaving

- `location.reload()` and clearing the page's own cookie (`document.cookie = 'name=; path=/; max-age=0'`) are fine for "start as a new user". HttpOnly cookies cannot be cleared from script.
- Dialogs (`alert`, `confirm`, `prompt`) freeze the page and any automation driving it. Ask for input in a panel field instead, and report in a toast or the panel's log.
