// ---------- Auth state ----------
// The token proves who you are on every request. localStorage keeps you
// logged in across page refreshes/browser restarts (this is a real deployed
// app, not a sandboxed preview, so localStorage is the right tool here).
let authToken = localStorage.getItem("authToken");
let currentUserEmail = null;

const authBar = {
  emailEl: document.getElementById("userEmail"),
  logoutBtn: document.getElementById("logoutBtn"),
  showAuthBtn: document.getElementById("showAuthBtn"),
};
const authModal = document.getElementById("authModal");
const authEmailInput = document.getElementById("authEmail");
const authPasswordInput = document.getElementById("authPassword");
const authSubmitBtn = document.getElementById("authSubmitBtn");
const authToggleBtn = document.getElementById("authToggleBtn");
const authCloseBtn = document.getElementById("authCloseBtn");
const authTitle = document.getElementById("authTitle");
const authError = document.getElementById("authError");

let authMode = "login"; // or "signup"

function authHeaders() {
  return authToken ? { Authorization: `Bearer ${authToken}` } : {};
}

function setLoggedInUI(email) {
  currentUserEmail = email;
  authBar.emailEl.textContent = email;
  authBar.emailEl.hidden = false;
  authBar.logoutBtn.hidden = false;
  authBar.showAuthBtn.hidden = true;
}

function setLoggedOutUI() {
  currentUserEmail = null;
  authBar.emailEl.hidden = true;
  authBar.logoutBtn.hidden = true;
  authBar.showAuthBtn.hidden = false;
}

async function refreshAuthState() {
  if (!authToken) {
    setLoggedOutUI();
    return;
  }
  try {
    const res = await fetch("/api/auth/me", { headers: authHeaders() });
    if (!res.ok) throw new Error("session expired");
    const user = await res.json();
    setLoggedInUI(user.email);
  } catch {
    authToken = null;
    localStorage.removeItem("authToken");
    setLoggedOutUI();
  }
}

authBar.showAuthBtn.addEventListener("click", () => {
  authMode = "login";
  authTitle.textContent = "Log in";
  authSubmitBtn.textContent = "Log in";
  authToggleBtn.textContent = "Need an account? Sign up";
  authError.textContent = "";
  authModal.hidden = false;
});

authBar.logoutBtn.addEventListener("click", () => {
  authToken = null;
  localStorage.removeItem("authToken");
  setLoggedOutUI();
  statusEl.textContent = "Logged out.";
});

authCloseBtn.addEventListener("click", () => {
  authModal.hidden = true;
});

authToggleBtn.addEventListener("click", () => {
  authMode = authMode === "login" ? "signup" : "login";
  authTitle.textContent = authMode === "login" ? "Log in" : "Sign up";
  authSubmitBtn.textContent = authMode === "login" ? "Log in" : "Sign up";
  authToggleBtn.textContent =
    authMode === "login" ? "Need an account? Sign up" : "Already have an account? Log in";
  authError.textContent = "";
});

authSubmitBtn.addEventListener("click", async () => {
  const email = authEmailInput.value.trim();
  const password = authPasswordInput.value;
  authError.textContent = "";

  if (!email || !password) {
    authError.textContent = "Email and password are required.";
    return;
  }

  authSubmitBtn.disabled = true;
  try {
    if (authMode === "signup") {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Sign up failed");
      }
      // Auto-login right after signup
    }

    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    const loginRes = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
    });
    if (!loginRes.ok) {
      const err = await loginRes.json().catch(() => ({}));
      throw new Error(err.detail || "Login failed");
    }
    const data = await loginRes.json();
    authToken = data.access_token;
    localStorage.setItem("authToken", authToken);
    setLoggedInUI(email);
    authModal.hidden = true;
    authEmailInput.value = "";
    authPasswordInput.value = "";
  } catch (e) {
    authError.textContent = e.message;
  } finally {
    authSubmitBtn.disabled = false;
  }
});

refreshAuthState();

// ---------- Review flow ----------
const reviewBtn = document.getElementById("reviewBtn");
const downloadBtn = document.getElementById("downloadBtn");
const codeEl = document.getElementById("code");
const languageEl = document.getElementById("language");
const outputEl = document.getElementById("output");
const statusEl = document.getElementById("statusMsg");

let lastReview = null;

reviewBtn.addEventListener("click", async () => {
  const code = codeEl.value.trim();
  const language = languageEl.value;

  if (!code) {
    statusEl.textContent = "Please paste some code first.";
    return;
  }

  if (!authToken) {
    statusEl.textContent = "Please log in to run a review.";
    authModal.hidden = false;
    return;
  }

  reviewBtn.disabled = true;
  statusEl.textContent = "Analyzing your code with the LLM... this can take a few seconds.";
  outputEl.hidden = true;
  historyPanel.hidden = true;

  try {
    const res = await fetch("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ code, language }),
    });

    if (!res.ok) {
      let message = `Review failed (HTTP ${res.status})`;
      try {
        const err = await res.json();
        message = err.detail || message;
      } catch {
        // Response body wasn't valid JSON (server crash, proxy timeout, etc.)
        const text = await res.text().catch(() => "");
        if (text) message += `: ${text.slice(0, 200)}`;
      }
      throw new Error(message);
    }

    const review = await res.json();
    lastReview = review;
    renderReview(review);
    statusEl.textContent = "";
    outputEl.hidden = false;
  } catch (e) {
    statusEl.textContent = `Error: ${e.message}`;
  } finally {
    reviewBtn.disabled = false;
  }
});

downloadBtn.addEventListener("click", async () => {
  if (!lastReview) return;
  try {
    const res = await fetch("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({
        code: codeEl.value,
        language: languageEl.value,
        review: lastReview,
      }),
    });

    if (!res.ok) {
      let message = `Report generation failed (HTTP ${res.status})`;
      try {
        const err = await res.json();
        message = err.detail || message;
      } catch {
        const text = await res.text().catch(() => "");
        if (text) message += `: ${text.slice(0, 200)}`;
      }
      throw new Error(message);
    }

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "code_review_report.pdf";
    a.click();
    URL.revokeObjectURL(url);
  } catch (e) {
    statusEl.textContent = `Error: ${e.message}`;
  }
});

function renderReview(review) {
  document.getElementById("score").textContent = `${review.overall_quality_score}/100`;
  document.getElementById("summary").textContent = review.summary;

  const complexityBlock = document.getElementById("complexityBlock");
  if (review.complexity) {
    complexityBlock.hidden = false;
    document.getElementById("complexityText").textContent =
      `Time: ${review.complexity.time_complexity} | Space: ${review.complexity.space_complexity} — ${review.complexity.reasoning}`;
  } else {
    complexityBlock.hidden = true;
  }

  const issuesList = document.getElementById("issuesList");
  issuesList.innerHTML = "";
  if (review.issues.length === 0) {
    issuesList.innerHTML = "<p>No significant issues found. 🎉</p>";
  }
  review.issues.forEach((issue) => {
    const div = document.createElement("div");
    div.className = `issue-card ${issue.severity}`;
    div.innerHTML = `
      <div class="issue-title">${escapeHtml(issue.title)}</div>
      <div class="issue-meta">${issue.severity} · ${issue.category}${issue.line ? " · line " + issue.line : ""}</div>
      <div class="issue-explanation">${escapeHtml(issue.explanation)}</div>
      <div class="issue-suggestion">💡 ${escapeHtml(issue.suggestion)}</div>
    `;
    issuesList.appendChild(div);
  });

  const refactorList = document.getElementById("refactorList");
  refactorList.innerHTML = "";
  if (review.refactor_suggestions.length === 0) {
    refactorList.innerHTML = "<p>No refactor suggestions.</p>";
  }
  review.refactor_suggestions.forEach((r) => {
    const div = document.createElement("div");
    div.className = "refactor-card";
    div.innerHTML = `<p>${escapeHtml(r.description)}</p><pre>${escapeHtml(r.refactored_code)}</pre>`;
    refactorList.appendChild(div);
  });

  const notesList = document.getElementById("notesList");
  notesList.innerHTML = "";
  review.best_practices_notes.forEach((note) => {
    const li = document.createElement("li");
    li.textContent = note;
    notesList.appendChild(li);
  });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ---------- History panel ----------
const historyBtn = document.getElementById("historyBtn");
const historyPanel = document.getElementById("historyPanel");
const historyList = document.getElementById("historyList");

historyBtn.addEventListener("click", async () => {
  if (!authToken) {
    statusEl.textContent = "Please log in to view your history.";
    authModal.hidden = false;
    return;
  }

  outputEl.hidden = true;
  statusEl.textContent = "Loading history...";

  try {
    const res = await fetch("/api/history", { headers: authHeaders() });
    if (!res.ok) throw new Error(`Failed to load history (HTTP ${res.status})`);
    const items = await res.json();

    historyList.innerHTML = "";
    if (items.length === 0) {
      historyList.innerHTML = "<p>No reviews yet — run one to see it here.</p>";
    }
    items.forEach((item) => {
      const div = document.createElement("div");
      div.className = "history-item";
      const date = new Date(item.created_at).toLocaleString();
      div.innerHTML = `
        <div class="hist-title"><span>${escapeHtml(item.language)}</span><span>${item.overall_quality_score}/100</span></div>
        <div>${escapeHtml(item.summary)}</div>
        <div class="hist-meta">${date}</div>
      `;
      div.addEventListener("click", () => loadHistoryDetail(item.id));
      historyList.appendChild(div);
    });

    historyPanel.hidden = false;
    statusEl.textContent = "";
  } catch (e) {
    statusEl.textContent = `Error: ${e.message}`;
  }
});

async function loadHistoryDetail(id) {
  try {
    const res = await fetch(`/api/history/${id}`, { headers: authHeaders() });
    if (!res.ok) throw new Error(`Failed to load review (HTTP ${res.status})`);
    const data = await res.json();
    codeEl.value = data.code;
    languageEl.value = data.language;
    lastReview = data.review;
    renderReview(data.review);
    historyPanel.hidden = true;
    outputEl.hidden = false;
  } catch (e) {
    statusEl.textContent = `Error: ${e.message}`;
  }
}