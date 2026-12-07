// Tailwind settings for site/aether-tube.html. Rebuild from the repo folder with:
//   tailwindcss -c tools-src/aether.tailwind.js -i tools-src/aether.in.css -o site/css/tools/aether-tube.css --minify
module.exports = {
  content: { relative: true, files: ['../site/aether-tube.html'] },
  darkMode: 'class',
  theme: { extend: {
    fontFamily: { sans: ['Inter', 'system-ui', 'sans-serif'], mono: ['"JetBrains Mono"', 'monospace'] },
    colors: { studio: { 950: '#07090e', 900: '#0d1119', 850: '#131924', 800: '#1a2232', 700: '#273247' } }
  } }
};
