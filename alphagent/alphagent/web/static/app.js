const API_BASE = "/api";

const state = {
  conversationId: createConversationId(),
  loading: false,
  collectedData: {},
  checklist: {},
};

const messagesEl = document.getElementById("messages");
const composerForm = document.getElementById("composerForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const newChatBtn = document.getElementById("newChatBtn");
const validateBtn = document.getElementById("validateBtn");
const exportBtn = document.getElementById("exportBtn");
const conversationIdEl = document.getElementById("conversationId");
const modelNameEl = document.getElementById("modelName");
const validationStatusEl = document.getElementById("validationStatus");
const completeStatusEl = document.getElementById("completeStatus");
const checklistProgressEl = document.getElementById("checklistProgress");
const errorListEl = document.getElementById("errorList");
const dataPreviewEl = document.getElementById("dataPreview");
const flowDiagramEl = document.getElementById("flowDiagram");
const patchForm = document.getElementById("patchForm");
const patchFieldPathEl = document.getElementById("patchFieldPath");
const patchValueEl = document.getElementById("patchValue");

function setElText(el, text) {
  if (el) el.textContent = text;
}

function createConversationId() {
  return `web-${crypto.randomUUID().slice(0, 8)}`;
}

function setLoading(loading) {
  state.loading = loading;
  sendBtn.disabled = loading;
  messageInput.disabled = loading;
  validateBtn.disabled = loading;
  exportBtn.disabled = loading;
}

function clearMessages() {
  messagesEl.innerHTML = "";
}

function appendMessage(role, content, meta = "") {
  const empty = messagesEl.querySelector(".empty-state");
  if (empty) empty.remove();

  const wrapper = document.createElement("div");
  wrapper.className = `message ${role}`;

  if (meta) {
    const metaEl = document.createElement("div");
    metaEl.className = "message-meta";
    metaEl.textContent = meta;
    wrapper.appendChild(metaEl);
  }

  const body = document.createElement("div");
  body.textContent = content;
  wrapper.appendChild(body);
  messagesEl.appendChild(wrapper);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function showLoadingMessage() {
  const wrapper = document.createElement("div");
  wrapper.className = "message agent";
  wrapper.id = "loadingMessage";
  wrapper.innerHTML = `
    <div class="loading">
      <span class="dot"></span><span class="dot"></span><span class="dot"></span>
      Agent 正在思考...
    </div>
  `;
  messagesEl.appendChild(wrapper);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function hideLoadingMessage() {
  document.getElementById("loadingMessage")?.remove();
}

function flattenChecklist(checklist) {
  const items = [];
  for (const [section, fields] of Object.entries(checklist || {})) {
    for (const [field, status] of Object.entries(fields || {})) {
      if (typeof status !== "object") continue;
      items.push({
        key: `${section}.${field}`,
        done: status.status === "completed",
      });
    }
  }
  return items;
}

function renderChecklist(checklist) {
  const items = flattenChecklist(checklist);
  if (!items.length) {
    checklistProgressEl.innerHTML = `<div class="meta-row">暂无清单数据。</div>`;
    completeStatusEl.textContent = "0%";
    return;
  }

  const doneCount = items.filter((item) => item.done).length;
  const percent = Math.round((doneCount / items.length) * 100);
  completeStatusEl.textContent = `${percent}%`;

  checklistProgressEl.innerHTML = items
    .map(
      (item) => `
      <div class="checklist-item ${item.done ? "done" : "pending"}">
        <span>${item.key}</span>
        <span>${item.done ? "✓" : "…"}</span>
      </div>`
    )
    .join("");
}

function updateSidebar(result) {
  const {
    model,
    isValid,
    validationErrors,
    collectedData,
    checklist,
    isComplete,
    followUpHint,
  } = result;

  conversationIdEl.textContent = state.conversationId;
  if (model) modelNameEl.textContent = model;

  validationStatusEl.className = "status-badge";
  if (isValid === true) {
    validationStatusEl.classList.add("valid");
    validationStatusEl.textContent = "验证通过";
  } else if (isComplete && isValid === false) {
    validationStatusEl.classList.add("invalid");
    validationStatusEl.textContent = "待修正";
  } else {
    validationStatusEl.classList.add("pending");
    validationStatusEl.textContent = "采集中";
  }

  if (checklist) {
    state.checklist = checklist;
    renderChecklist(checklist);
  }

  const errors = (validationErrors || []).filter((e) => e.severity !== "warning");
  errorListEl.innerHTML = errors.length
    ? errors
        .slice(0, 8)
        .map((item) => `<div class="error-item">${item.field || item.type}: ${item.message}</div>`)
        .join("")
    : followUpHint
      ? `<div class="meta-row">${followUpHint}</div>`
      : `<div class="meta-row">暂无 blocking 错误。</div>`;

  if (collectedData) {
    state.collectedData = collectedData;
    setElText(dataPreviewEl, JSON.stringify(collectedData, null, 2));
    loadFlowDiagram();
  }
}

async function loadFlowDiagram() {
  try {
    const result = await apiRequest(`/conversation/${state.conversationId}/flow-diagram`);
    setElText(flowDiagramEl, result.mermaid);
  } catch {
    setElText(flowDiagramEl, "暂无流程结构");
  }
}

async function patchField(fieldPath, value) {
  setLoading(true);
  try {
    const result = await apiRequest(`/conversation/${state.conversationId}/data`, {
      method: "PATCH",
      body: JSON.stringify({ field_path: fieldPath, value }),
    });
    updateSidebar({
      isValid: result.is_valid,
      validationErrors: result.validation_errors,
      collectedData: result.collected_data,
      checklist: result.checklist,
      isComplete: result.is_complete,
      followUpHint: result.follow_up_hint,
    });
    appendMessage("agent", `已更新 ${fieldPath}`, "系统");
  } catch (error) {
    appendMessage("agent", `修正失败：${error.message}`, "系统");
  } finally {
    setLoading(false);
  }
}

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "请求失败");
  }
  return data;
}

async function loadHealth() {
  try {
    const health = await apiRequest("/health");
    modelNameEl.textContent = health.default_model || "默认模型";
  } catch {
    modelNameEl.textContent = "服务不可用";
  }
}

async function sendMessage(text) {
  setLoading(true);
  showLoadingMessage();

  try {
    const result = await apiRequest("/chat", {
      method: "POST",
      body: JSON.stringify({
        conversation_id: state.conversationId,
        user_message: text,
      }),
    });

    hideLoadingMessage();
    appendMessage("agent", result.agent_message, `Agent · ${result.model}`);
    updateSidebar({
      model: result.model,
      isValid: result.is_valid,
      validationErrors: result.validation_errors,
      collectedData: result.collected_data,
      checklist: result.checklist,
      isComplete: result.is_complete,
      followUpHint: result.follow_up_hint,
    });
  } catch (error) {
    hideLoadingMessage();
    appendMessage("agent", `出错了：${error.message}`, "系统");
  } finally {
    setLoading(false);
  }
}

async function validateConversation() {
  setLoading(true);
  try {
    const result = await apiRequest("/validate", {
      method: "POST",
      body: JSON.stringify({ conversation_id: state.conversationId }),
    });
    updateSidebar({
      model: modelNameEl.textContent,
      isValid: result.valid,
      validationErrors: result.errors,
      collectedData: state.collectedData,
      checklist: state.checklist,
      isComplete: false,
      followUpHint: result.follow_up_hint,
    });
  } catch (error) {
    appendMessage("agent", `验证失败：${error.message}`, "系统");
  } finally {
    setLoading(false);
  }
}

async function exportKnowledgeKit() {
  setLoading(true);
  try {
    const result = await apiRequest(`/export/${state.conversationId}`);
    const blob = new Blob([JSON.stringify(result.files, null, 2)], {
      type: "application/json;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${state.conversationId}-knowledge-kit.json`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    const hint =
      error.message === "对话不存在" || error.message.includes("404")
        ? "请先发送至少一条消息完成对话，再导出知识包。"
        : error.message.includes("暂无可导出")
          ? "当前还没有可导出的流程数据，请继续补充业务流程。"
          : error.message;
    appendMessage("agent", `导出失败：${hint}`, "系统");
  } finally {
    setLoading(false);
  }
}

function startNewConversation() {
  state.conversationId = createConversationId();
  state.collectedData = {};
  state.checklist = {};
  clearMessages();
  messagesEl.innerHTML = `
    <div class="empty-state">
      <p>已开始新对话。</p>
      <p>请描述你想梳理的业务流程。</p>
    </div>
  `;
  updateSidebar({
    model: modelNameEl.textContent,
    isValid: null,
    validationErrors: [],
    collectedData: { basic_info: {}, process_structure: {}, roles: {}, tools: {} },
    checklist: {},
    isComplete: false,
  });
}

composerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = messageInput.value.trim();
  if (!text || state.loading) return;

  appendMessage("user", text, "你");
  messageInput.value = "";
  await sendMessage(text);
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    composerForm.requestSubmit();
  }
});

newChatBtn.addEventListener("click", startNewConversation);
validateBtn.addEventListener("click", validateConversation);
exportBtn.addEventListener("click", exportKnowledgeKit);
patchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const fieldPath = patchFieldPathEl.value.trim();
  const value = patchValueEl.value.trim();
  if (!fieldPath || !value || state.loading) return;
  await patchField(fieldPath, value);
  patchValueEl.value = "";
});

conversationIdEl.textContent = state.conversationId;
loadHealth();
