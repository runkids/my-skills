// Toggle: the first click turns an effect on, the next turns it off. The marker element is the state.
// Use for: dark mode on any site, larger reading text, hide distractions, outline every element.

const ID = 'bm-dark-mode';
const existing = document.getElementById(ID);
if (existing) {
  existing.remove();
  return;
}

const style = document.createElement('style');
style.id = ID;
// Invert the page, then invert pictures and video back so they keep their real colours
style.textContent = `
  html { filter: invert(1) hue-rotate(180deg) !important; background: #fff !important; }
  img, video, picture, canvas, iframe, [style*="background-image"] { filter: invert(1) hue-rotate(180deg) !important; }
`;
document.head.append(style);
