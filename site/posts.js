/* =====================================================================
   ZAKKMG.COM: THE POSTS
   Every post on the site is a block in POSTS below. Open this file in
   Notepad, copy a block, change it, save. Newest first: the order here is
   the order on the page.

   section   which tab it goes under:
               "news"      News
               "politics"  Politics & Society
               "blog"      Blog Logs
   slug      the post's own address: "mainframe-initialized" becomes
             zakkmg.com/#mainframe-initialized. Lowercase words with dashes,
             and never the same as another post's.
   when      the line above the title (a date, or "Short commentary", anything)
   title     the heading
   tags      little labels under the post, or [] for none
   quote     a pull quote shown in a box after the text, or "" for none
   body      the words, between the two backticks ` (the key left of 1).
             A blank line starts a new paragraph. Wrap a word in *stars*
             for italics. The one character that can't go inside is
             another backtick: use ’ instead.
   ===================================================================== */

window.POSTS = [

  {
    section: "news",
    slug: "mainframe-initialized",
    when: "November 11, 2026",
    title: "ZakkMG.com Mainframe Initialized",
    tags: ["System Release", "Hub Update"],
    quote: "",
    body: `
The foundational architecture for the new home base is officially live. Bringing together decentralized commentary, creative fiction, software pipelines, and direct links to Pheasant Couch Productions into a clean electric-violet terminal.
`
  },

  {
    section: "politics",
    slug: "algorithmic-panopticon",
    when: "Featured essay · October 2026",
    title: "The Algorithmic Panopticon vs. Sovereign Sanity",
    tags: [],
    quote: "When compliance is automated, dissent must become an artisanal craft.",
    body: `
As corporate platforms consolidate discourse into sanitized, automated funnels, human individuality becomes a liability. True political sovereignty today demands opting out of convenience-driven surveillance grids, supporting independent creators, and preserving the right to build weird, unapologetic digital spaces that algorithms cannot categorize.
`
  },

  {
    section: "politics",
    slug: "dogma-technocracy",
    when: "Short commentary",
    title: "Dogma, Technocracy, and the Loss of Wonder",
    tags: [],
    quote: "",
    body: `
Examining how rigid political orthodoxy on both sides tries to mechanize human morality into binary scorecards. Real growth happens in the messy, unmapped gray areas of culture and creative freedom.
`
  },

  {
    section: "blog",
    slug: "stupent-yokes-zeunhot",
    when: "Worldbuilding Journal #04",
    title: "Excavating the Lore of Stupent Yokes & Zeun’hot",
    tags: ["Worldbuilding"],
    quote: "",
    body: `
Writing fictional bibles is an exercise in structural madness. When you map out imaginary geologies, archaic dialects, and discarded political dynasties, the world starts telling *you* how it wants to be built. More script notes and draft excerpts dropping soon.
`
  },

  /* ---- COPY THIS BLOCK FOR A NEW POST (and move it to the top) ----
  {
    section: "blog",
    slug: "my-new-post",
    when: "December 1, 2026",
    title: "The title",
    tags: [],
    quote: "",
    body: `
First paragraph.

Second paragraph.
`
  },
  ------------------------------------------------------------------ */

];


/* =====================================================================
   PROJECTS & GAMES: the cards on that tab. Not posts: these stay put.
   status is the little note next to the name, "" for none.
   ===================================================================== */

window.PROJECTS = [
  {
    name: "Zakk M.G.’s Sewer Babies",
    status: "adult animation · bible v1.0",
    text: "Beneath an eternal, crumbling New York, mutated toddlers wage a daily war against corporate meat-packers. The series bible: premise, rules, sector map and the first episodes.",
    link: "/sewer-babies",
    button: "Open the bible"
  },
  {
    name: "Pew Pew Pest Control",
    status: "in closed testing",
    text: "A 3D kitchen shooter. Clear out the infestation before time runs out.",
    link: "https://pheasantcouch.com/pew-pew-pest-control",
    button: "See the game"
  },
  {
    name: "Syntax: Zero",
    status: "free, play now",
    text: "A word game with a daily leaderboard, in the browser.",
    link: "https://pheasantcouch.com/syntax-zero",
    button: "Play it"
  },
  {
    name: "Pheasant Couch Productions",
    status: "",
    text: "The studio I make games under, plus free tools: auto mastering, a vocal tuner, a voice modulator, a music visualizer and my handwriting font. They're all on the Free Tools tab too.",
    link: "https://pheasantcouch.com/",
    button: "Visit the studio"
  },
  {
    name: "Zakk M.G.’s Automaton Drafting Band",
    status: "two albums",
    text: "Behold, the olde songs, and Behold: the Present!, the modern set.",
    link: "https://open.spotify.com/artist/72TR6QnQMdMLGcuAD3hWJf",
    button: "Listen on Spotify"
  }
];

/* =====================================================================
   FREE TOOLS: the cards on the "05 Free Tools" tab.
   where: "here" for tools on ZakkMG.com, "pheasantcouch" for the ones
   on pheasantcouch.com. Same fields as the projects above.
   ===================================================================== */

window.TOOLS = [
  {
    where: "here",
    name: "CRT Glitch Studio",
    status: "video effect · free",
    text: "Turn any clip into an old CRT TV: scanlines, VHS tracking, dot crawl, rainbowing, a magnet on the screen, a TV you have to slap, and scrambled-cable squiggly vision. Save it as a video or an overlay layer.",
    link: "/crt-glitch-studio",
    button: "Open the studio"
  },
  {
    where: "here",
    name: "Ki Blast VFX",
    status: "hand tracking · free",
    text: "Fire an energy wave, a finger beam or ki blasts with your own hands, aimed where your fingers point. Live on your webcam, or upload a clip and fine-tune every shot on a timeline. The energy lights up the scene like real light. Exports with sound.",
    link: "/ki-blast",
    button: "Charge it up"
  },
  {
    where: "here",
    name: "Aether-Tube VFX",
    status: "3D hologram · free",
    text: "A giant glowing head in a sci-fi containment tube (Zordon style), a wizard's throne room with fire and smoke, or a real lava lamp where your face is one of the bubbles. Use the built-in head, your webcam or a photo, make it talk with your mic, and record it.",
    link: "/aether-tube",
    button: "Enter the tube"
  },
  {
    where: "pheasantcouch",
    name: "Auto Mastering",
    status: "audio · free WAV",
    text: "A streaming-ready master of your song, no sign-up and no upload.",
    link: "https://pheasantcouch.com/mastering",
    button: "Master a song"
  },
  {
    where: "pheasantcouch",
    name: "Vocal Tuner",
    status: "audio · free WAV",
    text: "Autotune-style pitch correction: pick a key, natural or hard tune, add a harmony.",
    link: "https://pheasantcouch.com/vocal-tuner",
    button: "Tune a vocal"
  },
  {
    where: "pheasantcouch",
    name: "Voice Modulator",
    status: "audio · free WAV",
    text: "Robot, radio, giant, ghost and more, for game and video voices.",
    link: "https://pheasantcouch.com/voice-modulator",
    button: "Change a voice"
  },
  {
    where: "pheasantcouch",
    name: "Music Visualizer",
    status: "video · free",
    text: "Ten scenes for your own songs, full screen, with a record button.",
    link: "https://pheasantcouch.com/music-visualizer",
    button: "Light it up"
  },
  {
    where: "pheasantcouch",
    name: "ZakkMG Hand",
    status: "font · free (OFL)",
    text: "My own handwriting as a font, Regular and Bold, free for anything.",
    link: "https://pheasantcouch.com/zakkmg-hand",
    button: "Get the font"
  }
];
