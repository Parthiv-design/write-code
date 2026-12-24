let tutStep = 0;
let rulesVisible = true;
let podiumShown = false;

const TUTORIAL_SLIDES = [
  {
    icon: "🏆",
    title: "1. Hunt for the Hidden Gold!",
    desc: "There are 20 locked Vault Boxes. One box hides the Gold Chest! Take turns tapping boxes to find the Gold before you run out of Hearts (❤️)."
  },
  {
    icon: "💣",
    title: "2. Use Numbers to Dodge Bombs!",
    desc: "Safe boxes show a number (0 to 4). That number tells you how many Bombs are touching that box (Up, Down, Left, or Right). Hit a bomb and BOOM—you lose 2 Hearts!"
  },
  {
    icon: "📡",
    title: "3. Follow the Secret Radar!",
    desc: "Every safe box also pings your Radar: 🔥 Super Close (1–2 boxes away), 🌡️ Getting Warm (3–6 away), or ❄️ Far Away (7+ away)!"
  },
  {
    icon: "🔮",
    title: "4. Watch Out for Magic Idols!",
    desc: "One box hides a glowing Purple Idol. Opening it gives you +500 Bonus Points and +1 Heart, BUT it scrambles all the numbers on the board!"
  },
  {
    icon: "⏱️",
    title: "5. Beat the 10-Second Clock & Shop!",
    desc: "Pick fast! Answering in under 3 seconds earns a +100 Speed Bonus, while taking over 10 seconds costs 1 Heart. Clear a floor to buy Shields and Scanners in the Shop!"
  }
];

const ICONS = {
  vault: `<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" stroke-width="2">
    <rect x="3" y="3" width="18" height="18" rx="3" fill="#1e293b"/>
    <circle cx="12" cy="12" r="4" stroke="#facc15"/>
    <line x1="12" y1="6" x2="12" y2="8" stroke="#facc15"/>
    <line x1="12" y1="16" x2="12" y2="18" stroke="#facc15"/>
    <line x1="6" y1="12" x2="8" y2="12" stroke="#facc15"/>
    <line x1="16" y1="12" x2="18" y2="12" stroke="#facc15"/>
  </svg>`,
  treasure: `<svg width="36" height="36" viewBox="0 0 24 24" fill="#facc15" stroke="#fef08a" stroke-width="1.5">
    <path d="M3 9l9-5 9 5v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V9z"/>
    <rect x="10" y="11" width="4" height="5" rx="1" fill="#854d0e"/>
  </svg>`,
  bomb: `<svg width="36" height="36" viewBox="0 0 24 24" fill="#ef4444" stroke="#fca5a5" stroke-width="1.5">
    <circle cx="11" cy="14" r="6"/>
    <path d="M15 9l3-3M18 4l2 2M19 3l1-1" stroke="#facc15" stroke-width="2" stroke-linecap="round"/>
  </svg>`,
  idol: `<svg width="36" height="36" viewBox="0 0 24 24" fill="#c084fc" stroke="#f3e8ff" stroke-width="1.5">
    <polygon points="12 2 19 8 17 21 7 21 5 8 12 2"/>
    <circle cx="9.5" cy="11" r="1" fill="#1e1b4b"/>
    <circle cx="14.5" cy="11" r="1" fill="#1e1b4b"/>
    <path d="M9 16h6" stroke="#1e1b4b" stroke-width="2"/>
  </svg>`,
  scrambled: `<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#c084fc" stroke-width="2">
    <path d="M3 12h4l3-7 4 14 3-7h4"/>
  </svg>`
};

function setVisible(id, visible) {
  const el = document.getElementById(id);
  if (visible) el.classList.remove("hidden");
  else el.classList.add("hidden");
}

function renderTutorial() {
  const slide = TUTORIAL_SLIDES[tutStep];
  document.getElementById("tut-step-badge").innerText = `STEP ${tutStep + 1} OF ${TUTORIAL_SLIDES.length}`;
  document.getElementById("tut-icon").innerText = slide.icon;
  document.getElementById("tut-title").innerText = slide.title;
  document.getElementById("tut-desc").innerText = slide.desc;

  document.getElementById("tut-dots").innerHTML = TUTORIAL_SLIDES
    .map((_, i) => `<span class="tut-dot ${i === tutStep ? "active" : ""}"></span>`)
    .join("");

  document.getElementById("tut-prev").disabled = (tutStep === 0);
  const nextBtn = document.getElementById("tut-next");
  nextBtn.innerText = (tutStep === TUTORIAL_SLIDES.length - 1) ? "Got It! Start Over ↺" : "Next ➡️";
}

function changeTutorialStep(delta) {
  tutStep += delta;
  if (tutStep >= TUTORIAL_SLIDES.length) tutStep = 0;
  if (tutStep < 0) tutStep = 0;
  renderTutorial();
}

function toggleTutorial(forceState) {
  rulesVisible = (typeof forceState === "boolean") ? forceState : !rulesVisible;
  setVisible("tutorial-content", rulesVisible);
  setVisible("tut-step-badge", rulesVisible);
  setVisible("tut-dots", rulesVisible);
  document.getElementById("tut-toggle-btn").innerText = rulesVisible
    ? "Hide Rules ▲"
    : "📖 Show How to Play ▼";
}

function playRevealTone(freq, duration) {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    const ctx = new AudioCtx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.18, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + duration);
  } catch (e) {}
}

function triggerDramaticPodium(st) {
  if (podiumShown) return;
  podiumShown = true;

  setVisible("podium-card", true);
  setVisible("calculating-screen", true);
  setVisible("final-results-screen", false);
  setVisible("board-card", false);
  setVisible("shop-card", false);

  const ranked = [...st.players].sort((a, b) => b.score - a.score).slice(0, 3);
  const titleEl = document.getElementById("podium-title");
  const reasonEl = document.getElementById("podium-reason");
  const listEl = document.getElementById("podium-list");

  reasonEl.innerText = st.exported_json ? st.exported_json.reason : "The vault doors have sealed!";
  listEl.innerHTML = "";

  playRevealTone(95, 0.25);
  setTimeout(() => playRevealTone(95, 0.25), 900);
  setTimeout(() => playRevealTone(110, 0.25), 1800);
  setTimeout(() => playRevealTone(125, 0.35), 2700);
  setTimeout(() => playRevealTone(145, 0.45), 3400);

  setTimeout(() => {
    setVisible("calculating-screen", false);
    setVisible("final-results-screen", true);

    const medals = ["🥇 #1 CHAMPION", "🥈 #2 RUNNER-UP", "🥉 #3 SURVIVOR"];
    const revealOrder = new Array(2, 1, 0);

    revealOrder.forEach((rankIdx, step) => {
      if (!ranked[rankIdx]) return;
      setTimeout(() => {
        const p = ranked[rankIdx];
        const row = document.createElement("div");
        row.className = `podium-row rank-${rankIdx + 1}`;
        row.innerHTML = `
          <span>${medals[rankIdx]} — ${p.name}</span>
          <span>${p.score.toLocaleString()} PTS</span>
        `;
        listEl.prepend(row);

        if (rankIdx === 0) {
          titleEl.innerText = `👑 ${p.name} WINS THE VAULT!`;
          playRevealTone(523.25, 0.6);
        } else {
          playRevealTone(261.63 + (2 - rankIdx) * 80, 0.3);
        }
      }, step * 1000);
    });
  }, 4000);
}
