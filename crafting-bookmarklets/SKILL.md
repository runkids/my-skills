---
name: crafting-bookmarklets
description: Builds bookmarklets that fit the job — a one-shot action, an on/off toggle, a floating tool panel, a page overlay, a data extractor or a loader — packed with their assets into one install page anyone can use. Use when someone wants a bookmarklet, a one-click tool for the bookmarks bar, or a small helper for any web page (reading, writing, studying, shopping, work) to share without installing an extension.
---

# Crafting bookmarklets

A bookmarklet is a `javascript:` URL saved as a bookmark: clicked, it runs in the open page, with that page's origin, cookies and DOM. Nothing is installed, so deleting the bookmark removes it completely.

The deliverable is an **install page**: one HTML file with a button to drag to the bookmarks bar. Hand that file over; nobody needs the source to use it.

Assume the person using it is not a developer: they see the page and the toast, never the console. Every message the tool shows is written for them, in their language.

## 1. Pick the pattern

Match the job to one pattern and start from its template in `patterns/`:

| The job | Pattern | Template |
|---|---|---|
| Do one thing and finish (copy the title and link, tidy a page for printing) | one-shot | `patterns/one-shot.js` |
| Turn an effect on, then off again (dark mode, bigger text, hide distractions) | toggle | `patterns/toggle.js` |
| Several actions, inputs or live readouts (word count, timer, glossary) | panel | `patterns/panel.js` |
| Mark things on the page (where links go, a highlighted word) | overlay | `patterns/overlay.js` |
| Take content off the page (table to spreadsheet, list of links) | extract | `patterns/extract.js` |
| Changes often, or too large to inline | loader | `patterns/loader.js` |

More jobs by area (work, everyday, writing, education), each mapped to a pattern: `references/ideas.md`.

Asking the user for a value belongs in a panel field. Check `references/limits.md` § "When a bookmarklet is the wrong tool" before going further: jobs that run without a click, or need extension privileges, end here with that recommendation.

Done when: one pattern is named and the user's job maps onto it.

## 2. Write the source

Copy the template and change what it does, keeping its skeleton:

- **Function body.** `build.mjs` wraps the source in a function, so a top-level `return` ends it. Binary assets arrive as `assetBlob(name)`, JSON and text as `ASSETS[name]`.
- **Re-runnable.** A second click closes the panel, undoes the toggle or overlay, or repeats the one-shot cleanly. The prefixed id (`bm-…`) of the element it adds is the state.
- **Quiet feedback.** Report in a toast, the panel's log or the console; ask in a panel field. Browser dialogs freeze the page and any automation driving it.
- **Page-safe UI.** Panels and overlays live in a Shadow DOM, built with `createElement` so Trusted Types pages accept it.
- **Through the page's own doors.** Typing into framework inputs, handing over files and calling the page's API: `references/page-interop.md`.

Done when: every action the user asked for is in the source, and running it twice leaves the page as the pattern promises.

## 3. Build the install page

```bash
node scripts/build.mjs my-tool.js \
  --asset chime=./chime.mp3 --asset fixtures=./fixtures.json \
  --title "My tool" --about "What it does, in one line" \
  --lang en --out my-tool.html --emit-js my-tool.run.js
```

- `--lang` sets the install page's language: `en`, `zh-Hant` or `zh-Hans`.
- The output line gives the bookmarklet's size; past 2 MB it warns. Shrink or move to the loader per `references/limits.md` § Size.
- `--emit-js` writes the exact script the bookmark runs, for step 4.

Done when: the build prints the size without a warning.

## 4. Verify on the target page

Run the emitted script on the real target page, in a browser you drive (a headless session works): open the page, evaluate the contents of the `--emit-js` file, then exercise every action.

- Check the target's CSP and Trusted Types first: `references/limits.md`.
- Run it a second time and confirm the pattern's re-run behaviour.
- Watch the console and the page's own reaction (the message arrives, the form validates, the file uploads).

Done when: every action worked on the target page, the second run behaved, and the console shows no errors from the bookmarklet.

## 5. Hand over

Give the user the install page's path, and tell them:

- Drag the button to the bookmarks bar, then click it on the target page; clicking it on the install page does nothing. On a phone or tablet, the install page's "Copy the code" button and steps apply instead.
- To update, delete the old bookmark and drag the new one.
- What it changes on the page and what it sends anywhere (messages, uploads, other sites), so nobody is surprised by it.
- What was not verified (another browser, a phone, another page).
