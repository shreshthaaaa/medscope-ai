const params = new URLSearchParams(window.location.search);
const sessionId = params.get("session");
const resultsSection = document.getElementById("research-results");
const emptyState = document.getElementById("empty-state");
const listEl = document.getElementById("paper-list");
const analysisPanel = document.getElementById("analysis-panel");
let currentSession = null;
let selectedPapers = new Set();

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function showPanel(title, html) {
  analysisPanel.classList.remove("hidden");
  analysisPanel.innerHTML = `<h3>${escapeHtml(title)}</h3>${html}`;
  analysisPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function postJson(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.detail || "The request could not be completed.");
  return result;
}

function renderStrategy(strategy) {
  const chips = (strategy.queries || []).map((query) =>
    `<span class="query-chip">${escapeHtml(query)}</span>`).join("");
  document.getElementById("strategy-card").innerHTML = `
    <div class="strategy-title"><h3>Search strategy</h3><span>${escapeHtml(strategy.agent || "Query planner")}</span></div>
    <p><b>Focus:</b> ${escapeHtml(strategy.focus || strategy.question)}</p>
    <p><b>Search terms:</b> ${escapeHtml((strategy.keywords || []).join(", ") || "No distinct terms derived")}</p>
    <p><b>PubMed query:</b> ${escapeHtml(strategy.pubmed_query)}</p>
    <div class="query-chips">${chips}</div>
    <p>${escapeHtml(strategy.note || "")}</p>`;
}

function renderPapers(papers) {
  selectedPapers = new Set();
  document.getElementById("selection-count").textContent = "(0)";
  const compareButton = document.getElementById("compare-button");
  const validateButton = document.getElementById("validate-button");
  compareButton.disabled = true;
  validateButton.disabled = true;
  document.getElementById("results-caption").textContent =
    `${papers.length} unique publications · ordered by BM25 keyword relevance`;
  if (!papers.length) {
    listEl.innerHTML = '<div class="empty-state"><div class="empty-icon">⌕</div><h2>No records found</h2><p>Try a broader question or use different keywords.</p></div>';
    return;
  }
  listEl.innerHTML = papers.map((paper, index) => {
    const sourceClass = paper.source === "Europe PMC" ? "europe" : "";
    const url = paper.url ? escapeHtml(paper.url) : "#";
    const abstract = paper.abstract || "Abstract not available in the indexed record.";
    const authors = (paper.authors || []).slice(0, 5).join(", ") || "Authors not reported";
    const date = paper.publication_date || "Publication date not reported";
    const identifier = paper.doi ? `DOI: ${paper.doi}` : paper.pmid ? `PMID: ${paper.pmid}` : "Identifier not reported";
    return `<article class="paper-card">
      <div class="paper-meta"><span class="source-pill ${sourceClass}">${escapeHtml(paper.source)}</span><span>${escapeHtml(date)}</span><span class="relevance">BM25 ${Number(paper.relevance_score || 0).toFixed(2)}</span></div>
      <h3 class="paper-title">${paper.url ? `<a href="${url}" target="_blank" rel="noopener noreferrer">${escapeHtml(paper.title)}</a>` : escapeHtml(paper.title)}</h3>
      <p class="paper-authors">${escapeHtml(authors)} · ${escapeHtml(paper.journal || "Journal not reported")} · ${escapeHtml(identifier)}</p>
      <p class="paper-abstract">${escapeHtml(abstract)}</p>
      <div class="paper-actions"><label class="paper-select"><input type="checkbox" data-index="${index}"> Select for comparison</label>${paper.url ? `<a href="${url}" target="_blank" rel="noopener noreferrer">Open publication ↗</a>` : "<span>No source link</span>"}</div>
    </article>`;
  }).join("");

  listEl.querySelectorAll('input[type="checkbox"]').forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      const index = Number(checkbox.dataset.index);
      if (checkbox.checked) selectedPapers.add(index);
      else selectedPapers.delete(index);
      document.getElementById("selection-count").textContent = `(${selectedPapers.size})`;
      compareButton.disabled = selectedPapers.size < 2;
      validateButton.disabled = selectedPapers.size < 2;
    });
  });
}

function renderStats(data) {
  const stats = [
    ["Papers retrieved", data.papers.length, "Unique records after deduplication"],
    ["Relevant matches", data.relevant_count, "BM25 score above zero"],
    ["Abstracts available", data.papers.filter((paper) => paper.abstract).length, "Indexed records with an abstract"],
    ["Topic leads", data.charts.topics.length, "Frequent terms from these records"],
  ];
  document.getElementById("research-stats").innerHTML = stats.map(([label, value, note]) =>
    `<article class="stat-card"><div class="stat-label">${escapeHtml(label)}</div><div class="stat-value">${escapeHtml(value)}</div><div class="stat-foot">${escapeHtml(note)}</div></article>`
  ).join("");
}

async function loadSession() {
  if (!sessionId) return;
  emptyState.innerHTML = '<div class="loading-card"><span class="spinner"></span> Loading research session…</div>';
  try {
    const response = await fetch(`/api/research/session/${encodeURIComponent(sessionId)}`);
    const session = await response.json();
    if (!response.ok) throw new Error(session.detail || "Research session not found.");
    currentSession = session;
    const words = session.question.split(/\s+/).filter((word) => word.length > 2);
    renderStrategy(session.strategy || {
      question: session.question,
      focus: session.question,
      keywords: [...new Set(words)].slice(0, 12),
      queries: [session.question],
      pubmed_query: session.question,
      agent: "Lexical question planner",
      note: "Strategy is derived from the query wording; review the source records before drawing conclusions.",
    });
    const data = {
      papers: session.papers,
      relevant_count: session.papers.filter((paper) => paper.relevance_score > 0).length,
      charts: { topics: [] },
    };
    renderStats(data);
    renderPapers(session.papers);
    resultsSection.classList.remove("hidden");
    emptyState.classList.add("hidden");
    document.getElementById("research-question").value = session.question;
    window.scrollTo({ top: document.getElementById("research-results").offsetTop - 25, behavior: "smooth" });
  } catch (error) {
    emptyState.classList.remove("hidden");
    emptyState.innerHTML = `<div class="empty-icon">!</div><h2>Could not load this session</h2><p>${escapeHtml(error.message)}</p><a class="button button-primary" href="/research">Start another search</a>`;
  }
}

document.getElementById("extract-button").addEventListener("click", async () => {
  try {
    const result = await postJson("/api/research/extract", { papers: currentSession.papers });
    const cards = result.extractions.map((item) => `
      <li><b>${escapeHtml(item.paper.title)}</b><br>
      Objective: ${escapeHtml(item.objective)}<br>
      Methods/design: ${escapeHtml(item.methodology)} / ${escapeHtml(item.study_design)}<br>
      Sample size: ${escapeHtml(item.sample_size)} · Population: ${escapeHtml(item.population)}<br>
      Findings: ${escapeHtml(item.main_findings)}<br>
      Limitations: ${escapeHtml(item.limitations)}</li>`).join("");
    showPanel("Abstract-level evidence extraction", `<p>Extracted only from indexed abstracts. “Not reported” means the available abstract did not state the field.</p><ul>${cards}</ul>`);
  } catch (error) {
    showPanel("Evidence extraction failed", `<p>${escapeHtml(error.message)}</p>`);
  }
});

document.getElementById("gaps-button").addEventListener("click", async () => {
  try {
    const result = await postJson("/api/research/gaps", { papers: currentSession.papers });
    const items = result.candidate_topics.map((item) =>
      `<li><b>${escapeHtml(item.topic)}</b> — occurs in ${item.paper_count} retrieved record</li>`).join("");
    showPanel("Potential search leads", `<p>${escapeHtml(result.explanation)}</p><ul>${items || "<li>No single-record terms found in the current result set.</li>"}</ul><p>${escapeHtml(result.method)} ${escapeHtml(result.warning)}</p>`);
  } catch (error) {
    showPanel("Topic exploration failed", `<p>${escapeHtml(error.message)}</p>`);
  }
});

document.getElementById("compare-button").addEventListener("click", async () => {
  const papers = [...selectedPapers].map((index) => currentSession.papers[index]);
  try {
    const result = await postJson("/api/research/compare", { papers });
    const pairs = result.pairs.map((pair) =>
      `<li><b>${escapeHtml(pair.left_title)}</b> ↔ <b>${escapeHtml(pair.right_title)}</b><br>Lexical overlap: ${Math.round(pair.lexical_similarity * 100)}% · Shared terms: ${escapeHtml(pair.shared_terms.join(", ") || "None")}</li>`).join("");
    showPanel("Study comparison", `<p>${escapeHtml(result.comparison_method)}. This does not evaluate whether study conclusions agree.</p><ul>${pairs}</ul><p>${escapeHtml(result.caution)}</p>`);
  } catch (error) {
    showPanel("Study comparison failed", `<p>${escapeHtml(error.message)}</p>`);
  }
});

document.getElementById("validate-button").addEventListener("click", async () => {
  const [premisePaper, hypothesisPaper] = [...selectedPapers]
    .map((index) => currentSession.papers[index]);
  if (!premisePaper.abstract || !hypothesisPaper.abstract) {
    showPanel("NLI validation unavailable", "<p>Both selected records need indexed abstracts before their text can be compared.</p>");
    return;
  }
  try {
    const result = await postJson("/api/research/validate", {
      premise: premisePaper.abstract,
      hypothesis: hypothesisPaper.abstract,
    });
    const probabilities = Object.entries(result.probabilities)
      .map(([label, probability]) => `<li>${escapeHtml(label)}: ${(probability * 100).toFixed(1)}%</li>`).join("");
    showPanel("Optional local NLI result", `<p>Predicted class: <b>${escapeHtml(result.label)}</b></p><ul>${probabilities}</ul><p>${escapeHtml(result.caution)}</p>`);
  } catch (error) {
    showPanel("NLI model unavailable", `<p>${escapeHtml(error.message)}</p>`);
  }
});

document.getElementById("report-button").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  button.textContent = "Preparing brief…";
  try {
    const result = await postJson("/api/research/report", { session_id: currentSession.id });
    showPanel("Citation-linked evidence brief", `<p>${result.paper_count} source records · Markdown brief with publication links</p><pre class="report-content">${escapeHtml(result.report)}</pre><a class="button button-primary" href="/api/research/report/${encodeURIComponent(currentSession.id)}/pdf">Download PDF <span>↓</span></a>`);
  } catch (error) {
    showPanel("Report generation failed", `<p>${escapeHtml(error.message)}</p>`);
  } finally {
    button.disabled = false;
    button.textContent = "Generate evidence brief";
  }
});

if (sessionId) loadSession();
