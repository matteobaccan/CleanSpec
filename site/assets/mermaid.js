// Loaded only on pages that contain a diagram. The Mermaid URL comes from the
// data-mermaid attribute that tools/build_site.py writes on this script tag.
const tag = document.querySelector('script[data-mermaid]');
const { default: mermaid } = await import(tag.dataset.mermaid);
const dark = window.matchMedia('(prefers-color-scheme: dark)').matches;
mermaid.initialize({ startOnLoad: false, theme: dark ? 'dark' : 'neutral' });
await mermaid.run({ querySelector: 'pre.mermaid' });
