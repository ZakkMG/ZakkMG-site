// Tailwind settings for site/crt-glitch-studio.html. Rebuild from the repo folder with:
//   tailwindcss -c tools-src/crt.tailwind.js -i tools-src/crt.in.css -o site/css/tools/crt-glitch-studio.css --minify
module.exports = {
  content: { relative: true, files: ['../site/crt-glitch-studio.html'] },
  darkMode: 'class',
  theme: { extend: {
    fontFamily: { sans: ['Inter', 'system-ui', 'sans-serif'], mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'] },
    colors: { studio: { bg: '#0d0f14', panel: '#161a23', card: '#1d222e', border: '#282f3f', cyan: '#00f0ff', magenta: '#ff2a85', amber: '#ffb800' } }
  } }
};
