const state = {
  view: "analysis",
  notebookDate: "",
  lastItems: [],
  notebookItems: [],
  recognizedText: "",
  expandedWords: new Set(),
  selectedWords: new Set(),
  expandedNotebookIndex: null,
  images: [],
};

const sampleText = document.querySelector("#articleText");
const inputPanel = document.querySelector("#inputPanel");
const imageInput = document.querySelector("#imageInput");
const imagePreviewList = document.querySelector("#imagePreviewList");
const analyzeBtn = document.querySelector("#analyzeBtn");
const notebookBtn = document.querySelector("#notebookBtn");
const refreshNotebook = document.querySelector("#refreshNotebook");
const resultsSection = document.querySelector("#resultsSection");
const results = document.querySelector("#results");
const resultMeta = document.querySelector("#resultMeta");
const selectAllBtn = document.querySelector("#selectAllBtn");
const clearSelectBtn = document.querySelector("#clearSelectBtn");
const batchFavoriteBtn = document.querySelector("#batchFavoriteBtn");
const recognizedText = document.querySelector("#recognizedText");
const agentSteps = document.querySelector("#agentSteps");
const notebookSection = document.querySelector("#notebookSection");
const notebookTitle = document.querySelector("#notebookTitle");
const notebookList = document.querySelector("#notebookList");
const notebookDetail = document.querySelector("#notebookDetail");
const latestQuery = document.querySelector("#latestQuery");
const queryCount = document.querySelector("#queryCount");
const favoriteCount = document.querySelector("#favoriteCount");
const chatInput = document.querySelector("#chatInput");
const chatBtn = document.querySelector("#chatBtn");
const chatOutput = document.querySelector("#chatOutput");
const analysisPage = document.querySelector("#analysisPage");
const analysisNav = document.querySelector("#analysisNav");
const allNotebookNav = document.querySelector("#allNotebookNav");
const todayNotebookNav = document.querySelector("#todayNotebookNav");
const dateNotebookNav = document.querySelector("#dateNotebookNav");
const notebookDate = document.querySelector("#notebookDate");
const dateSelect = document.querySelector("#dateSelect");

const categoryLabels = {
  need_memory: "常考，需要记忆",
  meaning_only: "只需知道意思",
};

function today() {
  return new Date().toISOString().slice(0, 10);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "请求失败");
  }
  return data;
}

function setView(view, date = "") {
  state.view = view;
  state.notebookDate = date;
  const notebookView = view === "notebook";

  analysisPage.classList.toggle("hidden", notebookView);
  resultsSection.classList.toggle("hidden", notebookView);
  notebookSection.classList.toggle("hidden", !notebookView);

  analysisNav.classList.toggle("active", !notebookView);
  allNotebookNav.classList.toggle("active", notebookView && !date);
  todayNotebookNav.classList.toggle("active", notebookView && date === today());
  dateNotebookNav.classList.toggle("active", notebookView && Boolean(date) && date !== today());

  if (notebookView) {
    loadNotebook(date);
    notebookSection.scrollIntoView({ behavior: "smooth", block: "start" });
  } else {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function setSteps(steps) {
  agentSteps.innerHTML = steps.map((step) => `<li>${escapeHtml(step)}</li>`).join("");
}

function addImageFiles(files) {
  const imageFiles = [...files].filter((file) => file.type.startsWith("image/"));
  imageFiles.forEach((file) => {
    state.images.push({
      id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
      file,
      url: URL.createObjectURL(file),
    });
  });
  renderImagePreviews();
}

function renderImagePreviews() {
  if (!state.images.length) {
    imagePreviewList.innerHTML = "";
    return;
  }
  imagePreviewList.innerHTML = state.images.map((image) => `
    <div class="image-preview" data-id="${escapeHtml(image.id)}">
      <img src="${image.url}" alt="${escapeHtml(image.file.name || "待识别图片")}">
      <button class="remove-image" type="button" aria-label="移除图片" title="移除图片">×</button>
    </div>
  `).join("");

  document.querySelectorAll(".remove-image").forEach((button) => {
    button.addEventListener("click", () => {
      const id = button.closest(".image-preview").dataset.id;
      const image = state.images.find((item) => item.id === id);
      if (image) URL.revokeObjectURL(image.url);
      state.images = state.images.filter((item) => item.id !== id);
      renderImagePreviews();
    });
  });
}

function fileToDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error("图片读取失败"));
    reader.readAsDataURL(file);
  });
}

async function analyze() {
  setView("analysis");
  analyzeBtn.disabled = true;
  analyzeBtn.textContent = "分析中";
  state.expandedWords.clear();
  state.selectedWords.clear();
  updateBatchControls();
  results.innerHTML = "";
  resultMeta.textContent = "Agent 正在处理";
  setSteps(["感知输入", "识别用户意图", "构造提示词", "等待模型生成"]);

  try {
    const examType = document.querySelector("#examType").value;
    const hasImages = state.images.length > 0;
    const endpoint = hasImages ? "/api/analyze/image" : "/api/analyze/text";
    const body = hasImages
      ? {
          imageName: state.images.map((image) => image.file.name || "clipboard-image").join(", "),
          images: await Promise.all(state.images.map(async (image) => ({
            name: image.file.name || "clipboard-image",
            type: image.file.type || "image/png",
            dataUrl: await fileToDataUrl(image.file),
          }))),
          text: sampleText.value,
          examType,
        }
      : { text: sampleText.value, examType };

    const data = await api(endpoint, {
      method: "POST",
      body: JSON.stringify(body),
    });
    state.lastItems = (data.items || []).map(normalizeItem);
    state.recognizedText = data.recognizedText || sampleText.value;
    setSteps(data.agentSteps || ["已完成"]);
    if (data.assistantAnswer) {
      results.innerHTML = formatAnswer(data.assistantAnswer);
    } else {
      renderResults(state.lastItems);
    }
    renderHighlightedText(state.recognizedText, state.lastItems);
    updateStats({
      latestQueryTime: data.latestQueryTime,
      queryCount: data.queryCount,
    });
    resultMeta.textContent = data.assistantAnswer ? "已完成学习指令" : `本次生成 ${state.lastItems.length} 个生词 / 短语`;
  } catch (error) {
    state.lastItems = [];
    state.recognizedText = "";
    results.innerHTML = `<div class="error">${escapeHtml(error.message)}</div>`;
    recognizedText.innerHTML = `<div class="error">${escapeHtml(error.message)}</div>`;
    resultMeta.textContent = "分析失败";
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.textContent = "开始分析";
  }
}

async function askSupplement() {
  const message = chatInput.value.trim();
  if (!message) {
    chatOutput.classList.remove("hidden");
    chatOutput.innerHTML = `<div class="error">请输入要补充解析的单词、短语、句子或学习要求。</div>`;
    return;
  }

  chatBtn.disabled = true;
  chatBtn.textContent = "解析中";
  chatOutput.classList.remove("hidden");
  chatOutput.innerHTML = `<div class="empty">AI 正在补充解析...</div>`;

  try {
    const examType = document.querySelector("#examType").value;
    const data = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        examType,
        context: state.recognizedText || sampleText.value,
      }),
    });

    if (data.mode === "vocab" && data.item) {
      normalizeItem(data.item);
      upsertItem(data.item);
      setView("analysis");
      renderResults(state.lastItems);
      renderHighlightedText(state.recognizedText || sampleText.value, state.lastItems);
      chatOutput.innerHTML = `<p>${escapeHtml(data.answer)}</p>`;
      resultMeta.textContent = `已补充生词：${data.item.word}`;
    } else {
      chatOutput.innerHTML = formatAnswer(data.answer);
    }
  } catch (error) {
    chatOutput.innerHTML = `<div class="error">${escapeHtml(error.message)}</div>`;
  } finally {
    chatBtn.disabled = false;
    chatBtn.textContent = "AI 解析";
  }
}

function normalizeItem(item) {
  if (!item.category) {
    const text = `${item.difficulty || ""} ${item.reason || ""}`;
    item.category = text.includes("核心") || text.includes("考研") || text.includes("高考")
      ? "need_memory"
      : "meaning_only";
  }
  return item;
}

function upsertItem(item) {
  const index = state.lastItems.findIndex(
    (entry) => entry.word.toLowerCase() === item.word.toLowerCase(),
  );
  if (index >= 0) {
    state.lastItems[index] = item;
  } else {
    state.lastItems.unshift(item);
  }
}

function renderResults(items) {
  if (!items.length) {
    results.innerHTML = `<div class="empty">没有提取到明显生词。</div>`;
    updateBatchControls();
    return;
  }
  results.innerHTML = items.map((item) => renderVocabCard(normalizeItem(item), "result")).join("");
  bindResultEvents();
}

function bindResultEvents() {
  document.querySelectorAll(".vocab-card.result-card").forEach((card) => {
    card.addEventListener("click", () => {
      const word = card.dataset.word;
      if (state.expandedWords.has(word)) {
        state.expandedWords.delete(word);
      } else {
        state.expandedWords.add(word);
      }
      renderResults(state.lastItems);
    });
  });
  document.querySelectorAll(".star-btn").forEach((button) => {
    button.addEventListener("click", (event) => {
      event.stopPropagation();
      toggleFavorite(button.dataset.word, button);
    });
  });
  document.querySelectorAll(".batch-select").forEach((checkbox) => {
    checkbox.addEventListener("click", (event) => event.stopPropagation());
    checkbox.addEventListener("change", (event) => {
      const word = event.target.dataset.word;
      if (event.target.checked) {
        state.selectedWords.add(word);
      } else {
        state.selectedWords.delete(word);
      }
      updateBatchControls();
    });
  });
  updateBatchControls();
}

function renderVocabCard(item, mode) {
  const expanded = mode === "detail" || state.expandedWords.has(item.word);
  const className = mode === "result" ? "result-card" : "detail-card";
  return `
    <article class="vocab-card ${className}" data-word="${escapeHtml(item.word)}">
      ${mode === "result" ? renderSelectBox(item) : ""}
      <div class="word-row">
        <div>
          <div class="word">${escapeHtml(item.word)}</div>
          <div class="phonetic">${escapeHtml(item.phonetic || "/待查询/")}</div>
        </div>
        ${mode === "result" ? renderStar(item) : ""}
      </div>
      <div class="card-meta">
        <span class="tag">${escapeHtml(item.difficulty || "学习词汇")}</span>
        <span class="category">${escapeHtml(categoryLabels[item.category] || "未分类")}</span>
      </div>
      <p><strong>词义：</strong>${escapeHtml(item.meaning || "")}</p>
      ${expanded ? `
        <p><strong>词性：</strong>${escapeHtml(item.partOfSpeech || "")}</p>
        <p><strong>使用场景：</strong>${escapeHtml(item.usageScene || "")}</p>
        <p><strong>例句：</strong>${escapeHtml(item.example || "")}</p>
        <p><strong>原文语境：</strong>${escapeHtml(item.contextSentence || "")}</p>
        ${renderCollocationList(item.collocations)}
        <p><strong>收藏时间：</strong>${escapeHtml(item.favoriteTime || item.favoriteDate || "尚未收藏")}</p>
      ` : `<p class="expand-hint">点击词卡展开详情</p>`}
    </article>
  `;
}

function renderSelectBox(item) {
  const checked = state.selectedWords.has(item.word) ? "checked" : "";
  return `
    <label class="select-card" title="选择用于批量收藏">
      <input class="batch-select" data-word="${escapeHtml(item.word)}" type="checkbox" ${checked}>
      <span>选择</span>
    </label>
  `;
}

function renderCollocationList(collocations) {
  if (!Array.isArray(collocations) || !collocations.length) {
    return "";
  }
  return `
    <div class="collocation-list">
      <strong>短语搭配：</strong>
      <ul>
        ${collocations.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
      </ul>
    </div>
  `;
}

function renderStar(item) {
  const active = item.favorited ? "active" : "";
  const label = item.favorited ? "取消收藏" : "收藏";
  const icon = item.favorited ? "★" : "☆";
  return `<button class="star-btn ${active}" data-word="${escapeHtml(item.word)}" type="button" aria-label="${label}" title="${label}">${icon}</button>`;
}

async function toggleFavorite(word, button) {
  const item = state.lastItems.find((entry) => entry.word === word);
  if (!item) return;
  if (item.favorited) {
    await api("/api/notebook/unfavorite", {
      method: "POST",
      body: JSON.stringify({ word }),
    });
    item.favorited = false;
  } else {
    await favoriteItem(item);
  }
  button.textContent = item.favorited ? "★" : "☆";
  button.classList.toggle("active", item.favorited);
  await loadStats();
  await loadNotebookDates();
}

function updateBatchControls() {
  if (!selectAllBtn || !clearSelectBtn || !batchFavoriteBtn) return;
  const count = state.selectedWords.size;
  batchFavoriteBtn.textContent = count ? `收藏选中（${count}）` : "收藏选中";
  batchFavoriteBtn.disabled = count === 0;
  clearSelectBtn.disabled = count === 0;
}

function selectAllResults() {
  state.lastItems.forEach((item) => state.selectedWords.add(item.word));
  renderResults(state.lastItems);
}

function clearSelectedResults() {
  state.selectedWords.clear();
  renderResults(state.lastItems);
}

async function favoriteItem(item) {
  await api("/api/notebook/favorite", {
    method: "POST",
    body: JSON.stringify({
      item: { ...item, reviewStatus: "未复习", category: item.category },
      favoriteTime: new Date().toLocaleString(),
      favoriteDate: today(),
    }),
  });
  item.favorited = true;
}

async function batchFavoriteSelected() {
  const selectedItems = state.lastItems.filter((item) => state.selectedWords.has(item.word));
  if (!selectedItems.length) return;
  batchFavoriteBtn.disabled = true;
  batchFavoriteBtn.textContent = "收藏中";
  try {
    for (const item of selectedItems) {
      if (!item.favorited) {
        await favoriteItem(item);
      }
    }
    state.selectedWords.clear();
    renderResults(state.lastItems);
    await loadStats();
    await loadNotebookDates();
    resultMeta.textContent = `已收藏 ${selectedItems.length} 项`;
  } catch (error) {
    resultMeta.textContent = "批量收藏失败";
  } finally {
    updateBatchControls();
  }
}

async function loadNotebook(date = state.notebookDate) {
  const suffix = date ? `?date=${encodeURIComponent(date)}` : "";
  const data = await api(`/api/notebook/list${suffix}`);
  state.notebookItems = data.items.map(normalizeItem);
  state.expandedNotebookIndex = null;
  notebookTitle.textContent = date ? `${date} 单词本` : "全部单词本";

  if (!state.notebookItems.length) {
    notebookList.innerHTML = `<div class="empty">${date ? "这一天还没有收藏单词。" : "还没有收藏单词。"}</div>`;
    notebookDetail.classList.add("hidden");
    notebookDetail.innerHTML = "";
    return;
  }

  notebookList.innerHTML = renderNotebookGroups(state.notebookItems);
  document.querySelectorAll(".notebook-item").forEach((button) => {
    button.addEventListener("click", () => toggleNotebookDetail(Number(button.dataset.index)));
  });
  notebookDetail.classList.remove("hidden");
  notebookDetail.innerHTML = `<div class="empty">点击左侧任意单词，打开完整词卡；再次点击可收回。</div>`;
}

function renderNotebookGroups(items) {
  const groups = [
    ["need_memory", items.filter((item) => item.category === "need_memory")],
    ["meaning_only", items.filter((item) => item.category !== "need_memory")],
  ];
  return groups
    .filter(([, groupItems]) => groupItems.length)
    .map(([key, groupItems]) => `
      <section class="notebook-group">
        <h3>${categoryLabels[key]}</h3>
        ${groupItems.map((item) => {
          const index = items.indexOf(item);
          return `
            <button class="notebook-item" data-index="${index}" type="button">
              <div>
                <strong>${escapeHtml(item.word)}</strong>
                <small>${escapeHtml(item.phonetic || "")}</small>
              </div>
              <span>${escapeHtml(item.meaning || "")}</span>
              <span>${escapeHtml(item.favoriteDate || item.favoriteTime || "")}</span>
            </button>
          `;
        }).join("")}
      </section>
    `).join("");
}

function toggleNotebookDetail(index) {
  if (state.expandedNotebookIndex === index) {
    state.expandedNotebookIndex = null;
    document.querySelectorAll(".notebook-item").forEach((button) => button.classList.remove("active"));
    notebookDetail.innerHTML = `<div class="empty">点击左侧任意单词，打开完整词卡；再次点击可收回。</div>`;
    return;
  }
  state.expandedNotebookIndex = index;
  document.querySelectorAll(".notebook-item").forEach((button) => {
    button.classList.toggle("active", Number(button.dataset.index) === index);
  });
  const item = state.notebookItems[index];
  notebookDetail.innerHTML = renderVocabCard(item, "detail");
}

function renderHighlightedText(text, items) {
  const words = [...new Set(items.map((item) => item.word).filter(Boolean))]
    .sort((a, b) => b.length - a.length);
  if (!text || !words.length) {
    recognizedText.textContent = text || "完成一次识别后，这里会展示全文并高亮生词位置。";
    return;
  }
  const pattern = new RegExp(`\\b(${words.map(escapeRegExp).join("|")})(?:s|ed|ing)?\\b`, "gi");
  const html = escapeHtml(text).replace(pattern, (match) => `<mark>${match}</mark>`);
  recognizedText.innerHTML = html;
}

function escapeRegExp(value) {
  return String(value).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

async function loadNotebookDates() {
  const data = await api("/api/notebook/dates");
  dateSelect.innerHTML = `<option value="">全部日期</option>` + data.dates.map(
    (date) => `<option value="${escapeHtml(date)}">${escapeHtml(date)}</option>`,
  ).join("");
  dateSelect.value = state.notebookDate || "";
}

async function loadStats() {
  const data = await api("/api/user/stats");
  updateStats(data);
}

function updateStats(data) {
  latestQuery.textContent = data.latestQueryTime || "暂无";
  queryCount.textContent = data.queryCount ?? 0;
  if (data.favoriteCount !== undefined) {
    favoriteCount.textContent = data.favoriteCount;
  } else {
    loadStats();
  }
}

function formatAnswer(answer) {
  const safe = escapeHtml(answer || "暂无回答");
  return `<div class="chat-answer">${safe.replaceAll("\n", "<br>")}</div>`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

analyzeBtn.addEventListener("click", analyze);
selectAllBtn.addEventListener("click", selectAllResults);
clearSelectBtn.addEventListener("click", clearSelectedResults);
batchFavoriteBtn.addEventListener("click", batchFavoriteSelected);
chatBtn.addEventListener("click", askSupplement);
chatInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    askSupplement();
  }
});
notebookBtn.addEventListener("click", () => setView("notebook"));
refreshNotebook.addEventListener("click", () => loadNotebook());
analysisNav.addEventListener("click", () => setView("analysis"));
allNotebookNav.addEventListener("click", () => setView("notebook"));
todayNotebookNav.addEventListener("click", () => setView("notebook", today()));
dateNotebookNav.addEventListener("click", () => {
  if (notebookDate.value) {
    setView("notebook", notebookDate.value);
  }
});
dateSelect.addEventListener("change", () => setView("notebook", dateSelect.value));

imageInput.addEventListener("change", () => {
  addImageFiles(imageInput.files);
  imageInput.value = "";
});

inputPanel.addEventListener("dragover", (event) => {
  event.preventDefault();
  inputPanel.classList.add("dragover");
});

inputPanel.addEventListener("dragleave", () => {
  inputPanel.classList.remove("dragover");
});

inputPanel.addEventListener("drop", (event) => {
  event.preventDefault();
  inputPanel.classList.remove("dragover");
  addImageFiles(event.dataTransfer.files);
});

document.addEventListener("paste", (event) => {
  const items = [...(event.clipboardData?.items || [])];
  const files = items
    .filter((item) => item.kind === "file" && item.type.startsWith("image/"))
    .map((item) => item.getAsFile())
    .filter(Boolean);
  if (!files.length) return;
  event.preventDefault();
  addImageFiles(files);
});

notebookDate.value = today();
updateBatchControls();
loadStats();
loadNotebookDates();
