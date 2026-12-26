const menuToggle = document.querySelector(".menu-toggle");
const primaryNav = document.getElementById("primary-nav");

if (menuToggle && primaryNav) {
  menuToggle.addEventListener("click", () => {
    const expanded = menuToggle.getAttribute("aria-expanded") === "true";
    menuToggle.setAttribute("aria-expanded", String(!expanded));
    menuToggle.setAttribute("aria-label", expanded ? "Open navigation" : "Close navigation");
    primaryNav.classList.toggle("is-open", !expanded);
  });

  primaryNav.addEventListener("click", (event) => {
    if (event.target.closest("a")) {
      primaryNav.classList.remove("is-open");
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-label", "Open navigation");
    }
  });
}

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function safeSourceUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : "";
  } catch {
    return "";
  }
}

async function loadInsightPapers() {
  const paperList = document.getElementById("insight-papers");
  const message = document.getElementById("insight-message");
  if (!paperList || !message) return;

  try {
    const response = await fetch("/api/research/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: "clinical research", limit: 6 }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Publication indexes could not be reached.");
    const papers = result.papers || [];
    if (!papers.length) {
      message.textContent = "No publication records were returned for this search. Try a focused literature search.";
      return;
    }

    message.textContent = `${papers.length} records returned from the live search.`;
    paperList.innerHTML = papers.map((paper) => {
      const title = escapeHtml(paper.title || "Title not reported");
      const sourceUrl = escapeHtml(safeSourceUrl(paper.url));
      const authors = (paper.authors || []).slice(0, 4).join(", ") || "Authors not reported";
      const date = paper.publication_date || "Publication date not reported";
      const abstract = paper.abstract || "Abstract not available in the indexed record.";
      const source = paper.source || "Scientific index";
      return `<article class="insight-paper">
        <h3>${sourceUrl ? `<a href="${sourceUrl}" target="_blank" rel="noopener noreferrer">${title}</a>` : title}</h3>
        <p>${escapeHtml(abstract)}</p>
        <div class="insight-paper-meta">${escapeHtml(authors)} · ${escapeHtml(date)} · ${escapeHtml(source)}</div>
        ${sourceUrl ? `<a class="insight-paper-link" href="${sourceUrl}" target="_blank" rel="noopener noreferrer">Open source ↗</a>` : ""}
      </article>`;
    }).join("");
  } catch (error) {
    message.textContent = error.message || "Publication records are temporarily unavailable.";
    message.classList.add("error");
  }
}

const contactForm = document.getElementById("contact-form");
if (contactForm) {
  contactForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const feedback = document.getElementById("contact-feedback");
    const button = contactForm.querySelector('button[type="submit"]');
    const formData = new FormData(contactForm);
    const payload = Object.fromEntries(formData.entries());

    feedback.textContent = "Submitting your request…";
    feedback.classList.remove("error");
    button.disabled = true;
    try {
      const response = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Your request could not be submitted.");
      feedback.textContent = result.message;
      contactForm.reset();
    } catch (error) {
      feedback.textContent = error.message || "Unable to submit the request. Please try again.";
      feedback.classList.add("error");
    } finally {
      button.disabled = false;
    }
  });
}

loadInsightPapers();
