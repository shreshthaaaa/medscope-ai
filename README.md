# EvidenceLens (MEDSCOPE AI)

EvidenceLens is a citation-first biomedical literature search and evidence-mapping web application. It retrieves real indexed publication records from PubMed and Europe PMC, ranks the returned set with BM25, and stores research sessions in SQLite.

> **Live Demo:** https://medscope-ai-xn1j.onrender.com/
>
> This is a research and learning aid, not medical advice or a clinical decision system. Abstract-level extraction is incomplete by design. Verify source publications and appraise methods independently.

## Run locally

From the project directory, use the existing virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000` (or the live site at https://medscope-ai-xn1j.onrender.com/). The public website includes **Home**, **Research**, **Workspace**, **History**, **Extraction Audit**, **About**, **Platform**, **Solutions**, **Research Insights**, and **Contact** pages. Interactive API documentation is at `/docs`; `/api/health` reports service status.

You can also install dependencies without activating the environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

No API key is required for basic PubMed or Europe PMC search. Set `PUBMED_EMAIL` and optionally `PUBMED_API_KEY` in `.env` for NCBI identification and higher rate limits. Restart the server after changing environment variables.

## Deploy on Render

The included `render.yaml` configures a single Render web service for the FastAPI app and its frontend (`frontend/`).

1. Push your updates to the `main` branch on GitHub (`https://github.com/shreshthaaaa/medscope-ai`).
2. In Render, choose **New + → Blueprint**, connect the repository, and apply `render.yaml` (or trigger **Manual Deploy → Deploy latest commit** on the existing `medscope-ai` service).
3. Wait for the `/api/health` health check to pass, then open https://medscope-ai-xn1j.onrender.com/.

The app does not require API keys for basic PubMed or Europe PMC search. Optional `PUBMED_EMAIL` and `PUBMED_API_KEY` values can be added as Render environment variables. The free Render service uses ephemeral storage: saved research and contact requests in SQLite can be lost when the service restarts or redeploys. Anonymous research history is isolated by a secure browser cookie, not an account; clearing that cookie loses access to that browser's saved history. Do not enter confidential or identifiable patient information.

## Included workflow

- Search questions are turned into a transparent lexical strategy and sent to both PubMed and Europe PMC.
- Retrieved records are deduplicated and ranked using a dependency-free BM25 implementation.
- Results show publisher/index source links, available abstracts, metadata, and BM25 scores.
- Abstract extraction returns explicit `Not reported` values rather than filling gaps with guesses.
- Study comparison reports title/abstract term overlap only; it is not a semantic similarity or contradiction model.
- Topic leads are based on term counts in the current result set; they are not claims about the full literature.
- Evidence briefs cite and link the returned records and can be downloaded as PDFs.
- Search sessions and generated briefs are persisted locally in `backend/research_history.db`.

## Optional NLI model

Natural Language Inference is disabled unless you explicitly provide a model available on the local machine. Install the optional packages and set `MEDISCOPE_NLI_MODEL` to the local path of a DeBERTa MNLI classifier in `.env`; model files are not downloaded automatically. The application reports a clear configuration error when NLI is requested but unavailable. Model scores are not clinical certainty.

Sentence-BERT embeddings, FAISS/Chroma vector search, spaCy NER, BERTopic, and an external generative LLM are not enabled in the lightweight default installation. No endpoint pretends these models ran. The working baseline uses real indexed abstracts, BM25, and transparent rules; install/configure such models separately before representing their output as available.

## Endpoints

### Pages
- `/` — Home page
- `/research` — Research search & synthesis workspace
- `/dashboard` — Workspace dashboard
- `/history` — Saved research history
- `/audit` — Extraction audit
- `/about`, `/platform`, `/solutions`, `/insights`, `/contact` — Informational & contact pages

### API
- `POST /api/research/start` — decompose a question, retrieve/rank records, and save a session.
- `POST /api/research/search` — retrieve and rank records without saving.
- `POST /api/research/extract` — extract abstract-reported fields.
- `POST /api/research/compare` — compare lexical overlap for supplied records.
- `POST /api/research/validate` — optional local NLI (`503` when not configured).
- `POST /api/research/gaps` — screen current result terms for possible search leads.
- `POST /api/research/report` — generate a citation-linked evidence brief.
- `GET /api/research/report/{session_id}/pdf` — download a PDF evidence brief.
- `GET /api/research/history`, `GET /api/research/session/{session_id}`, and `DELETE /api/research/history/{session_id}` — manage local history.
- `POST /api/contact` — validate and save a contact/demo request in SQLite. Outbound email is not configured.
- `GET /api/health` — health check.

The frontend served by FastAPI lives in `frontend/` (HTML, CSS, JS, and SVG assets).
