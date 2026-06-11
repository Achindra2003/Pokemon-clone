(function () {
  const canvas = document.getElementById("canvas");
  const ctx = canvas.getContext("2d");
  const CW = 720, CH = 540;
  const TILE = 32;
  const MAP_COLS = 30, MAP_ROWS = 24;

  let state = null;
  let keys = {};
  let moveQueue = [];
  let moveCooldown = 0;
  let playerAnim = { x: 0, y: 0, facing: "down", frame: 0, frameTimer: 0, moving: false };
  let battleAnim = { playerShake: 0, enemyShake: 0, flash: 0, hpAnim: {} };
  let particles = [];
  let lastMoveTime = 0;

  const TILE_COLORS = {
    0: "#0a0c0f", 1: "#d4c8a8", 2: "#58a830", 3: "#3a7818",
    4: "#3888d0", 5: "#605848", 6: "#a08050", 7: "#c03030",
    8: "#9090c0", 9: "#40c8a0", 10: "#c8b888", 11: "#306020",
    12: "#60b840", 13: "#888078",
  };

  const SPECIES_SPRITES = {
    embark: { body: "#f08030", belly: "#f8d030", shape: "quadruped", eye: "#fff" },
    aquon: { body: "#6890f0", belly: "#98d8d8", shape: "quadruped", eye: "#fff" },
    thornvine: { body: "#78c850", belly: "#a8d870", shape: "quadruped", eye: "#fff" },
    voltik: { body: "#f8d030", belly: "#f8f080", shape: "bipedal_small", eye: "#333", cheeks: "#f08030" },
    duskfang: { body: "#705848", belly: "#a8a878", shape: "quadruped", eye: "#f08030" },
    furmite: { body: "#c6b88a", belly: "#e8dcc8", shape: "bipedal_small", eye: "#333" },
    magmagrin: { body: "#c83030", belly: "#f08030", shape: "bipedal_large", eye: "#f8d030" },
    tidalisk: { body: "#4868c8", belly: "#88b8f0", shape: "serpentine", eye: "#f8d030" },
    bloomfang: { body: "#48a830", belly: "#80d060", shape: "bipedal_large", eye: "#fff", flower: "#f080a0" },
    zephyrix: { body: "#f8d030", wings: "#d8b020", shape: "avian", eye: "#333" },
  };

  const TYPE_COLORS = {
    fire: "#f08030", water: "#6890f0", grass: "#78c850",
    electric: "#f8d030", normal: "#a8a878", dark: "#705848",
  };

  function fetchState() {
    return fetch("/state").then(r => r.json()).then(s => { state = s; updateUI(); }).catch(() => {});
  }

  function postAction(url, body) {
    return fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(r => r.json()).then(s => { state = s; updateUI(); return s; }).catch(() => {});
  }

  function updateUI() {
    if (!state) return;
    const p = state.player;
    document.getElementById("h-badges").textContent = (p.badges || []).length;
    document.getElementById("h-money").textContent = p.money || 0;
    document.getElementById("h-balls").textContent = "Pokeball x" + (p.items.pokeball || 0);
    document.getElementById("h-potions").textContent = "Potion x" + (p.items.potion || 0);

    const pp = document.getElementById("party-panel");
    const pl = document.getElementById("party-list");
    if (p.party && p.party.length > 0 && !pp.classList.contains("active")) {
      pp.classList.add("active");
    }
    if (p.party && p.party.length > 0) {
      pl.innerHTML = p.party.map((c, i) => {
        const hpPct = Math.max(0, (c.current_hp / c.max_hp) * 100);
        const hpColor = hpPct > 50 ? "#5ee89d" : hpPct > 25 ? "#f0b040" : "#f05555";
        const typeColor = TYPE_COLORS[(c.types || [])[0]] || "#888";
        return '<div class="party-slot' + (c.ko ? " ko" : "") + '"><span class="p-dot" style="background:' + typeColor + '"></span>' +
          '<span>' + c.nickname + ' L' + c.level + '</span><div class="p-hp"><div class="p-hp-fill" style="width:' + hpPct + '%;background:' + hpColor + '"></div></div></div>';
      }).join("");
    }

    if (state.scene === "dialogue" && state.dialogue) {
      showTextbox(state.dialogue.speaker, state.dialogue.lines[state.dialogue.idx]);
    } else {
      hideTextbox();
    }

    if (state.scene === "battle" && state.battle) {
      showBattleUI();
    } else {
      hideBattleUI();
    }

    if (state.scene === "starter_select") {
      showStarterSelect();
    } else {
      document.getElementById("starter-select").classList.remove("active");
    }

    if (state.message) {
      setTimeout(() => { if (state) state.message = ""; }, 2000);
    }
  }

  function showTextbox(speaker, text) {
    const tb = document.getElementById("textbox");
    tb.style.display = "block";
    document.getElementById("tb-speaker").textContent = speaker || "";
    document.getElementById("tb-text").textContent = text || "";
  }

  function hideTextbox() {
    document.getElementById("textbox").style.display = "none";
  }

  function showBattleUI() {
    const b = state.battle;
    if (!b) return;
    document.getElementById("battle-ui").classList.add("active");
    const log = document.getElementById("battle-log");
    log.innerHTML = (b.log || []).slice(-4).map(l => "<div>" + escHtml(l) + "</div>").join("");
    log.scrollTop = log.scrollHeight;

    const acts = document.getElementById("battle-actions");
    if (b.phase === "player_turn" && state.player.active) {
      const active = state.player.active;
      let html = "";
      (active.moves || []).forEach((m, i) => {
        const col = TYPE_COLORS[m.type] || "#888";
        const disabled = m.pp <= 0 ? " disabled" : "";
        html += '<button class="ba-btn' + disabled + '" onclick="window._battleAttack(' + i + ')">' +
          '<span class="type-dot" style="background:' + col + '"></span>' + m.name +
          ' <span style="color:var(--dim);font-size:.6rem">PP:' + m.pp + '/' + m.max_pp + '</span></button>';
      });
      if (b.can_catch) {
        html += '<button class="ba-btn" onclick="window._battleCatch()"' +
          (state.player.items.pokeball <= 0 ? " disabled" : "") + '>🎯 Catch (x' + state.player.items.pokeball + ')</button>';
      }
      if (b.can_run) {
        html += '<button class="ba-btn" onclick="window._battleRun()">🏃 Run</button>';
      }
      if (state.player.party.length > 1) {
        html += '<button class="ba-btn" onclick="window._showSwitch()">🔄 Switch</button>';
      }
      acts.innerHTML = html;
    } else {
      acts.innerHTML = '<div style="text-align:center;padding:10px;color:var(--dim);font-size:.75rem">Waiting...</div>';
    }
  }

  function hideBattleUI() {
    document.getElementById("battle-ui").classList.remove("active");
  }

  function showStarterSelect() {
    const el = document.getElementById("starter-select");
    el.classList.add("active");
    const choices = document.getElementById("starter-choices");
    if (choices.children.length > 0) return;
    const starters = ["embark", "aquon", "thornvine"];
    starters.forEach(sid => {
      const sp = SPECIES_SPRITES[sid];
      const card = document.createElement("div");
      card.className = "starter-card";
      card.innerHTML = '<canvas width="64" height="64" id="starter-' + sid + '"></canvas>' +
        '<div class="s-name" style="color:' + sp.body + '">' + sid.charAt(0).toUpperCase() + sid.slice(1) + '</div>' +
        '<div class="s-type">' + (sid === "embark" ? "Fire" : sid === "aquon" ? "Water" : "Grass") + '</div>';
      card.onclick = () => { postAction("/battle", { action: "starter_pick", species_choice: sid }); };
      choices.appendChild(card);
      setTimeout(() => { drawCreatureSprite(document.getElementById("starter-" + sid), sid, 64, 1.5); }, 50);
    });
  }

  window._battleAttack = function (idx) { postAction("/battle", { action: "attack", move_idx: idx }); };
  window._battleCatch = function () { postAction("/battle", { action: "catch" }); };
  window._battleRun = function () { postAction("/battle", { action: "run" }); };
  window._showSwitch = function () {
    const party = state.player.party;
    const acts = document.getElementById("battle-actions");
    let html = "";
    party.forEach((c, i) => {
      if (c.ko) return;
      const col = TYPE_COLORS[(c.types || [])[0]] || "#888";
      html += '<button class="ba-btn" onclick="window._battleSwitch(' + i + ')">' +
        '<span class="type-dot" style="background:' + col + '"></span>' + c.nickname + ' L' + c.level + '</button>';
    });
    html += '<button class="ba-btn" onclick="showBattleUI()">Back</button>';
    acts.innerHTML = html;
  };
  window._battleSwitch = function (idx) { postAction("/battle", { action: "switch", move_idx: idx }); };

  function escHtml(s) { const d = document.createElement("div"); d.textContent = s; return d.innerHTML; }

  function draw() {
    ctx.clearRect(0, 0, CW, CH);
    if (!state) { requestAnimationFrame(draw); return; }
    if (state.scene === "overworld" || state.scene === "dialogue" || state.scene === "starter_select") {
      drawOverworld();
    } else if (state.scene === "battle") {
      drawBattle();
    }
    requestAnimationFrame(draw);
  }

  function drawOverworld() {
    const p = state.player;
    const camX = Math.max(0, Math.min(p.x * TILE - CW / 2 + TILE / 2, MAP_COLS * TILE - CW));
    const camY = Math.max(0, Math.min(p.y * TILE - CH / 2 + TILE / 2, MAP_ROWS * TILE - CH));

    ctx.save();
    ctx.translate(-camX, -camY);

    const startCol = Math.max(0, Math.floor(camX / TILE));
    const endCol = Math.min(MAP_COLS, Math.ceil((camX + CW) / TILE) + 1);
    const startRow = Math.max(0, Math.floor(camY / TILE));
    const endRow = Math.min(MAP_ROWS, Math.ceil((camY + CH) / TILE) + 1);

    for (let y = startRow; y < endRow; y++) {
      for (let x = startCol; x < endCol; x++) {
        const tile = (state.tileMap || [])[y] ? (state.tileMap[y][x] || 0) : 0;
        drawTile(x * TILE, y * TILE, tile, x, y);
      }
    }

    drawNPCs(camX, camY);

    const px = p.x * TILE;
    const py = p.y * TILE;
    drawPlayer(px, py, p.facing);

    ctx.restore();
  }

  function drawTile(x, y, tile, tx, ty) {
    const color = TILE_COLORS[tile] || "#0a0c0f";
    ctx.fillStyle = color;
    ctx.fillRect(x, y, TILE, TILE);

    if (tile === 3) {
      ctx.fillStyle = "rgba(80,180,40,0.3)";
      const t = Date.now() / 1000;
      for (let i = 0; i < 3; i++) {
        const gx = x + 6 + i * 10;
        const gy = y + 8;
        const sway = Math.sin(t * 2 + tx + i) * 2;
        ctx.beginPath();
        ctx.moveTo(gx, gy + 18);
        ctx.quadraticCurveTo(gx + sway, gy + 8, gx + sway * 0.5, gy);
        ctx.strokeStyle = "#5ec830";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    } else if (tile === 2) {
      ctx.fillStyle = "rgba(100,200,60,0.15)";
      const t = Date.now() / 2000;
      for (let i = 0; i < 2; i++) {
        ctx.beginPath();
        ctx.arc(x + 8 + i * 14 + Math.sin(t + tx + i) * 1, y + 12, 3, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (tile === 11) {
      ctx.fillStyle = "#408028";
      ctx.fillRect(x + 2, y + 2, TILE - 4, TILE - 4);
      ctx.fillStyle = "#2a6818";
      ctx.beginPath();
      ctx.arc(x + TILE / 2, y + TILE * 0.3, 8, 0, Math.PI * 2);
      ctx.fill();
    } else if (tile === 12) {
      ctx.fillStyle = "rgba(240,128,160,0.5)";
      ctx.beginPath();
      ctx.arc(x + TILE / 2, y + TILE / 2, 4, 0, Math.PI * 2);
      ctx.fill();
    } else if (tile === 4) {
      const t = Date.now() / 1000;
      ctx.fillStyle = "rgba(100,180,255,0.15)";
      for (let i = 0; i < 3; i++) {
        const wx = x + Math.sin(t + tx + i * 2) * 6 + TILE / 2;
        const wy = y + i * 10 + Math.cos(t * 1.5 + i) * 3;
        ctx.beginPath();
        ctx.arc(wx, wy, 3 + Math.sin(t + i) * 1, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (tile === 7) {
      ctx.fillStyle = "#e04040";
      ctx.fillRect(x + 4, y + 4, TILE - 8, TILE - 8);
      ctx.strokeStyle = "#f0c030";
      ctx.lineWidth = 2;
      ctx.strokeRect(x + 6, y + 6, TILE - 12, TILE - 12);
    } else if (tile === 9) {
      const t = Date.now() / 1000;
      ctx.fillStyle = "rgba(64,200,160," + (0.2 + Math.sin(t * 2) * 0.1) + ")";
      ctx.fillRect(x, y, TILE, TILE);
      ctx.strokeStyle = "#40c8a0";
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 2, y + 2, TILE - 4, TILE - 4);
    } else if (tile === 8) {
      ctx.strokeStyle = "#a0a0e0";
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 2, y + 2, TILE - 4, TILE - 4);
    }
  }

  function drawPlayer(x, y, facing) {
    const cx = x + TILE / 2;
    const cy = y + TILE / 2;
    const t = Date.now() / 200;

    ctx.fillStyle = "#4080e0";
    ctx.beginPath();
    ctx.arc(cx, cy - 4, 7, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#3060c0";
    ctx.fillRect(cx - 5, cy + 3, 10, 10);

    ctx.fillStyle = "#e8d0b0";
    ctx.beginPath();
    ctx.arc(cx, cy - 6, 5, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#303030";
    ctx.beginPath();
    ctx.arc(cx, cy - 7, 5, Math.PI, Math.PI * 2);
    ctx.fill();

    if (facing === "down") {
      ctx.fillStyle = "#333";
      ctx.fillRect(cx - 2, cy - 7, 1.5, 1.5);
      ctx.fillRect(cx + 1, cy - 7, 1.5, 1.5);
    } else if (facing === "left") {
      ctx.fillStyle = "#333";
      ctx.fillRect(cx - 3, cy - 7, 1.5, 1.5);
    } else if (facing === "right") {
      ctx.fillStyle = "#333";
      ctx.fillRect(cx + 2, cy - 7, 1.5, 1.5);
    }

    const bob = Math.sin(t) * 0.5;
    ctx.fillStyle = "#3060c0";
    ctx.fillRect(cx - 5, cy + 13 + bob, 4, 3);
    ctx.fillRect(cx + 1, cy + 13 - bob, 4, 3);

    ctx.shadowColor = "rgba(64,128,224,0.4)";
    ctx.shadowBlur = 8;
    ctx.fillStyle = "rgba(64,128,224,0.1)";
    ctx.beginPath();
    ctx.arc(cx, cy + 2, 10, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
  }

  function drawNPCs(camX, camY) {
    const npcs = [
      { name: "Prof. Maple", x: 8, y: 8, color: "#c0a0f0", hat: "#8060c0" },
      { name: "Nurse Cami", x: 13, y: 1, color: "#f08080", hat: "#f04040" },
      { name: "Blaze", x: 12, y: 17, color: "#f08030", hat: "#c04020" },
    ];
    npcs.forEach(npc => {
      const nx = npc.x * TILE + TILE / 2;
      const ny = npc.y * TILE + TILE / 2;
      ctx.fillStyle = npc.color;
      ctx.beginPath();
      ctx.arc(nx, ny - 4, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = npc.hat || npc.color;
      ctx.beginPath();
      ctx.arc(nx, ny - 6, 5, Math.PI, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#e8d0b0";
      ctx.beginPath();
      ctx.arc(nx, ny - 6, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#333";
      ctx.fillRect(nx - 2, ny - 7, 1.5, 1.5);
      ctx.fillRect(nx + 1, ny - 7, 1.5, 1.5);

      if (npc.name === "Blaze" && !(state.player.badges || []).includes("Blaze Badge")) {
        const t = Date.now() / 500;
        ctx.fillStyle = "rgba(240,128,48," + (0.3 + Math.sin(t) * 0.2) + ")";
        ctx.beginPath();
        ctx.arc(nx, ny + 2, 14, 0, Math.PI * 2);
        ctx.fill();
      }
    });
  }

  function drawBattle() {
    const b = state.battle;
    if (!b) return;

    const grad = ctx.createLinearGradient(0, 0, 0, CH);
    grad.addColorStop(0, "#1a2a3a");
    grad.addColorStop(0.5, "#2a3a2a");
    grad.addColorStop(1, "#3a4a3a");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, CW, CH);

    ctx.fillStyle = "rgba(60,90,60,0.3)";
    ctx.beginPath();
    ctx.ellipse(CW / 2, CH * 0.65, 320, 80, 0, 0, Math.PI * 2);
    ctx.fill();

    const enemy = b.enemy;
    if (enemy) {
      drawBattleCreature(CW * 0.7, CH * 0.25, enemy.species_id, 80, 1, "enemy");
      drawEnemyHPBar(enemy, b.enemy_current_hp);
    }

    const active = state.player.active;
    if (active) {
      drawBattleCreature(CW * 0.3, CH * 0.55, active.species_id, 80, -1, "player");
      drawPlayerHPBar(active, b.player_current_hp);
    }
  }

  function drawBattleCreature(x, y, speciesId, size, dir, who) {
    const sp = SPECIES_SPRITES[speciesId] || { body: "#888", shape: "quadruped" };
    ctx.save();
    ctx.translate(x, y);
    if (dir < 0) ctx.scale(-1, 1);

    const t = Date.now() / 500;
    const breathe = Math.sin(t) * 2;

    ctx.shadowColor = sp.body;
    ctx.shadowBlur = 15;

    if (sp.shape === "quadruped") {
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      ctx.ellipse(0, breathe, size * 0.4, size * 0.3, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.belly;
      ctx.beginPath();
      ctx.ellipse(0, size * 0.05 + breathe, size * 0.25, size * 0.2, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      ctx.ellipse(size * 0.3, -size * 0.2 + breathe, size * 0.18, size * 0.22, -0.3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.eye || "#fff";
      ctx.beginPath();
      ctx.arc(size * 0.35, -size * 0.25 + breathe, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#333";
      ctx.beginPath();
      ctx.arc(size * 0.36, -size * 0.25 + breathe, 1.5, 0, Math.PI * 2);
      ctx.fill();
    } else if (sp.shape === "bipedal_small") {
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      ctx.arc(0, -size * 0.15 + breathe, size * 0.22, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      ctx.ellipse(0, size * 0.05 + breathe, size * 0.2, size * 0.25, 0, 0, Math.PI * 2);
      ctx.fill();
      if (sp.belly) {
        ctx.fillStyle = sp.belly;
        ctx.beginPath();
        ctx.ellipse(0, size * 0.08 + breathe, size * 0.12, size * 0.15, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      if (sp.cheeks) {
        ctx.fillStyle = sp.cheeks;
        ctx.beginPath();
        ctx.arc(-size * 0.18, -size * 0.1 + breathe, 4, 0, Math.PI * 2);
        ctx.arc(size * 0.18, -size * 0.1 + breathe, 4, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = sp.eye || "#fff";
      ctx.beginPath();
      ctx.arc(-size * 0.08, -size * 0.2 + breathe, 3, 0, Math.PI * 2);
      ctx.arc(size * 0.08, -size * 0.2 + breathe, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#333";
      ctx.beginPath();
      ctx.arc(-size * 0.07, -size * 0.2 + breathe, 1.5, 0, Math.PI * 2);
      ctx.arc(size * 0.09, -size * 0.2 + breathe, 1.5, 0, Math.PI * 2);
      ctx.fill();
    } else if (sp.shape === "bipedal_large") {
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      ctx.ellipse(0, -size * 0.05 + breathe, size * 0.25, size * 0.35, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.belly;
      ctx.beginPath();
      ctx.ellipse(0, size * 0.0 + breathe, size * 0.15, size * 0.25, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      ctx.arc(0, -size * 0.3 + breathe, size * 0.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.eye || "#fff";
      ctx.beginPath();
      ctx.arc(-size * 0.08, -size * 0.33 + breathe, 4, 0, Math.PI * 2);
      ctx.arc(size * 0.08, -size * 0.33 + breathe, 4, 0, Math.PI * 2);
      ctx.fill();
    } else if (sp.shape === "serpentine") {
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      for (let i = 0; i < 5; i++) {
        const sx = Math.sin(t + i * 0.5) * 8;
        ctx.ellipse(sx + (i - 2) * 12, breathe + i * 4, 8, 6, 0, 0, Math.PI * 2);
      }
      ctx.fill();
      ctx.fillStyle = sp.belly;
      for (let i = 0; i < 5; i++) {
        const sx = Math.sin(t + i * 0.5) * 8;
        ctx.beginPath();
        ctx.ellipse(sx + (i - 2) * 12, breathe + i * 4 + 1, 5, 3, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = sp.eye || "#f8d030";
      ctx.beginPath();
      const hx = Math.sin(t) * 8 - 24;
      ctx.arc(hx + 2, -size * 0.05 + breathe, 3, 0, Math.PI * 2);
      ctx.fill();
    } else if (sp.shape === "avian") {
      ctx.fillStyle = sp.body;
      ctx.beginPath();
      ctx.ellipse(0, breathe, size * 0.2, size * 0.25, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.wings || sp.body;
      const wingAngle = Math.sin(t * 3) * 0.3;
      ctx.beginPath();
      ctx.ellipse(-size * 0.25, -size * 0.05 + breathe, size * 0.2, size * 0.1, wingAngle, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(size * 0.25, -size * 0.05 + breathe, size * 0.2, size * 0.1, -wingAngle, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = sp.eye || "#333";
      ctx.beginPath();
      ctx.arc(-size * 0.06, -size * 0.08 + breathe, 2, 0, Math.PI * 2);
      ctx.arc(size * 0.06, -size * 0.08 + breathe, 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#f08030";
      ctx.beginPath();
      ctx.moveTo(size * 0.15, -size * 0.02 + breathe);
      ctx.lineTo(size * 0.25, breathe);
      ctx.lineTo(size * 0.15, size * 0.02 + breathe);
      ctx.fill();
    }

    ctx.shadowBlur = 0;
    ctx.restore();
  }

  function drawCreatureSprite(cvs, speciesId, size, scale) {
    if (!cvs) return;
    const c = cvs.getContext("2d");
    const cx = size / 2, cy = size / 2;
    const sp = SPECIES_SPRITES[speciesId] || { body: "#888", shape: "quadruped" };
    const s = size * 0.3 * (scale || 1);
    c.clearRect(0, 0, size, size);
    c.fillStyle = sp.body;
    if (sp.shape === "quadruped" || sp.shape === "bipedal_large") {
      c.beginPath();
      c.ellipse(cx, cy, s * 0.6, s * 0.45, 0, 0, Math.PI * 2);
      c.fill();
      c.fillStyle = sp.belly;
      c.beginPath();
      c.ellipse(cx, cy + 2, s * 0.35, s * 0.3, 0, 0, Math.PI * 2);
      c.fill();
    } else if (sp.shape === "bipedal_small") {
      c.beginPath();
      c.arc(cx, cy - s * 0.2, s * 0.35, 0, Math.PI * 2);
      c.fill();
      c.beginPath();
      c.ellipse(cx, cy + s * 0.15, s * 0.3, s * 0.35, 0, 0, Math.PI * 2);
      c.fill();
      if (sp.cheeks) {
        c.fillStyle = sp.cheeks;
        c.beginPath();
        c.arc(cx - s * 0.25, cy - s * 0.05, 5, 0, Math.PI * 2);
        c.arc(cx + s * 0.25, cy - s * 0.05, 5, 0, Math.PI * 2);
        c.fill();
      }
    } else if (sp.shape === "avian") {
      c.beginPath();
      c.ellipse(cx, cy, s * 0.3, s * 0.4, 0, 0, Math.PI * 2);
      c.fill();
      c.fillStyle = sp.wings || sp.body;
      c.beginPath();
      c.ellipse(cx - s * 0.4, cy - s * 0.1, s * 0.3, s * 0.12, -0.3, 0, Math.PI * 2);
      c.ellipse(cx + s * 0.4, cy - s * 0.1, s * 0.3, s * 0.12, 0.3, 0, Math.PI * 2);
      c.fill();
    }
    c.fillStyle = "#fff";
    c.beginPath();
    c.arc(cx - 4, cy - 5, 3, 0, Math.PI * 2);
    c.arc(cx + 4, cy - 5, 3, 0, Math.PI * 2);
    c.fill();
    c.fillStyle = "#333";
    c.beginPath();
    c.arc(cx - 3, cy - 5, 1.5, 0, Math.PI * 2);
    c.arc(cx + 5, cy - 5, 1.5, 0, Math.PI * 2);
    c.fill();
  }

  function drawEnemyHPBar(enemy, currentHp) {
    const x = CW * 0.52, y = CH * 0.06, w = 180, h = 40;
    ctx.fillStyle = "rgba(20,25,35,0.9)";
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 8);
    ctx.fill();
    ctx.strokeStyle = "rgba(100,110,130,0.5)";
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.fillStyle = "#e8e0d0";
    ctx.font = "600 12px 'IBM Plex Mono', monospace";
    ctx.textAlign = "left";
    ctx.fillText(enemy.nickname, x + 10, y + 16);
    ctx.fillStyle = "#787068";
    ctx.font = "11px 'IBM Plex Mono', monospace";
    ctx.fillText("Lv." + enemy.level, x + w - 40, y + 16);

    const hpPct = Math.max(0, currentHp / enemy.max_hp);
    const hpColor = hpPct > 0.5 ? "#5ee89d" : hpPct > 0.25 ? "#f0b040" : "#f05555";
    ctx.fillStyle = "rgba(0,0,0,0.4)";
    ctx.beginPath();
    ctx.roundRect(x + 10, y + 22, w - 20, 8, 4);
    ctx.fill();
    ctx.fillStyle = hpColor;
    ctx.beginPath();
    ctx.roundRect(x + 10, y + 22, (w - 20) * hpPct, 8, 4);
    ctx.fill();
  }

  function drawPlayerHPBar(creature, currentHp) {
    const x = CW * 0.05, y = CH * 0.36, w = 200, h = 48;
    ctx.fillStyle = "rgba(20,25,35,0.9)";
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 8);
    ctx.fill();
    ctx.strokeStyle = "rgba(100,110,130,0.5)";
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.fillStyle = "#e8e0d0";
    ctx.font = "600 13px 'IBM Plex Mono', monospace";
    ctx.textAlign = "left";
    ctx.fillText(creature.nickname, x + 10, y + 18);
    ctx.fillStyle = "#787068";
    ctx.font = "11px 'IBM Plex Mono', monospace";
    ctx.fillText("Lv." + creature.level, x + w - 42, y + 18);

    ctx.fillStyle = "#a8a878";
    ctx.font = "9px 'IBM Plex Mono', monospace";
    ctx.fillText("HP", x + 10, y + 30);

    const hpPct = Math.max(0, currentHp / creature.max_hp);
    const hpColor = hpPct > 0.5 ? "#5ee89d" : hpPct > 0.25 ? "#f0b040" : "#f05555";
    ctx.fillStyle = "rgba(0,0,0,0.4)";
    ctx.beginPath();
    ctx.roundRect(x + 30, y + 25, w - 40, 8, 4);
    ctx.fill();
    ctx.fillStyle = hpColor;
    ctx.beginPath();
    ctx.roundRect(x + 30, y + 25, (w - 40) * hpPct, 8, 4);
    ctx.fill();

    ctx.fillStyle = "#e8e0d0";
    ctx.font = "10px 'IBM Plex Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText(Math.max(0, currentHp) + " / " + creature.max_hp, x + w / 2, y + 44);
  }

  if (!CanvasRenderingContext2D.prototype.roundRect) {
    CanvasRenderingContext2D.prototype.roundRect = function (x, y, w, h, r) {
      if (typeof r === "number") r = [r, r, r, r];
      this.moveTo(x + r[0], y);
      this.lineTo(x + w - r[1], y);
      this.quadraticCurveTo(x + w, y, x + w, y + r[1]);
      this.lineTo(x + w, y + h - r[2]);
      this.quadraticCurveTo(x + w, y + h, x + w - r[2], y + h);
      this.lineTo(x + r[3], y + h);
      this.quadraticCurveTo(x, y + h, x, y + h - r[3]);
      this.lineTo(x, y + r[0]);
      this.quadraticCurveTo(x, y, x + r[0], y);
      this.closePath();
    };
  }

  document.addEventListener("keydown", (e) => {
    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "w", "a", "s", "d", " ", "Enter", "z", "x", "Tab"].includes(e.key)) {
      e.preventDefault();
    }
    keys[e.key] = true;

    if (!state) return;

    if (state.scene === "dialogue") {
      if (e.key === " " || e.key === "Enter" || e.key === "z") {
        postAction("/dialogue", {});
      }
      return;
    }

    if (state.scene === "battle") {
      return;
    }

    const dirMap = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", w: "up", s: "down", a: "left", d: "right" };
    const dir = dirMap[e.key];
    if (dir) {
      const now = Date.now();
      if (now - lastMoveTime > 150) {
        lastMoveTime = now;
        postAction("/move", { direction: dir });
      }
    }

    if (e.key === "Tab") {
      e.preventDefault();
    }
  });

  document.addEventListener("keyup", (e) => { keys[e.key] = false; });

  fetchState();
  setInterval(fetchState, 2000);
  requestAnimationFrame(draw);
})();
