/* ZakkMG.com: the Sewer Babies bible. Two small jobs:
   1. "Copy canon citation" puts a citation for the bible on the clipboard.
   2. The contents bar lights up the section you're reading. */
(function () {
  var CITATION = "Zakk M.G.’s Sewer Babies: Official Series Lore Bible, v1.0.0 (published December 1, 2026). Pheasant Couch Productions. https://zakkmg.com/sewer-babies";

  var btn = document.querySelector(".sb-cite");
  var out = document.querySelector(".sb-copied");
  var timer = null;
  function say(text) {
    if (!out) return;
    out.textContent = text;
    clearTimeout(timer);
    timer = setTimeout(function () { out.textContent = ""; }, 6000);
  }
  function fallback() {
    var ta = document.createElement("textarea");
    ta.value = CITATION;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed"; ta.style.top = "0"; ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    say(ok ? "✔ Copied to clipboard!" : "Copy this: " + CITATION);
  }
  if (btn) btn.addEventListener("click", function () {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(CITATION).then(function () { say("✔ Copied to clipboard!"); }, fallback);
    } else fallback();
  });

  /* the contents bar follows along */
  var links = document.querySelectorAll(".sb-nav a[data-sec]");
  if (!("IntersectionObserver" in window) || !links.length) return;
  var current = null;
  function mark(id) {
    if (id === current) return;
    current = id;
    links.forEach(function (a) {
      if (a.getAttribute("data-sec") === id) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
  }
  var seen = {};
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { seen[e.target.id] = e.isIntersecting; });
    var first = null;
    links.forEach(function (a) { var id = a.getAttribute("data-sec"); if (!first && seen[id]) first = id; });
    mark(first);
  }, { rootMargin: "-30% 0px -55% 0px" });
  links.forEach(function (a) { var s = document.getElementById(a.getAttribute("data-sec")); if (s) io.observe(s); });
})();
