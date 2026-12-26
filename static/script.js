/* ═══════════════════════════════════════════════════
   WeatherLens — script.js
═══════════════════════════════════════════════════ */

let chartInst     = null;
let aqiInst       = null;
let debounceTimer = null;
let activeIndex   = -1;
let currentResults = [];

/* ── Loader ─────────────────────────────────────── */
function showLoader() { document.getElementById("loader").style.display = "flex"; }
function hideLoader() { document.getElementById("loader").style.display = "none"; }

/* ── Toast ──────────────────────────────────────── */
function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = "⚠ " + msg;
  t.classList.add("show");
  clearTimeout(t._tid);
  t._tid = setTimeout(() => t.classList.remove("show"), 3600);
}

/* ── Theme ──────────────────────────────────────── */
const THEMES = {
  "Clear Sky":        ["#f97316","#b45309"],
  "Mainly Clear":     ["#fb923c","#c2410c"],
  "Partly Cloudy":    ["#3b82f6","#1e40af"],
  "Overcast":         ["#475569","#1e293b"],
  "Foggy":            ["#64748b","#334155"],
  "Rime Fog":         ["#64748b","#334155"],
  "Light Drizzle":    ["#0ea5e9","#0369a1"],
  "Moderate Drizzle": ["#0284c7","#075985"],
  "Dense Drizzle":    ["#0369a1","#0c4a6e"],
  "Slight Rain":      ["#2563eb","#1d4ed8"],
  "Moderate Rain":    ["#1d4ed8","#1e3a8a"],
  "Heavy Rain":       ["#1e40af","#1e3a8a"],
  "Slight Snow":      ["#60a5fa","#3b82f6"],
  "Moderate Snow":    ["#93c5fd","#60a5fa"],
  "Heavy Snow":       ["#bfdbfe","#93c5fd"],
  "Thunderstorm":     ["#7c3aed","#4c1d95"],
  "Mixed Conditions": ["#0891b2","#0e7490"],
};

function setTheme(condition) {
  const [a, b] = THEMES[condition] || ["#1a6fcf","#0d3d7a"];
  document.getElementById("hero").style.background =
    `linear-gradient(160deg, ${a}, ${b})`;
}

/* ── Country flags ──────────────────────────────── */
const FLAGS = {
  "India":"🇮🇳","Germany":"🇩🇪","United States":"🇺🇸",
  "United Kingdom":"🇬🇧","France":"🇫🇷","Japan":"🇯🇵",
  "China":"🇨🇳","Brazil":"🇧🇷","Australia":"🇦🇺",
  "Canada":"🇨🇦","Russia":"🇷🇺","Italy":"🇮🇹",
  "Spain":"🇪🇸","Mexico":"🇲🇽","Pakistan":"🇵🇰",
  "Bangladesh":"🇧🇩","Indonesia":"🇮🇩","Nigeria":"🇳🇬",
  "Argentina":"🇦🇷","South Africa":"🇿🇦","Netherlands":"🇳🇱",
  "Sweden":"🇸🇪","Norway":"🇳🇴","Denmark":"🇩🇰",
  "Finland":"🇫🇮","Poland":"🇵🇱","Ukraine":"🇺🇦",
  "Turkey":"🇹🇷","Saudi Arabia":"🇸🇦","UAE":"🇦🇪",
  "Thailand":"🇹🇭","Vietnam":"🇻🇳","Malaysia":"🇲🇾",
  "Singapore":"🇸🇬","Philippines":"🇵🇭","South Korea":"🇰🇷",
  "Nepal":"🇳🇵","Sri Lanka":"🇱🇰","Egypt":"🇪🇬",
  "Kenya":"🇰🇪","Ethiopia":"🇪🇹","Ghana":"🇬🇭",
  "New Zealand":"🇳🇿","Portugal":"🇵🇹","Greece":"🇬🇷",
  "Switzerland":"🇨🇭","Austria":"🇦🇹","Belgium":"🇧🇪",
  "Czech Republic":"🇨🇿","Romania":"🇷🇴","Hungary":"🇭🇺",
  "Iran":"🇮🇷","Iraq":"🇮🇶","Afghanistan":"🇦🇫",
  "Myanmar":"🇲🇲","Cambodia":"🇰🇭","Laos":"🇱🇦",
  "Morocco":"🇲🇦","Algeria":"🇩🇿","Tunisia":"🇹🇳",
  "Colombia":"🇨🇴","Chile":"🇨🇱","Peru":"🇵🇪",
  "Venezuela":"🇻🇪","Ecuador":"🇪🇨","Bolivia":"🇧🇴",
};
function flag(country) { return FLAGS[country] || "📍"; }

/* ── Highlight matched text ─────────────────────── */
function highlight(text, query) {
  if (!query || !text) return text;
  const safe = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return text.replace(new RegExp(`(${safe})`, "gi"), "<mark>$1</mark>");
}

/* ── Dropdown elements ──────────────────────────── */
const dd     = () => document.getElementById("dropdown");
const search = () => document.getElementById("search");

function showDD() { dd().classList.remove("hidden"); }
function hideDD() { dd().classList.add("hidden"); activeIndex = -1; }

/* ── Render dropdown list ───────────────────────── */
function renderDropdown(locations, query) {
  const el = dd();
  currentResults = locations;
  activeIndex = -1;

  if (!locations || locations.length === 0) {
    el.innerHTML = `<div class="dd-empty">No results for "${query}"</div>`;
    showDD();
    return;
  }

  el.innerHTML = locations.map((loc, i) => `
    <div class="dd-item" data-index="${i}">
      <div class="dd-flag">${flag(loc.country)}</div>
      <div class="dd-info">
        <div class="dd-name">${highlight(loc.name, query)}</div>
        <div class="dd-sub">${loc.sub || "—"}</div>
      </div>
    </div>
  `).join("");

  el.querySelectorAll(".dd-item").forEach(item => {
    item.addEventListener("mousedown", e => {
      e.preventDefault(); // keep input focused until we're done
      selectLocation(parseInt(item.dataset.index));
    });
  });

  showDD();
}

/* ── Keyboard active state ──────────────────────── */
function setActive(index) {
  const items = dd().querySelectorAll(".dd-item");
  items.forEach(el => el.classList.remove("active"));
  if (index >= 0 && index < items.length) {
    items[index].classList.add("active");
    items[index].scrollIntoView({ block: "nearest" });
  }
  activeIndex = index;
}

/* ── Select a location from dropdown ───────────── */
function selectLocation(index) {
  const loc = currentResults[index];
  if (!loc) return;
  search().value = loc.name;
  hideDD();
  fetchWeather(loc.lat, loc.lon, loc.name, loc.state, loc.country);
}

/* ── Live search — single fetch, no double call ─── */
async function liveSearch(query) {
  if (query.length < 2) { hideDD(); return; }

  // Show "Searching…" immediately
  dd().innerHTML = `<div class="dd-loading">Searching…</div>`;
  showDD();

  try {
    const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);

    if (res.status === 404) {
      renderDropdown([], query);
      return;
    }
    if (!res.ok) {
      hideDD();
      showToast("Search failed. Please try again.");
      return;
    }

    const json = await res.json();        // ← parse ONCE, no second fetch
    renderDropdown(json.locations || [], query);

  } catch (e) {
    console.error("liveSearch error:", e);
    hideDD();
    showToast("Network error.");
  }
}

/* ── Input: debounce 320 ms ─────────────────────── */
search().addEventListener("input", function () {
  const q = this.value.trim();
  clearTimeout(debounceTimer);
  if (q.length < 2) { hideDD(); return; }
  debounceTimer = setTimeout(() => liveSearch(q), 320);
});

/* ── Keyboard navigation ────────────────────────── */
search().addEventListener("keydown", function (e) {
  const items = dd().querySelectorAll(".dd-item");
  const count = items.length;

  if (e.key === "ArrowDown") {
    e.preventDefault();
    setActive(Math.min(activeIndex + 1, count - 1));
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    setActive(Math.max(activeIndex - 1, 0));
  } else if (e.key === "Enter") {
    e.preventDefault();
    if (activeIndex >= 0) {
      selectLocation(activeIndex);
    } else if (currentResults.length === 1) {
      selectLocation(0);
    } else if (currentResults.length > 1) {
      // auto-pick first if Enter pressed with no arrow selection
      selectLocation(0);
    }
  } else if (e.key === "Escape") {
    hideDD();
    this.blur();
  }
});

/* ── Close on outside click ─────────────────────── */
document.addEventListener("click", function (e) {
  if (!document.getElementById("search-wrap").contains(e.target)) {
    hideDD();
  }
});

/* ── Re-show dropdown on re-focus ───────────────── */
search().addEventListener("focus", function () {
  if (this.value.trim().length >= 2 && currentResults.length > 0) {
    showDD();
  }
});

/* ══════════════════════════════════════════════════
   WEATHER FETCH
══════════════════════════════════════════════════ */
async function fetchWeather(lat, lon, city, state, country) {
  showLoader();
  try {
    const params = new URLSearchParams({
      lat:     lat,
      lon:     lon,
      city:    city    || "",
      state:   state   || "",
      country: country || "",
    });
    const res = await fetch(`/api/weather?${params}`);
    if (!res.ok) {
      const errText = await res.text();
      console.error("Weather API error:", res.status, errText);
      showToast(`Error ${res.status} — check terminal for details.`);
      return;
    }

    const data = await res.json();
    console.log("Weather data received:", data);
    renderWeather(data);
  } catch (e) {
    console.error("fetchWeather error:", e);
    showToast("Network error. Check your connection.");
  } finally {
    hideLoader();
  }
}

/* ══════════════════════════════════════════════════
   RENDER WEATHER DATA
══════════════════════════════════════════════════ */
function renderWeather(d) {
  const c = d.current;

  /* Left panel */
  setTheme(c.condition);
  document.getElementById("city-name").textContent = c.city;
  document.getElementById("city-sub").textContent  = [c.state, c.country].filter(Boolean).join(", ");
  document.getElementById("main-temp").textContent = Math.round(c.temperature) + "°";
  document.getElementById("feels").textContent     = "Feels like " + Math.round(c.feels_like) + "°C";
  document.getElementById("w-icon").textContent    = c.icon;
  document.getElementById("condition").textContent = c.condition;
  document.getElementById("sunrise").textContent   = c.sunrise;
  document.getElementById("sunset").textContent    = c.sunset;

  /* Metrics */
  document.getElementById("m-hum").textContent  = c.humidity + "%";
  document.getElementById("m-wind").textContent = Math.round(c.wind) + " km/h";
  document.getElementById("m-vis").textContent  = c.visibility + " km";
  document.getElementById("m-pres").textContent = Math.round(c.pressure) + " hPa";
  document.getElementById("m-uv").textContent   = uvText(c.uv);
  document.getElementById("m-rain").textContent = c.precip + " mm";

  /* AQI */
  document.getElementById("aqi-num").textContent = c.aqi;
  buildAqiRing(c.aqi);

  /* Forecast strip */
  const strip = document.getElementById("forecast");
  strip.innerHTML = "";
  d.forecast.forEach((day, i) => {
    const card = document.createElement("div");
    card.className = "fc-card";
    card.innerHTML = `
      <div class="fc-day">${day.day}</div>
      <div class="fc-date">${day.date}</div>
      <div class="fc-ico">${day.icon}</div>
      <div class="fc-temps">
        <span class="fc-max">${Math.round(day.temp_max)}°</span>
        <span class="fc-min">${Math.round(day.temp_min)}°</span>
      </div>
      <div class="fc-cond">${day.cond}</div>
    `;
    animate(card, i * 0.07);
    strip.appendChild(card);
  });

  /* Chart */
  buildChart(d.chart_data.days, d.chart_data.temps_max, d.chart_data.temps_min);
}

/* ══════════════════════════════════════════════════
   CHART
══════════════════════════════════════════════════ */
function buildChart(days, maxT, minT) {
  const ctx = document.getElementById("chart").getContext("2d");
  if (chartInst) { chartInst.destroy(); chartInst = null; }

  chartInst = new Chart(ctx, {
    type: "line",
    data: {
      labels: days,
      datasets: [
        {
          label: "Max °C",
          data: maxT,
          borderColor: "#ff6b35",
          backgroundColor: "rgba(255,107,53,0.10)",
          borderWidth: 2.5,
          pointBackgroundColor: "#ff6b35",
          pointRadius: 5, pointHoverRadius: 7,
          tension: 0.4, fill: true,
        },
        {
          label: "Min °C",
          data: minT,
          borderColor: "#38bdf8",
          backgroundColor: "rgba(56,189,248,0.05)",
          borderWidth: 2.5,
          pointBackgroundColor: "#38bdf8",
          pointRadius: 5, pointHoverRadius: 7,
          tension: 0.4, fill: false,
        },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          display: true,
          labels: { color: "#5a7299", boxWidth: 10, font: { size: 11, family: "Outfit" } },
        },
        tooltip: {
          backgroundColor: "#0c1220",
          borderColor: "#1a2744", borderWidth: 1,
          titleColor: "#e8f0fe", bodyColor: "#5a7299",
          padding: 12, cornerRadius: 10,
          callbacks: { label: c => `  ${c.dataset.label}: ${c.parsed.y}°C` },
        },
      },
      scales: {
        x: {
          grid: { color: "rgba(26,39,68,0.7)", drawBorder: false },
          ticks: { color: "#3d5470", font: { size: 11 } },
        },
        y: {
          grid: { color: "rgba(26,39,68,0.5)", drawBorder: false },
          ticks: { color: "#3d5470", font: { size: 11 }, callback: v => v + "°" },
        },
      },
    },
  });
}

/* ══════════════════════════════════════════════════
   AQI RING
══════════════════════════════════════════════════ */
function buildAqiRing(aqi) {
  const ctx = document.getElementById("aqi-ring").getContext("2d");
  if (aqiInst) { aqiInst.destroy(); aqiInst = null; }

  const color =
    aqi <= 50  ? "#22c55e" :
    aqi <= 100 ? "#eab308" :
    aqi <= 150 ? "#f97316" : "#ef4444";

  aqiInst = new Chart(ctx, {
    type: "doughnut",
    data: {
      datasets: [{
        data: [Math.min(aqi / 200, 1), 1 - Math.min(aqi / 200, 1)],
        backgroundColor: [color, "rgba(26,39,68,0.55)"],
        borderWidth: 0, circumference: 270, rotation: 225,
      }],
    },
    options: {
      responsive: false, cutout: "76%",
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
    },
  });

  const badge = document.getElementById("aqi-badge");
  const INFO = [
    { label:"Good",      bg:"rgba(34,197,94,0.15)",  color:"#22c55e" },
    { label:"Moderate",  bg:"rgba(234,179,8,0.15)",  color:"#eab308" },
    { label:"Unhealthy", bg:"rgba(249,115,22,0.15)", color:"#f97316" },
    { label:"Poor",      bg:"rgba(239,68,68,0.15)",  color:"#ef4444" },
  ];
  const idx = aqi <= 50 ? 0 : aqi <= 100 ? 1 : aqi <= 150 ? 2 : 3;
  badge.textContent      = INFO[idx].label;
  badge.style.background = INFO[idx].bg;
  badge.style.color      = INFO[idx].color;
}

/* ── UV text ────────────────────────────────────── */
function uvText(v) {
  const n = parseFloat(v);
  if (n <= 2)  return v + " Low";
  if (n <= 5)  return v + " Moderate";
  if (n <= 7)  return v + " High";
  if (n <= 10) return v + " V.High";
  return v + " Extreme";
}

/* ── Animate card ───────────────────────────────── */
function animate(el, delay = 0) {
  el.style.opacity = "0";
  el.style.animationDelay = delay + "s";
  el.classList.remove("fadein");
  void el.offsetWidth;
  el.classList.add("fadein");
}