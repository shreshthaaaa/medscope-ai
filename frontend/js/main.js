const researchForm = document.getElementById("research-form");

if (researchForm) {
  const questionParam = new URLSearchParams(window.location.search).get("question");
  const questionInput = document.getElementById("research-question");
  if (questionParam && questionInput) questionInput.value = questionParam;

  researchForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const question = document.getElementById("research-question").value.trim();
    const limit = Number(document.getElementById("result-limit").value);
    const message = document.getElementById("form-message");
    const button = researchForm.querySelector('button[type="submit"]');

    if (question.length < 8) {
      message.textContent = "Please enter a research question with at least 8 characters.";
      return;
    }

    message.textContent = "Searching PubMed and Europe PMC…";
    button.disabled = true;
    button.dataset.originalText = button.innerHTML;
    button.textContent = "Searching literature…";
    try {
      const response = await fetch("/api/research/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, limit }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Search failed. Please try again.");
      localStorage.setItem("mediscope-last-session", data.session_id);
      window.location.href = `/research?session=${encodeURIComponent(data.session_id)}`;
    } catch (error) {
      message.textContent = error.message || "Unable to connect. Check the server and try again.";
      button.disabled = false;
      button.innerHTML = button.dataset.originalText;
    }
  });
}
