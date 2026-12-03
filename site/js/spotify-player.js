/* The Spotify player for Zakk M.G.'s Automaton Drafting Band.
   Nothing from Spotify loads until a visitor presses the button: Spotify's player
   brings Spotify's own cookies, so it waits to be asked. After the first press the
   browser remembers, and the player loads by itself on later visits.
   The markup is a <div class="spotify" data-spotify="artist/ID"> with a button in it. */
(function () {
  var KEY = "spotify-player";
  function load(box) {
    if (box.querySelector("iframe")) return;
    var f = document.createElement("iframe");
    f.src = "https://open.spotify.com/embed/" + box.getAttribute("data-spotify") + "?utm_source=generator&theme=0";
    f.title = box.getAttribute("data-title") || "Spotify player";
    f.width = "100%";
    f.height = "352";
    f.setAttribute("frameborder", "0");
    f.setAttribute("allow", "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture");
    f.loading = "lazy";
    box.innerHTML = "";
    box.appendChild(f);
    box.classList.add("is-loaded");
  }
  function start() {
    var boxes = document.querySelectorAll(".spotify[data-spotify]");
    var remembered = false;
    try { remembered = localStorage.getItem(KEY) === "on"; } catch (e) {}
    boxes.forEach(function (box) {
      if (remembered) { load(box); return; }
      var btn = box.querySelector(".spotify-load");
      if (btn) btn.addEventListener("click", function () {
        try { localStorage.setItem(KEY, "on"); } catch (e) {}
        load(box);
      });
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
