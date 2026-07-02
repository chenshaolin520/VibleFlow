const API_BASE = "/api";

const state = {
  conversationId: createConversationId(),
  loading: false,
  collectedData: {},
};

const messagesEl = document.getElementById("messages");
const composerForm = document.getElementById("composerForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const newChatBtn = document.getElementById("newChatBtn");
const validateBtn = document.getElementById("validateBtn");
const conversationIdEl = document.getElementById("conversationId");
const modelNameEl = document.getElementById("modelName");
const validationStatusEl = document.getElementById("validationStatus");
const errorListEl = document.getElementById("errorList");
const dataPreviewEl = document.getElementById("dataPreview");

function createConversationId() {
  return `web-${crypto.randomUUID().slice(0, 8)}`;
}

function setLoading(loading) {
  state.loading = loading;
  sendBtn.disabled = loading;
  messageInput.disabled = loading;
  validateBtn.disabled = loading;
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

function updateSidebar({ model, isValid, validationErrors, collectedData }) {
  conversationIdEl.textContent = state.conversationId;
  if (model) modelNameEl.textContent = model;

  validationStatusEl.className = "status-badge";
  if (isValid === true) {
    validationStatusEl.classList.add("valid");
    validationStatusEl.textContent = "验证通过";
  } else if (isValid === false) {
    validationStatusEl.classList.add("invalid");
    validationStatusEl.textContent = "待完善";
  } else {
    validationStatusEl.classList.add("pending");
    validationStatusEl.textContent = "待完善";
  }

  const errors = validationErrors || [];
  errorListEl.innerHTML = errors.length
    ? errors
        .slice(0, 8)
        .map((item) => `<div class="error-item">${item.field}: ${item.message}</div>`)
        .join("")
    : `<div class="meta-row">暂无验证错误。</div>`;

  if (collectedData) {
    state.collectedData = collectedData;
    dataPreviewEl.textContent = JSON.stringify(collectedData, null, 2);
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
    updateSidebar(result);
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
    });
  } catch (error) {
    appendMessage("agent", `验证失败：${error.message}`, "系统");
  } finally {
    setLoading(false);
  }
}

function startNewConversation() {
  state.conversationId = createConversationId();
  state.collectedData = {};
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
    collectedData: { basic_info: {}, process_structure: {} },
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

conversationIdEl.textContent = state.conversationId;
loadHealth();
