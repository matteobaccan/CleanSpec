// Renders the TeX that Pandoc leaves in .math spans, and keeps the contents
// sidebar open on wide screens (it is a <details> so it collapses on phones).
document.addEventListener('DOMContentLoaded', () => {
  if (window.katex) {
    for (const el of document.querySelectorAll('span.math')) {
      window.katex.render(el.textContent, el, {
        displayMode: el.classList.contains('display'),
        throwOnError: false,
      });
    }
  }

  const sidebar = document.getElementById('sidebar');
  if (sidebar) {
    const wide = window.matchMedia('(min-width: 960px)');
    const sync = () => { sidebar.open = wide.matches; };
    sync();
    wide.addEventListener('change', sync);
    const current = sidebar.querySelector('[aria-current="page"]');
    if (current && wide.matches) current.scrollIntoView({ block: 'center' });
  }
});
