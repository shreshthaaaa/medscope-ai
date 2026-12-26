const historyRoot = document.getElementById("history-list");

function escapeHistory(value) {
  return String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

async function loadHistory() {
  historyRoot.innerHTML = '<div class="loading-card"><span class="spinner"></span> Loading saved sessions…</div>';
  try {
    const response = await fetch("/api/research/history");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not load research history.");
    if (!data.sessions.length) {
      historyRoot.innerHTML = '<div class="history-empty"><h2>No saved research yet</h2><p>Start a literature search to keep its records in your local research history.</p><a class="button button-primary" href="/research">Start research <span>→</span></a></div>';
      return;
    }
    historyRoot.innerHTML = data.sessions.map((session) => {
      const date = new Date(session.created_at).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
      return `<article class="history-card"><div class="history-icon">⌕</div><div class="history-info"><h2>${escapeHistory(session.question)}</h2><p>${escapeHistory(date)} · ${session.paper_count} publications${session.report ? " · Evidence brief generated" : ""}</p></div><div class="history-actions"><a class="button button-outline" href="/research?session=${encodeURIComponent(session.id)}">Open research</a>${session.report ? `<a class="button button-outline" href="/api/research/report/${encodeURIComponent(session.id)}/pdf">PDF</a>` : ""}<button class="button button-outline" data-delete="${escapeHistory(session.id)}" aria-label="Delete research session">Delete</button></div></article>`;
    }).join("");
    historyRoot.querySelectorAll("[data-delete]").forEach((button) => {
      button.addEventListener("click", async () => {
        if (!window.confirm("Delete this saved research session?")) return;
        button.disabled = true;
        try {
          const response = await fetch(`/api/research/history/${encodeURIComponent(button.dataset.delete)}`, { method: "DELETE" });
          const result = await response.json();
          if (!response.ok) throw new Error(result.detail || "Could not delete the session.");
          loadHistory();
        } catch (error) {
          button.disabled = false;
          window.alert(error.message);
        }
      });
    });
  } catch (error) {
    historyRoot.innerHTML = `<div class="history-empty"><h2>History is unavailable</h2><p>${escapeHistory(error.message)}</p></div>`;
  }
}

loadHistory();
