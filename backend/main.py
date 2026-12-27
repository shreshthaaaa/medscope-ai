from collections import Counter
import re
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from xml.sax.saxutils import escape
from io import BytesIO

from backend.agents.comparison_agent import compare_papers
from backend.agents.extraction_agent import extract_many
from backend.agents.literature_agent import search_literature
from backend.agents.question_agent import decompose_question
from backend.agents.report_agent import generate_report
from backend.agents.research_gap_agent import identify_gaps
from backend.agents.validation_agent import validate_pair
from backend.config import FRONTEND_DIR
from backend.database.db import (
    delete_session,
    get_session,
    initialize_database,
    list_sessions,
    save_contact_request,
    save_report,
    save_session,
)
from backend.models.schemas import (
    DeleteHistoryRequest,
    ContactRequest,
    LiteratureSearchRequest,
    PapersRequest,
    ReportRequest,
    ResearchRequest,
    ValidationRequest,
)
from backend.services.rag_service import topic_frequencies
from backend.utils.text_processing import search_strategy


app = FastAPI(
    title="MEDI-SCOPE AI",
    description="Citation-grounded scientific literature search and evidence mapping.",
    version="1.0.0",
)
app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")


@app.middleware("http")
async def isolate_anonymous_research(request: Request, call_next):
    owner_id = request.cookies.get("medscope_owner")
    try:
        UUID(owner_id)
    except (TypeError, ValueError):
        owner_id = str(uuid4())
    request.state.owner_id = owner_id
    response = await call_next(request)
    response.set_cookie(
        "medscope_owner",
        owner_id,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        max_age=31536000,
    )
    return response


@app.on_event("startup")
def startup():
    initialize_database()


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/dashboard")
def dashboard_page():
    return FileResponse(FRONTEND_DIR / "dashboard.html")


@app.get("/research")
def research_page():
    return FileResponse(FRONTEND_DIR / "research.html")


@app.get("/history")
def history_page():
    return FileResponse(FRONTEND_DIR / "history.html")


@app.get("/audit")
def audit_page():
    return FileResponse(FRONTEND_DIR / "audit.html")


@app.get("/about")
def about_page():
    return FileResponse(FRONTEND_DIR / "about.html")


@app.get("/platform")
def platform_page():
    return FileResponse(FRONTEND_DIR / "platform.html")


@app.get("/solutions")
def solutions_page():
    return FileResponse(FRONTEND_DIR / "solutions.html")


@app.get("/insights")
def insights_page():
    return FileResponse(FRONTEND_DIR / "insights.html")


@app.get("/contact")
def contact_page():
    return FileResponse(FRONTEND_DIR / "contact.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "MEDI-SCOPE AI"}


@app.post("/api/contact", status_code=201)
def create_contact_request(request: ContactRequest):
    name = request.name.strip()
    email = request.email.strip()
    organization = request.organization.strip()
    message = request.message.strip()
    if len(name) < 2 or len(organization) < 2 or len(message) < 10:
        raise HTTPException(status_code=422, detail="Please complete each field with valid content.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    save_contact_request(name, email, organization, message)
    return {
        "received": True,
        "message": "Your request was received and saved. Outbound email is not configured in this installation.",
    }


@app.post("/api/research/start")
async def start_research(request: ResearchRequest, http_request: Request):
    strategy = decompose_question(request.question)
    try:
        results = await search_literature(strategy["pubmed_query"], request.limit)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    session_id = save_session(
        request.question, results["papers"], strategy, http_request.state.owner_id
    )
    years = Counter(
        (paper.get("publication_date") or "")[:4]
        for paper in results["papers"]
        if (paper.get("publication_date") or "")[:4].isdigit()
    )
    return {
        "session_id": session_id,
        "question": request.question,
        "strategy": strategy,
        **results,
        "relevant_count": sum(1 for paper in results["papers"] if paper.get("relevance_score", 0) > 0),
        "studies_analyzed": 0,
        "contradictions_detected": 0,
        "gaps_identified": 0,
        "charts": {
            "publication_trends": dict(sorted(years.items())),
            "topics": topic_frequencies(results["papers"]),
            "sources": results["sources"],
        },
    }


@app.post("/api/research/search")
async def search(request: LiteratureSearchRequest):
    try:
        return await search_literature(request.query, request.limit)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/research/extract")
def extract(request: PapersRequest):
    return {"extractions": extract_many(request.papers)}


@app.post("/api/research/compare")
def compare(request: PapersRequest):
    return compare_papers(request.papers)


@app.post("/api/research/validate")
def validate(request: ValidationRequest):
    try:
        return validate_pair(request.premise, request.hypothesis)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/research/gaps")
def gaps(request: PapersRequest):
    return identify_gaps(request.papers)


@app.post("/api/research/report")
def report(request: ReportRequest, http_request: Request):
    owner_id = http_request.state.owner_id
    session = get_session(request.session_id, owner_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Research session not found.")
    strategy = session["strategy"] or search_strategy(session["question"])
    content = generate_report(session["question"], strategy, session["papers"])
    save_report(session["id"], content, owner_id)
    return {
        "session_id": session["id"],
        "report": content,
        "paper_count": len(session["papers"]),
        "format": "Markdown",
    }


@app.get("/api/research/report/{session_id}/pdf")
def report_pdf(session_id: str, http_request: Request):
    session = get_session(session_id, http_request.state.owner_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Research session not found.")
    content = session["report"] or generate_report(
        session["question"], session["strategy"] or search_strategy(session["question"]), session["papers"]
    )
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=letter, title="MEDI-SCOPE AI Evidence Brief")
    styles = getSampleStyleSheet()
    story = []
    for line in content.splitlines():
        if line.startswith("# "):
            story.append(Paragraph(escape(line[2:]), styles["Title"]))
        elif line.startswith("## "):
            story.append(Paragraph(escape(line[3:]), styles["Heading2"]))
        elif line.startswith("### "):
            story.append(Paragraph(escape(line[4:]), styles["Heading3"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + escape(line[2:]), styles["BodyText"]))
        elif line.strip():
            story.append(Paragraph(escape(line), styles["BodyText"]))
        story.append(Spacer(1, 5))
    document.build(story)
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="medi-scope-{session_id[:8]}.pdf"'},
    )


@app.get("/api/research/history")
def history(http_request: Request):
    return {"sessions": list_sessions(http_request.state.owner_id)}


@app.delete("/api/research/history/{session_id}")
def remove_history(session_id: str, http_request: Request):
    if not delete_session(session_id, http_request.state.owner_id):
        raise HTTPException(status_code=404, detail="Research session not found.")
    return {"deleted": True, "session_id": session_id}


@app.get("/api/research/session/{session_id}")
def research_session(session_id: str, http_request: Request):
    session = get_session(session_id, http_request.state.owner_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Research session not found.")
    return session
