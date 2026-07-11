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

  reviewBtn.disabled = true;
  statusEl.textContent = "Analyzing your code with the LLM... this can take a few seconds.";
  outputEl.hidden = true;

  try {
    const res = await fetch("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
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
      headers: { "Content-Type": "application/json" },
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
