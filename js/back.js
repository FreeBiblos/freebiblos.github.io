// Android's Back closes what is open over the page (a panel, the verse bar, the dictionary) before it leaves the page
// or the app. Chrome's CloseWatcher is made for this: while one is there, Back (and Esc on a keyboard) goes to it
// instead of the history. Browsers without it keep the Back they had.
//
// Nothing has to call this file: it watches for the site's own overlays being shown and hidden, and closes one by
// pressing its own close button, so a panel added later is covered as long as it is a .panel with a .close button.
(() => {
  'use strict';
  if (!('CloseWatcher' in window)) return;
  const OVERLAYS = [['.panel', '.close'], ['#versebar', '#vb-close'], ['#dict', '#dict-close']];
  const open = () => {
    for (const [what, button] of OVERLAYS) {
      for (const el of document.querySelectorAll(what)) if (!el.hidden) return el.querySelector(button);
    }
    return null;
  };
  let watcher = null;

  function look() {
    if (!open()) {
      if (watcher) { const w = watcher; watcher = null; w.destroy(); }
      return;
    }
    if (watcher) return;
    const w = watcher = new CloseWatcher();
    w.onclose = () => {
      if (watcher === w) watcher = null;
      const button = open();
      if (button) button.click();
      look();
    };
  }
  const eyes = new MutationObserver(look);
  for (const [what] of OVERLAYS) {
    document.querySelectorAll(what).forEach((el) => eyes.observe(el, { attributes: true, attributeFilter: ['hidden'] }));
  }

  // Full screen: Back leaves it before anything else. With a panel open that press was meant for the panel.
  document.addEventListener('fullscreenchange', () => {
    if (document.fullscreenElement) return;
    const button = open();
    if (button && !leaving) button.click();
  });
  // ... but not when the reader turned full screen off in the panel itself (Aa > Full screen).
  let leaving = false;
  document.addEventListener('click', (e) => {
    if (!e.target.closest('#set-full')) return;
    leaving = true;
    setTimeout(() => { leaving = false; }, 1000);
  }, true);
})();
