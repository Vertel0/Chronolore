const API_BASE = "/api/v1";
let currentWorkId = "got";
let episodesList = [];

// Хранилище сущностей по категориям
let entitiesData = {
  character: [],
  location: [],
  artifact: []
};

function formatAvatarHtml(avatarUrl, fallbackEmoji = "📌") {
  if (!avatarUrl) return fallbackEmoji;
  const isUrl = avatarUrl.startsWith("http://") || avatarUrl.startsWith("https://") || avatarUrl.startsWith("/") || avatarUrl.includes(".jpg") || avatarUrl.includes(".png");
  if (isUrl) {
    return `<img src="${avatarUrl}" class="avatar-img" alt="avatar" onerror="this.onerror=null; this.outerHTML='${fallbackEmoji}'" />`;
  }
  return avatarUrl;
}

function openGuideModal() {
  const modal = document.getElementById("guideModal");
  if (modal) {
    modal.style.display = "flex";
  }
}

function closeGuideModal() {
  const modal = document.getElementById("guideModal");
  if (modal) {
    modal.style.display = "none";
  }
  const check = document.getElementById("dontShowAgainCheck");
  if (check && check.checked) {
    localStorage.setItem("chronolore_guide_dismissed", "true");
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  try {
    const slider = document.getElementById("timelineSlider");
    if (slider) {
      slider.addEventListener("input", handleSliderChange);
    }

    // Проверить, открывать ли вводную страницу правил
    const dismissed = localStorage.getItem("chronolore_guide_dismissed");
    if (!dismissed) {
      openGuideModal();
    }

    await loadEpisodeTimeline();
    await refreshAllTabs();
  } catch (e) {
    console.error("Ошибка первичной загрузки:", e);
  }
});

function switchMainTab(tabId) {
  try {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));

    const targetTab = document.getElementById(tabId);
    if (targetTab) {
      targetTab.classList.add("active");
    }

    const btn = Array.from(document.querySelectorAll(".tab-btn")).find(b => b.getAttribute("onclick")?.includes(tabId));
    if (btn) btn.classList.add("active");
  } catch (e) {
    console.error("Ошибка переключения вкладок:", e);
  }
}

async function loadEpisodeTimeline() {
  try {
    const res = await fetch(`${API_BASE}/works/${currentWorkId}/episodes`);
    if (!res.ok) {
      console.warn("Не удалось получить список серий:", res.status);
      return;
    }
    const data = await res.json();
    episodesList = data.episodes || [];

    const slider = document.getElementById("timelineSlider");
    if (slider && episodesList.length > 0) {
      slider.min = 0;
      slider.max = episodesList.length - 1;
      slider.value = 0;
    }
    updateTimelineDisplay();
  } catch (err) {
    console.error("Ошибка сети при получении серий:", err);
  }
}

function getActiveTimelineIndex() {
  const slider = document.getElementById("timelineSlider");
  if (!slider) return 10100000;
  const step = parseInt(slider.value) || 0;
  if (episodesList.length > 0 && episodesList[step]) {
    return episodesList[step].timeline_index;
  }
  return 10100000;
}

function handleSliderChange() {
  updateTimelineDisplay();
  refreshAllTabs();
}

function updateTimelineDisplay() {
  const slider = document.getElementById("timelineSlider");
  if (!slider) return;
  const step = parseInt(slider.value) || 0;
  const display = document.getElementById("timelineLabelDisplay");

  if (display) {
    if (episodesList.length > 0 && episodesList[step]) {
      const ep = episodesList[step];
      display.innerText = ep.label;
    } else {
      display.innerText = "S01E01";
    }
  }
}

async function refreshAllTabs() {
  await Promise.all([
    loadCategoryEntities("character", "characterSelect", "charactersQuickList", "charactersCount"),
    loadCategoryEntities("location", "locationSelect", "locationsQuickList", "locationsCount"),
    loadCategoryEntities("artifact", "artifactSelect", "artifactsQuickList", "artifactsCount")
  ]);
}

async function loadCategoryEntities(type, selectId, quickListId, countId) {
  const index = getActiveTimelineIndex();

  try {
    const res = await fetch(`${API_BASE}/entities/work/${currentWorkId}?timeline_index=${index}&type=${type}`);
    if (!res.ok) {
      console.warn(`Ошибка API для ${type}:`, res.status);
      return;
    }
    const list = await res.json();
    entitiesData[type] = list;

    const select = document.getElementById(selectId);
    const quickList = document.getElementById(quickListId);
    const countTag = document.getElementById(countId);

    if (countTag) {
      countTag.innerText = `${list.length} объектов к этой серии`;
    }

    if (!select || !quickList) return;

    const prevVal = select.value;
    select.innerHTML = "";
    quickList.innerHTML = "";

    if (list && list.length > 0) {
      list.forEach(ent => {
        // Option
        const opt = document.createElement("option");
        opt.value = ent.id;
        opt.innerText = ent.name;
        select.appendChild(opt);
        // Chip
        const chip = document.createElement("div");
        chip.className = "entity-chip";
        chip.id = `chip_${ent.id}`;
        const chipIcon = formatAvatarHtml(ent.avatar_url, type === 'character' ? '👤' : (type === 'location' ? '🏰' : '⚔️'));
        chip.innerHTML = `<span>${chipIcon}</span> <span>${ent.name.split(' (')[0]}</span>`;
        chip.onclick = () => {
          select.value = ent.id;
          loadEntityChronicle(selectId);
        };
        quickList.appendChild(chip);
      });

      if (prevVal && list.some(e => e.id === prevVal)) {
        select.value = prevVal;
      } else {
        select.value = list[0].id;
      }

      loadEntityChronicle(selectId);
    } else {
      select.innerHTML = `<option value="">Нет объектов к этой серии</option>`;
      quickList.innerHTML = `<p style="font-size:0.95rem; color:var(--text-muted); padding: 8px 0;">В рамках просмотренного таймлайна объекты этой категории еще не появлялись.</p>`;
      
      // Очистить карточку летописи для пустой категории
      let prefix = "character";
      if (selectId === "locationSelect") prefix = "location";
      if (selectId === "artifactSelect") prefix = "artifact";

      const nameEl = document.getElementById(`${prefix}Name`);
      if (nameEl) nameEl.innerText = `Нет объектов к этой серии`;
      const badgeEl = document.getElementById(`${prefix}StatusBadge`);
      if (badgeEl) badgeEl.innerText = `Передвиньте слайдер серий вперед`;
      const stateEl = document.getElementById(`${prefix}CurrentState`);
      if (stateEl) stateEl.innerHTML = `<p style="color:var(--text-muted);">Объекты появятся в сюжете позже.</p>`;
      const streamEl = document.getElementById(`${prefix}TimelineStream`);
      if (streamEl) streamEl.innerHTML = ``;
    }
  } catch (err) {
    console.error(`Ошибка загрузки категории ${type}:`, err);
  }
}

async function loadEntityChronicle(selectId) {
  const select = document.getElementById(selectId);
  if (!select) return;
  const entityId = select.value;
  if (!entityId) return;

  const index = getActiveTimelineIndex();

  // Определить префикс UI элементов
  let prefix = "character";
  if (selectId === "locationSelect") prefix = "location";
  if (selectId === "artifactSelect") prefix = "artifact";

  // Подсветить активный чип
  const quickListEl = document.getElementById(`${prefix}sQuickList`);
  if (quickListEl) {
    quickListEl.querySelectorAll(".entity-chip").forEach(c => c.classList.remove("active"));
  }
  const activeChip = document.getElementById(`chip_${entityId}`);
  if (activeChip) activeChip.classList.add("active");

  try {
    const res = await fetch(`${API_BASE}/entities/${entityId}?timeline_index=${index}`);
    if (!res.ok) {
      console.warn("Ошибка загрузки профиля сущности:", res.status);
      return;
    }
    const profile = await res.json();

    const nameEl = document.getElementById(`${prefix}Name`);
    if (nameEl) nameEl.innerText = profile.name || "Объект";

    const badgeEl = document.getElementById(`${prefix}StatusBadge`);
    if (badgeEl) {
      const epLabel = (profile.timeline_position && profile.timeline_position.label) ? profile.timeline_position.label : "S01E01";
      const countLabel = (profile.attributes && profile.attributes["Всего ключевых отметок"]) ? profile.attributes["Всего ключевых отметок"] : `${profile.chronicle ? profile.chronicle.length : 0} вех`;
      badgeEl.innerText = `${epLabel} • ${countLabel}`;
    }

    const avatarEl = document.getElementById(`${prefix}Avatar`);
    if (avatarEl) {
      const fallback = prefix === "character" ? "👤" : (prefix === "location" ? "🏰" : "⚔️");
      avatarEl.innerHTML = formatAvatarHtml(profile.avatar_url, fallback);
    }

    // Актуальное состояние
    const stateBox = document.getElementById(`${prefix}CurrentState`);
    if (stateBox) {
      const curLabel = (profile.timeline_position && profile.timeline_position.label) ? profile.timeline_position.label : "";
      stateBox.innerHTML = `
        <div style="font-weight: 700; color: var(--accent-gold); font-family: 'Cinzel', serif; margin-bottom: 6px; letter-spacing: 0.04em;">
          📌 Текущее состояние на момент ${curLabel}:
        </div>
        <div style="font-size: 1.05rem; line-height: 1.65;">${profile.current_status || 'Сведения обновляются.'}</div>
      `;
    }

    // Лента ключевых сюжетных вех
    const stream = document.getElementById(`${prefix}TimelineStream`);
    if (stream) {
      stream.innerHTML = "";
      const chronicle = profile.chronicle || [];
      if (chronicle.length > 0) {
        chronicle.forEach((milestone, i) => {
          const card = document.createElement("div");
          const isActive = milestone.is_active !== false;
          card.className = isActive ? "timeline-milestone-card active-state" : "timeline-milestone-card superseded-state";
          
          const statusBadge = isActive 
            ? `<span style="font-size:0.78rem; background:rgba(34, 197, 94, 0.15); color:#4ade80; border:1px solid rgba(74, 222, 128, 0.4); border-radius:4px; padding:2px 8px; margin-left:8px; font-weight:700; font-family:'Cinzel', serif;">🟢 Актуально</span>`
            : `<span style="font-size:0.78rem; background:rgba(148, 163, 184, 0.1); color:var(--text-muted); border:1px solid var(--border-color); border-radius:4px; padding:2px 8px; margin-left:8px; font-family:'Cinzel', serif;">⌛ Архив</span>`;

          card.innerHTML = `
            <div class="milestone-header" style="margin-bottom: 8px;">
              <div>
                <span class="milestone-title" style="font-size: 1.05rem; color: var(--accent-gold); font-weight:700; font-family:'Cinzel', serif; letter-spacing:0.04em;">#${i + 1}. ${milestone.attribute_name || 'Событие'}</span>
                ${statusBadge}
              </div>
              <span class="milestone-badge">${milestone.source_label || ''}</span>
            </div>
            <div class="milestone-desc" style="font-size: 1.02rem; line-height: 1.65; color: var(--text-main);">${milestone.attribute_value || ''}</div>
          `;
          stream.appendChild(card);
        });
      } else {
        stream.innerHTML = `<p style="font-size:0.95rem; color:var(--text-muted); padding: 10px;">К этой серии ключевых сюжетных событий еще нет.</p>`;
      }
    }
  } catch (err) {
    console.error("Ошибка загрузки летописи:", err);
  }
}

// --- RAG Q&A ---
function setQuery(text) {
  const input = document.getElementById("queryInput");
  if (input) {
    input.value = text;
    executeSearch();
  }
}

async function executeSearch() {
  const queryInput = document.getElementById("queryInput");
  if (!queryInput) return;
  const query = queryInput.value.trim();
  if (!query) return;

  const index = getActiveTimelineIndex();
  const searchBtn = document.getElementById("searchBtn");
  const loading = document.getElementById("qaLoading");
  const result = document.getElementById("qaResult");

  if (searchBtn) searchBtn.disabled = true;
  if (loading) loading.style.display = "block";
  if (result) result.style.display = "none";

  try {
    const res = await fetch(`${API_BASE}/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        work_id: currentWorkId,
        query: query,
        timeline_index: index,
        top_k: 15
      })
    });

    if (!res.ok) {
      alert("Ошибка генерации ответа. Попробуйте еще раз.");
      return;
    }

    const data = await res.json();
    const answerEl = document.getElementById("answerText");
    if (answerEl) answerEl.innerText = data.answer;

    const sourcesList = document.getElementById("sourcesList");
    if (sourcesList) {
      sourcesList.innerHTML = "";
      if (data.cited_sources && data.cited_sources.length > 0) {
        data.cited_sources.forEach(src => {
          const card = document.createElement("div");
          card.className = "source-card";
          card.innerHTML = `
            <div class="source-card-header">
              <span>${src.source_label}</span>
              <span style="font-size:0.8rem; color:var(--text-muted);">Релевантность: ${src.score}</span>
            </div>
            <div style="font-size:0.95rem; color:#cbd5e1; line-height: 1.5;">${src.content.substring(0, 180)}...</div>
          `;
          sourcesList.appendChild(card);
        });
      }
    }

    if (result) result.style.display = "block";
  } catch (err) {
    console.error("Ошибка поиска:", err);
    alert("Сетевая ошибка при обращении к ИИ.");
  } finally {
    if (searchBtn) searchBtn.disabled = false;
    if (loading) loading.style.display = "none";
  }
}
