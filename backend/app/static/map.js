const API_BASE = "/api/v1";
let currentWorkId = "got";
let episodesList = [];

let activeBookType = "character"; // 'character' | 'location' | 'artifact'
let currentEntitiesList = [];
let currentEntityIndex = 0;

/* ==========================================================================
   ИДЕАЛЬНО ПЛАВНЫЙ 60FPS CANVAS SCRUBBING ENGINE (TIMELAPSE ГОРОДА)
   ========================================================================== */
const TOTAL_FRAMES = 240;
const frameImages = new Array(TOTAL_FRAMES);
let loadedFramesCount = 0;
let bgCanvas = null;
let bgCtx = null;
let targetFrameFloat = 0;
let displayedFrameFloat = 0;
let isInitialDrawn = false;
let lastDrawnFrame = -1;

function initCanvasScrubber() {
  bgCanvas = document.getElementById("bgCanvas");
  if (!bgCanvas) return;
  bgCtx = bgCanvas.getContext("2d");

  function resizeCanvas() {
    if (!bgCanvas) return;
    bgCanvas.width = window.innerWidth;
    bgCanvas.height = window.innerHeight;
    drawFrame(Math.round(displayedFrameFloat));
  }
  window.addEventListener("resize", resizeCanvas);
  resizeCanvas();

  // Предзагрузка кадров WebP
  for (let i = 0; i < TOTAL_FRAMES; i++) {
    const img = new Image();
    const numStr = String(i).padStart(3, "0");
    img.src = `/static/frames/frame_${numStr}.webp`;
    frameImages[i] = img;
    img.onload = () => {
      loadedFramesCount++;
      if (!isInitialDrawn || i === 0) {
        drawFrame(Math.round(displayedFrameFloat));
        isInitialDrawn = true;
      }
    };
  }

  startCanvasLerpLoop();
}

function drawFrame(frameIdx) {
  if (!bgCtx || !bgCanvas) return;
  const idx = Math.min(TOTAL_FRAMES - 1, Math.max(0, frameIdx));
  let img = frameImages[idx];
  if (!img || !img.complete || img.naturalWidth === 0) {
    img = frameImages[0];
  }
  if (img && img.complete && img.naturalWidth > 0) {
    const hRatio = bgCanvas.width / img.width;
    const vRatio = bgCanvas.height / img.height;
    const ratio = Math.max(hRatio, vRatio);
    const centerShiftX = (bgCanvas.width - img.width * ratio) / 2;
    const centerShiftY = (bgCanvas.height - img.height * ratio) / 2;

    bgCtx.clearRect(0, 0, bgCanvas.width, bgCanvas.height);
    bgCtx.drawImage(
      img, 0, 0, img.width, img.height,
      centerShiftX, centerShiftY, img.width * ratio, img.height * ratio
    );
  }
}

function startCanvasLerpLoop() {
  function loop() {
    const diff = targetFrameFloat - displayedFrameFloat;
    if (Math.abs(diff) > 0.01) {
      displayedFrameFloat += diff * 0.4;
    } else {
      displayedFrameFloat = targetFrameFloat;
    }
    
    const curFrame = Math.round(displayedFrameFloat);
    if (curFrame !== lastDrawnFrame || !isInitialDrawn) {
      drawFrame(curFrame);
      if (frameImages[curFrame] && frameImages[curFrame].complete) {
        lastDrawnFrame = curFrame;
        isInitialDrawn = true;
      }
    }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}

function syncCanvasToRuler() {
  const slider = document.getElementById("mapTimelineSlider");
  if (!slider) return;
  const min = parseFloat(slider.min) || 0;
  const max = parseFloat(slider.max) || 1000;
  const val = parseFloat(slider.value) || 0;

  const ratio = (max > min) ? ((val - min) / (max - min)) : 0;
  targetFrameFloat = Math.min(Math.max(0, ratio * (TOTAL_FRAMES - 1)), TOTAL_FRAMES - 1);
}

/* ==========================================================================
   ИНИЦИАЛИЗАЦИЯ И ТАЙМЛАЙН
   ========================================================================== */
function formatAvatarHtml(avatarUrl, fallbackEmoji = "👤") {
  if (!avatarUrl) return fallbackEmoji;
  const isUrl = avatarUrl.startsWith("http://") || avatarUrl.startsWith("https://") || avatarUrl.startsWith("/") || avatarUrl.includes(".jpg") || avatarUrl.includes(".png") || avatarUrl.includes(".webp");
  if (isUrl) {
    return `<img src="${avatarUrl}" style="width:100%; height:100%; object-fit:cover; border-radius:50%;" alt="avatar" onerror="this.onerror=null; this.outerHTML='${fallbackEmoji}'" />`;
  }
  return avatarUrl;
}

document.addEventListener("DOMContentLoaded", async () => {
  
  try {
    initCanvasScrubber();
    await loadMapEpisodes();
  } catch (e) {
    console.error("Ошибка загрузки карты:", e);
  }
});

async function loadMapEpisodes() {
  try {
    const res = await fetch(`${API_BASE}/works/${currentWorkId}/episodes`);
    if (!res.ok) return;
    const data = await res.json();
    episodesList = data.episodes || [];

    const slider = document.getElementById("mapTimelineSlider");
    if (slider) {
      slider.min = 0;
      slider.max = 1000;
      slider.step = 1;
      slider.value = 0;
    }
    updateTimelineRulerDisplay();
    syncCanvasToRuler();
    updateFlashlightOverlay();
  } catch (err) {
    console.error("Ошибка сети:", err);
  }
}

function getActiveEpisodeIndex() {
  const slider = document.getElementById("mapTimelineSlider");
  if (!slider || episodesList.length === 0) return 0;
  const val = parseFloat(slider.value) || 0;
  const max = parseFloat(slider.max) || 1000;
  const ratio = Math.min(Math.max(0, val / max), 1);
  return Math.min(episodesList.length - 1, Math.floor(ratio * episodesList.length));
}

function getActiveMapTimelineIndex() {
  const epIdx = getActiveEpisodeIndex();
  if (episodesList.length > 0 && episodesList[epIdx]) {
    return episodesList[epIdx].timeline_index;
  }
  return 10100000;
}


function updateFlashlightOverlay() {
  const slider = document.getElementById("mapTimelineSlider");
  const overlay = document.getElementById("dirtyTimelineOverlay");
  if (!slider || !overlay) return;
  const min = parseFloat(slider.min) || 0;
  const max = parseFloat(slider.max) || 1000;
  const val = parseFloat(slider.value) || 0;
  const ratio = (max > min) ? ((val - min) / (max - min)) : 0;
  
  // Convert to percentage across the panel with padding bounds
  const percent = 3.5 + ratio * 93.0;
  overlay.style.setProperty("--flashlight-x", `${percent.toFixed(2)}%`);
  const glow = document.getElementById("flashlightGlow");
  if (glow) glow.style.setProperty("--flashlight-x", `${percent.toFixed(2)}%`);
}

function handleTimelineRulerInput() {
  updateFlashlightOverlay();
  updateTimelineRulerDisplay();
  syncCanvasToRuler();
    updateFlashlightOverlay();
}

function handleTimelineRulerChange() {
  updateFlashlightOverlay();
  updateTimelineRulerDisplay();
  syncCanvasToRuler();
    updateFlashlightOverlay();

  const overlay = document.getElementById("bookOverlay");
  if (overlay && overlay.style.display !== "none") {
    loadCurrentBookEntity();
  }
}

let lastEpisodeIndex = -1;
function updateTimelineRulerDisplay() {
  const epIdx = getActiveEpisodeIndex();
  const display = document.getElementById("rulerTimelineDisplay");

  if (display) {
    if (episodesList.length > 0 && episodesList[epIdx]) {
      display.innerText = episodesList[epIdx].label;
    } else {
      display.innerText = "S01E01";
    }
  }

  if (epIdx !== lastEpisodeIndex) {
    lastEpisodeIndex = epIdx;
    const overlay = document.getElementById("bookOverlay");
    if (overlay && overlay.style.display !== "none") {
      loadCurrentBookEntity();
    }
  }
}

/* ==========================================================================
   АНИМАЦИЯ ВЗЯТИЯ ЧИСТОГО PNG ФОЛИАНТА
   ========================================================================== */
function pickupAndOpenBook(bookType) {
  const card = document.getElementById(`tomeCard_${bookType}`);
  const wrapper = card ? card.querySelector(".png-book-wrapper") : null;

  if (wrapper) {
    wrapper.style.transform = "translate3d(0, -60px, 120px) scale(1.22) rotateX(0deg)";
    wrapper.style.filter = "drop-shadow(0 40px 50px rgba(0,0,0,0.98)) drop-shadow(0 0 35px rgba(197,155,39,0.8))";
  }

  setTimeout(() => {
    openBookModal(bookType);
    if (wrapper) {
      wrapper.style.transform = "";
      wrapper.style.filter = "";
    }
  }, 260);
}

function pickupAndOpenScroll() {
  const item = document.getElementById("scrollSearchItem");
  const wrapper = item ? item.querySelector(".png-book-wrapper") : null;

  if (wrapper) {
    wrapper.style.transform = "translate3d(0, -60px, 120px) scale(1.22) rotateZ(0deg)";
    wrapper.style.filter = "drop-shadow(0 40px 50px rgba(0,0,0,0.98)) drop-shadow(0 0 35px rgba(197,155,39,0.8))";
  }

  setTimeout(() => {
    openSearchScrollModal();
    if (wrapper) {
      wrapper.style.transform = "";
      wrapper.style.filter = "";
    }
  }, 260);
}

async function openBookModal(bookType) {
  activeBookType = bookType;
  
  const titles = {
    character: "ТОМ I: ПЕРСОНАЖИ ВЕСТЕРОСА",
    location: "ТОМ II: ЗЕМЛИ И ЦИТАДЕЛИ",
    artifact: "ТОМ III: РЕЛИКВИИ И МАГИЯ"
  };
  
  const badge = document.getElementById("currentBookTypeBadge");
  if (badge) badge.innerText = titles[bookType] || "ТОМ ЛЕТОПИСИ";

  const overlay = document.getElementById("bookOverlay");
  if (overlay) overlay.style.display = "flex";

  await fetchEntitiesForBook(bookType);
}

function closeBookModal() {
  const overlay = document.getElementById("bookOverlay");
  if (overlay) overlay.style.display = "none";
}

async function fetchEntitiesForBook(type) {
  const index = getActiveMapTimelineIndex();
  try {
    const res = await fetch(`${API_BASE}/entities/work/${currentWorkId}?timeline_index=${index}&type=${type}`);
    if (!res.ok) return;
    currentEntitiesList = await res.json();

    renderRibbonBookmarks();

    const selector = document.getElementById("modalEntitySelector");
    if (selector) {
      selector.innerHTML = "";
      if (currentEntitiesList.length > 0) {
        currentEntitiesList.forEach((ent, i) => {
          const opt = document.createElement("option");
          opt.value = i;
          opt.innerText = `${i + 1}. ${ent.name}`;
          selector.appendChild(opt);
        });
        currentEntityIndex = 0;
        selector.value = 0;
      } else {
        selector.innerHTML = "<option>Нет записей к этой серии</option>";
        currentEntityIndex = 0;
      }
    }

    await loadCurrentBookEntity();
  } catch (err) {
    console.error("Ошибка получения сущностей книги:", err);
  }
}

/* Генерация рыцарских вымпелов на доске закладок */
function renderRibbonBookmarks() {
  const container = document.getElementById("ribbonBookmarksList");
  if (!container) return;
  container.innerHTML = "";

  if (currentEntitiesList.length === 0) {
    container.innerHTML = "<span style='color:#8c6d46; font-size:0.82rem; padding:8px;'>Закладки еще не вложены...</span>";
    return;
  }

  currentEntitiesList.forEach((ent, i) => {
    const banner = document.createElement("div");
    banner.className = (i === currentEntityIndex) ? "knight-banner-item active-banner" : "knight-banner-item";
    banner.id = `ribbon_${i}`;
    
    if (i !== currentEntityIndex) {
      if (activeBookType === "location") {
        banner.style.backgroundImage = "url('/static/images/prop_banner_sapphire.png')";
      } else if (activeBookType === "artifact") {
        banner.style.backgroundImage = "url('/static/images/prop_banner_emerald.png')";
      } else {
        banner.style.backgroundImage = "url('/static/images/prop_banner_crimson.png')";
      }
    }

    let cleanName = ent.name.replace(/\s*\([^)]*\)/g, '').trim();
    banner.innerHTML = `
      <div class="pennant-badge">${i + 1}</div>
      <div class="pennant-title" title="${ent.name}">${cleanName}</div>
    `;
    banner.onclick = () => {
      currentEntityIndex = i;
      const selector = document.getElementById("modalEntitySelector");
      if (selector) selector.value = i;
      updateActiveRibbonStyles();
      loadCurrentBookEntity();
    };
    container.appendChild(banner);
  });
}

function updateActiveRibbonStyles() {
  document.querySelectorAll(".knight-banner-item").forEach((r, i) => {
    if (i === currentEntityIndex) {
      r.classList.add("active-banner");
      r.style.backgroundImage = "url('/static/images/prop_banner_gold.png')";
    } else {
      r.classList.remove("active-banner");
      if (activeBookType === "location") {
        r.style.backgroundImage = "url('/static/images/prop_banner_sapphire.png')";
      } else if (activeBookType === "artifact") {
        r.style.backgroundImage = "url('/static/images/prop_banner_emerald.png')";
      } else {
        r.style.backgroundImage = "url('/static/images/prop_banner_crimson.png')";
      }
    }
  });
}

function onEntitySelectorChange() {
  const selector = document.getElementById("modalEntitySelector");
  if (selector) {
    currentEntityIndex = parseInt(selector.value) || 0;
    updateActiveRibbonStyles();
    loadCurrentBookEntity();
  }
}

function flipToPrevEntity() {
  if (currentEntityIndex > 0) {
    currentEntityIndex--;
    const selector = document.getElementById("modalEntitySelector");
    if (selector) selector.value = currentEntityIndex;
    updateActiveRibbonStyles();
    loadCurrentBookEntity();
  }
}

function flipToNextEntity() {
  if (currentEntityIndex < currentEntitiesList.length - 1) {
    currentEntityIndex++;
    const selector = document.getElementById("modalEntitySelector");
    if (selector) selector.value = currentEntityIndex;
    updateActiveRibbonStyles();
    loadCurrentBookEntity();
  }
}

async function loadCurrentBookEntity() {
  
  const counter = document.getElementById("pageCounterDisplay");
  const prevBtn = document.getElementById("prevPageBtn");
  const nextBtn = document.getElementById("nextPageBtn");

  if (currentEntitiesList.length === 0) {
    if (counter) counter.innerText = "ЗАПИСЬ 0 ИЗ 0";
    if (prevBtn) prevBtn.disabled = true;
    if (nextBtn) nextBtn.disabled = true;
    return;
  }

  if (counter) counter.innerText = `ЗАПИСЬ ${currentEntityIndex + 1} ИЗ ${currentEntitiesList.length}`;
  if (prevBtn) prevBtn.disabled = (currentEntityIndex <= 0);
  if (nextBtn) nextBtn.disabled = (currentEntityIndex >= currentEntitiesList.length - 1);

  const ent = currentEntitiesList[currentEntityIndex];
  if (!ent) return;

  const index = getActiveMapTimelineIndex();

  try {
    const res = await fetch(`${API_BASE}/entities/${ent.id}?timeline_index=${index}`);
    if (!res.ok) return;
    const profile = await res.json();

    const nameEl = document.getElementById("modalHeroName");
    if (nameEl) nameEl.innerText = profile.name || "Объект";

    const avatarEl = document.getElementById("modalHeroAvatar");
    if (avatarEl) {
      const fallback = activeBookType === "character" 
        ? '<img src="/static/icons/sigil_tome_characters.svg" style="width:75%; height:75%;" alt="Sigil">' 
        : (activeBookType === "location" 
            ? '<img src="/static/icons/sigil_tome_locations.svg" style="width:75%; height:75%;" alt="Sigil">' 
            : '<img src="/static/icons/sigil_tome_relics.svg" style="width:75%; height:75%;" alt="Sigil">');
      avatarEl.innerHTML = formatAvatarHtml(profile.avatar_url, fallback);
    }

    const badgeEl = document.getElementById("modalHeroWaxStatus");
    if (badgeEl) {
      const ep = (profile.timeline_position && profile.timeline_position.label) ? profile.timeline_position.label : "S01E01";
      badgeEl.innerText = `🟢 ДЕЙСТВУЕТ К ${ep}`;
    }

    const stampEl = document.getElementById("leftPageEpisodeStamp");
    if (stampEl) {
      stampEl.innerText = (profile.timeline_position && profile.timeline_position.label) ? profile.timeline_position.label : "S01E01";
    }

    const stateEl = document.getElementById("modalHeroCurrentText");
    if (stateEl) {
      stateEl.innerText = profile.current_status || "Сведения обновляются.";
    }

    /* Рендеринг длинного свитка летописи с эффектом дописывания пером */
    const streamEl = document.getElementById("modalChronicleStream");
    if (streamEl) {
      streamEl.innerHTML = "";
      const chronicle = profile.chronicle || [];
      if (chronicle.length > 0) {
        chronicle.forEach((ms, i) => {
          const entry = document.createElement("div");
          const isActive = ms.is_active !== false;
          entry.className = isActive ? "manuscript-parchment-entry active-quill-entry" : "manuscript-parchment-entry archived-quill-entry";
          
          const quillBadge = isActive 
            ? `<span style="font-size:0.75rem; color:#2e663a; font-weight:700; font-family:'Game of Thrones', serif;">✦ СВЕЖАЯ ЗАПИСЬ</span>`
            : `<span style="font-size:0.75rem; color:#8c6d46; font-family:'Game of Thrones', serif;">✦ В АРХИВАХ</span>`;

          entry.innerHTML = `
            <div class="entry-rubric-header">
              <span class="entry-rubric-title">§${i + 1}. ${ms.attribute_name || 'ДЕЯНИЕ'} ${quillBadge}</span>
              <span class="entry-episode-tag">${ms.source_label || ''}</span>
            </div>
            <div class="entry-quill-text">${ms.attribute_value || ''}</div>
          `;
          streamEl.appendChild(entry);
        });
      } else {
        streamEl.innerHTML = "<p style='color:#8c6d46; padding:12px; font-style:italic;'>До сей серии перо мейстера еще не коснулось пергамента по сему объекту.</p>";
      }
    }
  } catch (err) {
    console.error("Ошибка загрузки профиля:", err);
  }
}

/* ==========================================================================
   ВОРОНИЙ СКРИПТОРИЙ (RAG AI SEARCH)
   ========================================================================== */
function openSearchScrollModal() {
  const overlay = document.getElementById("searchScrollOverlay");
  if (overlay) overlay.style.display = "flex";
}

function closeSearchScrollModal() {
  const overlay = document.getElementById("searchScrollOverlay");
  if (overlay) overlay.style.display = "none";
}

function setMapSearch(q) {
  const input = document.getElementById("mapSearchInput");
  if (input) {
    input.value = q;
    executeMapSearch();
  }
}

async function executeMapSearch() {
  const input = document.getElementById("mapSearchInput");
  if (!input) return;
  const q = input.value.trim();
  if (!q) return;

  const index = getActiveMapTimelineIndex();
  const loading = document.getElementById("mapSearchLoading");
  const resultBox = document.getElementById("mapSearchResultBox");
  const answerEl = document.getElementById("mapSearchAnswer");
  const sourcesList = document.getElementById("mapSourcesList");

  if (loading) loading.style.display = "block";
  if (resultBox) resultBox.style.display = "none";

  try {
    const res = await fetch(`${API_BASE}/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        work_id: currentWorkId,
        query: q,
        timeline_index: index,
        top_k: 15
      })
    });

    if (!res.ok) {
      alert("Ошибка запроса к мейстерам.");
      return;
    }

    const data = await res.json();
    if (answerEl) answerEl.innerText = data.answer;

    if (sourcesList && data.cited_sources) {
      sourcesList.innerHTML = "";
      data.cited_sources.forEach(src => {
        const item = document.createElement("div");
        item.style.background = "#fff";
        item.style.border = "1px solid #c9b48c";
        item.style.padding = "8px 12px";
        item.style.borderRadius = "4px";
        item.innerHTML = `
          <div style="font-weight:700; font-family:'Game of Thrones', serif; color:#8b1c14;">${src.source_label}</div>
          <div style="font-size:0.95rem; color:#333;">${src.content.substring(0, 160)}...</div>
        `;
        sourcesList.appendChild(item);
      });
    }

    if (resultBox) resultBox.style.display = "block";
  } catch (err) {
    console.error("Ошибка поиска:", err);
  } finally {
    if (loading) loading.style.display = "none";
  }
}
