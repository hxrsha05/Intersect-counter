// Light and dark switch. Loaded in <head> so the page never flashes the wrong theme.
// Until someone chooses, each page keeps its own default. Sun and moon icons: Lucide (vendor/LUCIDE-LICENSE).
(() => {
  const fallback = document.currentScript.dataset.default || 'light';
  const root = document.documentElement;
  const icon = paths => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`;
  const SUN = icon('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>');
  const MOON = icon('<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>');
  let button;
  function apply() {
    const theme = localStorage.getItem('theme') || fallback;
    root.dataset.theme = theme;
    if (!button) return;
    const label = `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`;
    button.innerHTML = theme === 'dark' ? SUN : MOON;
    button.title = label;
    button.setAttribute('aria-label', label);
  }
  apply();
  addEventListener('storage', apply);  // keep other open tabs in step
  addEventListener('DOMContentLoaded', () => {
    button = document.createElement('button');
    button.type = 'button';
    button.className = 'theme';
    button.onclick = () => {
      localStorage.setItem('theme', root.dataset.theme === 'dark' ? 'light' : 'dark');
      apply();
    };
    const before = document.querySelector('#out, nav a.btn');
    if (before) before.before(button);
    else document.querySelector('main').appendChild(button);  // sign-in page: top corner
    apply();
  });
})();
