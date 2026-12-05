// Tailwind settings for site/ki-blast.html. Rebuild from the repo folder with:
//   tailwindcss -c tools-src/ki.tailwind.js -i tools-src/ki.in.css -o site/css/tools/ki-blast.css --minify
module.exports = {
  content: { relative: true, files: ['../site/ki-blast.html'] },
  theme: { extend: { fontFamily: { sans: ['Inter', 'system-ui', 'sans-serif'] } } }
};
