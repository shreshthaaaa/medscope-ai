const sessionKey = "mediscope-last-session";
const dashboardSessionId = new URLSearchParams(window.location.search).get("session") || localStorage.getItem(sessionKey);
const chartInstances = [];

function statCard(label, value, note) {
  return `<article class="stat-card"><div class="stat-label">${label}</div><div class="stat-value">${value}</div><div class="stat-foot">${note}</div></article>`;
}

function drawCharts(session) {
  if (!window.Chart) return;
  const papers = session.papers || [];
  const years = {};
  const terms = {};
  const sources = {};
  papers.forEach((paper) => {
    const year = String(paper.publication_date || "").slice(0, 4);
    if (/^\d{4}$/.test(year)) years[year] = (years[year] || 0) + 1;
    if (paper.source) sources[paper.source] = (sources[paper.source] || 0) + 1;
    const tokens = new Set(`${paper.title || ""} ${paper.abstract || ""}`.toLowerCase().match(/[a-z0-9]{4,}/g) || []);
    tokens.forEach((token) => { terms[token] = (terms[token] || 0) + 1; });
  });
  const sortedYears = Object.entries(years).sort(([a], [b]) => a.localeCompare(b));
  const topTerms = Object.entries(terms).sort((a, b) => b[1] - a[1]).slice(0, 8);
  const shared = {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { display: false }, ticks: { color: "#8190a3", font: { size: 10 } } },
      y: { beginAtZero: true, grid: { color: "#edf1f5" }, ticks: { color: "#8190a3", precision: 0, font: { size: 9 } } },
    },
  };
  chartInstances.push(new Chart(document.getElementById("timeline-chart"), {
    type: "line",
    data: { labels: sortedYears.map(([year]) => year), datasets: [{ data: sortedYears.map(([, count]) => count), borderColor: "#3682d2", backgroundColor: "#3682d21a", fill: true, tension: .35, pointRadius: 3 }] },
    options: shared,
  }));
  chartInstances.push(new Chart(document.getElementById("topic-chart"), {
    type: "bar",
    data: { labels: topTerms.map(([term]) => term), datasets: [{ data: topTerms.map(([, count]) => count), backgroundColor: "#64a4df", borderRadius: 5 }] },
    options: { ...shared, indexAxis: "y", scales: { x: shared.scales.y, y: { ...shared.scales.x, grid: { display: false } } } },
  }));

  document.getElementById("source-status").innerHTML = Object.entries(sources).map(([source, count]) =>
    `<div class="source-status-row"><span>${source}</span><b>${count} record${count === 1 ? "" : "s"} returned</b></div>`).join("") || '<p class="dashboard-note">No source records in this session.</p>';
  const withAbstract = papers.filter((paper) => paper.abstract).length;
  const percent = papers.length ? Math.round((withAbstract / papers.length) * 100) : 0;
  document.getElementById("coverage-content").innerHTML = `
    <div class="coverage-stat"><strong>${withAbstract}</strong><span>records with abstracts</span></div>
    <div class="coverage-stat"><strong>${papers.length - withAbstract}</strong><span>metadata-only records</span></div>
    <div class="coverage-bar"><span style="width:${percent}%"></span></div>`;
}

async function loadDashboard() {
  const stats = document.getElementById("dashboard-stats");
  if (!dashboardSessionId) {
    stats.innerHTML = statCard("Papers retrieved", "—", "Start a search to populate metrics") +
      statCard("Relevant records", "—", "BM25 keyword ranking") +
      statCard("Contradictions", "Not assessed", "NLI model not enabled") +
      statCard("Topic signals", "—", "Based on retrieved records");
    document.getElementById("coverage-content").innerHTML = '<p class="dashboard-note">Start a search to view abstract coverage.</p>';
    document.getElementById("source-status").innerHTML = '<p class="dashboard-note">No active research session.</p>';
    return;
  }
  try {
    const response = await fetch(`/api/research/session/${encodeURIComponent(dashboardSessionId)}`);
    const session = await response.json();
    if (!response.ok) throw new Error(session.detail || "Could not load saved research.");
    const papers = session.papers || [];
    const relevant = papers.filter((paper) => Number(paper.relevance_score || 0) > 0).length;
    const abstracts = papers.filter((paper) => paper.abstract).length;
    document.getElementById("dashboard-question").textContent = session.question;
    stats.innerHTML = statCard("Papers retrieved", papers.length, "Unique indexed records") +
      statCard("Relevant records", relevant, "BM25 score above zero") +
      statCard("Abstracts available", abstracts, "Indexed abstract text available") +
      statCard("Contradictions", "Not assessed", "NLI model not enabled");
    drawCharts(session);
  } catch (error) {
    stats.innerHTML = `<article class="stat-card"><div class="stat-label">Dashboard unavailable</div><div class="stat-foot">${String(error.message)}</div></article>`;
  }
}

loadDashboard();
