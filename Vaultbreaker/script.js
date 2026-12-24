let myIdx = null;
let isHost = false;
let roomCode = null;
let latestExportJson = null;
let wantSaveJson = false;
let pollInterval = null;

const isHostPage = location.pathname.toLowerCase().includes("hostjoin");

async function post(url, extraBody) {
  await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code: roomCode, player_idx: myIdx, ...extraBody }),
  });
  pollState();
}

async function createHostRoom() {
  const name = document.getElementById("host-name").value.trim();
  const max_players = document.getElementById("maxPlayers").value;
  wantSaveJson = document.getElementById("save-json").checked;

  const res = await fetch("/create_host", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, max_players, save_json: wantSaveJson }),
  });
  const data = await res.json();

  roomCode = data.code;
  myIdx = data.player_idx;
  isHost = true;
  podiumShown = false;
  window.autoCollapsedRules = false;

  setVisible("host-screen", false);
  setVisible("game-screen", true);
  pollInterval = setInterval(pollState, 500);
  pollState();
}

async function joinPlayerRoom() {
  const code = document.getElementById("join-code").value.trim().toUpperCase();
  const name = document.getElementById("player-name").value.trim();

  const res = await fetch("/join", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, name }),
  });
  const data = await res.json();

  if (!res.ok) {
    document.getElementById("join-err").innerText = data.error;
    return;
  }

  roomCode = data.code;
  myIdx = data.player_idx;
  isHost = false;
  podiumShown = false;
  window.autoCollapsedRules = false;

  setVisible("player-screen", false);
  setVisible("game-screen", true);
  pollInterval = setInterval(pollState, 500);
  pollState();
}

function downloadResults() {
  if (!latestExportJson) return;
  const blob = new Blob([JSON.stringify(latestExportJson, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `match_results_${roomCode}.json`;
  a.click();
}

async function pollState() {
  if (!roomCode) return;
  const res = await fetch(`/state?code=${encodeURIComponent(roomCode)}`);
  if (!res.ok) return;
  const st = await res.json();

  if (st.started && !window.autoCollapsedRules) {
    window.autoCollapsedRules = true;
    toggleTutorial(false);
  }

  latestExportJson = st.exported_json;

  if (st.ended) {
    triggerDramaticPodium(st);
  }

  document.getElementById("disp-code").innerText = st.code;
  document.getElementById("disp-floor").innerText = st.floor;
  document.getElementById("disp-timer").innerText =
    st.started && !st.shop_open && !st.ended ? st.time_left + "s" : "--";

  setVisible("start-btn", isHost && !st.started);
  setVisible("cashout-btn", isHost && st.started && !st.ended);
  setVisible("stop-btn", isHost && st.started && !st.ended);
  setVisible("download-btn", isHost && st.ended && wantSaveJson && Boolean(latestExportJson));
  setVisible("new-room-btn", isHost && st.ended);
  setVisible("shop-card", !st.ended && st.shop_open);
  setVisible("next-floor-btn", isHost && !st.ended && st.shop_open);
  setVisible("board-card", !st.ended && st.started && !st.shop_open);

  document.getElementById("players-list").innerHTML = st.players
    .map((p, i) => {
      let rowClass = "player-row";
      if (!p.alive) rowClass += " dead";
      else if (st.started && !st.shop_open && !st.ended && i === st.turn_idx) rowClass += " active-turn";

      return `
        <div class="${rowClass}">
          <span>${i === 0 ? "👑 " : ""}${p.name} ${i === myIdx ? "(You)" : ""}</span>
          <span>${p.score} pts | ❤️${p.attempts} 🛡️${p.shields} 📡${p.emps}</span>
        </div>
      `;
    })
    .join("");

  if (st.started && !st.shop_open && !st.ended) {
    const myTurn = st.turn_idx === myIdx;
    const me = st.players[myIdx];

    document.getElementById("turn-banner").innerText = myTurn
      ? "YOUR TURN — Tap a Vault Box!"
      : `Waiting for ${st.players[st.turn_idx].name}...`;

    setVisible("emp-btn", Boolean(myTurn && me && me.emps > 0));

    document.getElementById("grid").innerHTML = st.display
      .map((val, idx) => {
        let cls = "box";
        let inner = "";

        if (val === "?") {
          inner = `${ICONS.vault}<span class="box-num">#${idx}</span>`;
        } else if (val === "!" || val === "*") {
          cls += " trap";
          inner = `${ICONS.bomb}<span class="box-num">BOMB</span>`;
        } else if (val === "$") {
          cls += " treasure";
          inner = `${ICONS.treasure}<span class="box-num">GOLD</span>`;
        } else if (val === "&") {
          cls += " idol";
          inner = `${ICONS.idol}<span class="box-num">IDOL</span>`;
        } else if (val === "#") {
          cls += " idol";
          inner = `${ICONS.scrambled}<span class="box-num">SCRAMBLED</span>`;
        } else {
          if (val === "0") cls += " safe-zero";
          inner = `<span class="box-clue">${val}</span><span class="box-num">BOMBS</span>`;
        }

        const disabled = !myTurn || val !== "?" ? "disabled" : "";
        return `<button class="${cls}" ${disabled} onclick="post('/guess', {box: ${idx}})">${inner}</button>`;
      })
      .join("");
  }

  document.getElementById("log").innerHTML = st.log
    .map((l) => `<div>${l}</div>`)
    .join("");
}

window.addEventListener("DOMContentLoaded", () => {
  document.getElementById("hero-icon").innerHTML = ICONS.vault;
  renderTutorial();
  if (isHostPage) {
    setVisible("host-screen", true);
  } else {
    setVisible("player-screen", true);
  }
});
