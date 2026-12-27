import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend import database as database_package
from backend.main import app


PAPERS = [
    {
        "source": "PubMed",
        "title": "Trial of therapy in heart failure",
        "authors": ["A Researcher", "B Scientist"],
        "abstract": "We studied therapy in adults with heart failure. Results suggest improved outcomes.",
        "publication_date": "2023-01-01",
        "journal": "Medical Research",
        "doi": "10.0000/example.1",
        "pmid": "12345678",
        "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",
        "relevance_score": 1.2,
    },
    {
        "source": "Europe PMC",
        "title": "Outcomes after heart failure treatment",
        "authors": ["C Investigator"],
        "abstract": "Adults receiving therapy were followed for clinical outcomes.",
        "publication_date": "2022-01-01",
        "journal": "Clinical Research",
        "doi": "10.0000/example.2",
        "pmid": "87654321",
        "url": "https://doi.org/10.0000/example.2",
        "relevance_score": 0.8,
    },
]


class ResearchApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_patch = patch.object(
            database_package.db,
            "DATABASE_PATH",
            Path(self.temp_dir.name) / "test.sqlite3",
        )
        self.database_patch.start()
        self.client_context = TestClient(app)
        self.client = self.client_context.__enter__()
        self.search_patch = patch(
            "backend.main.search_literature",
            new=AsyncMock(return_value={
                "papers": PAPERS,
                "sources": {
                    "PubMed": {"ok": True, "count": 1},
                    "Europe PMC": {"ok": True, "count": 1},
                },
                "retrieved_count": 2,
                "unique_count": 2,
            }),
        )
        self.search_patch.start()

    def tearDown(self):
        self.search_patch.stop()
        self.client_context.__exit__(None, None, None)
        self.database_patch.stop()
        self.temp_dir.cleanup()

    def test_api_workflow_and_history(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn('id="home-search-form"', home.text)
        self.assertEqual(home.text.count('class="sample-question"'), 3)
        self.assertIn("Clear, traceable research evidence", home.text)
        self.assertIn('href="/audit">Extraction audit</a>', home.text)
        audit = self.client.get("/audit")
        self.assertEqual(audit.status_code, 200)
        self.assertIn("selected PubMed records", audit.text)
        self.assertIn("KNOWN LIMITS FROM THIS CHECK", audit.text)
        self.assertNotIn("accuracy", audit.text.lower())
        self.assertNotIn("20 / 20", audit.text)
        self.assertNotIn("Conclusion direction", audit.text)
        self.assertEqual(audit.text.count('href="https://pubmed.ncbi.nlm.nih.gov/'), 20)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/research").status_code, 200)
        self.assertEqual(self.client.get("/history").status_code, 200)
        self.assertEqual(self.client.get("/about").status_code, 200)
        self.assertEqual(self.client.get("/platform").status_code, 200)
        self.assertEqual(self.client.get("/solutions").status_code, 200)
        self.assertEqual(self.client.get("/insights").status_code, 200)
        self.assertEqual(self.client.get("/contact").status_code, 200)
        for asset_name in (
            "dashboard-evidence.svg",
            "evidence-network.svg",
            "evidence-report.svg",
            "evidence-extraction.svg",
            "lab-workbench.svg",
            "literature-search.svg",
            "study-comparison.svg",
            "study-comparison-card.svg",
        ):
            with self.subTest(asset=asset_name):
                illustration = self.client.get(f"/assets/{asset_name}")
                self.assertEqual(illustration.status_code, 200)
                self.assertIn("<svg", illustration.text)

        contact = self.client.post("/api/contact", json={
            "name": "Researcher One",
            "email": "researcher@example.org",
            "organization": "Medical Institute",
            "message": "I would like to request a product demonstration.",
        })
        self.assertEqual(contact.status_code, 201, contact.text)
        self.assertTrue(contact.json()["received"])
        self.assertIn("email is not configured", contact.json()["message"])
        invalid_contact = self.client.post("/api/contact", json={
            "name": "Researcher One",
            "email": "not-an-email",
            "organization": "Medical Institute",
            "message": "I would like to request a product demonstration.",
        })
        self.assertEqual(invalid_contact.status_code, 422)

        started = self.client.post("/api/research/start", json={
            "question": "Heart failure treatment outcomes",
            "limit": 8,
        })
        self.assertEqual(started.status_code, 200, started.text)
        session_id = started.json()["session_id"]
        self.assertEqual(len(started.json()["papers"]), 2)

        searched = self.client.post("/api/research/search", json={
            "query": "heart failure treatment",
            "limit": 4,
        })
        self.assertEqual(searched.status_code, 200, searched.text)

        extracted = self.client.post("/api/research/extract", json={"papers": PAPERS})
        self.assertEqual(extracted.status_code, 200, extracted.text)
        self.assertEqual(len(extracted.json()["extractions"]), 2)

        compared = self.client.post("/api/research/compare", json={"papers": PAPERS})
        self.assertEqual(compared.status_code, 200, compared.text)
        self.assertEqual(len(compared.json()["pairs"]), 1)

        gaps = self.client.post("/api/research/gaps", json={"papers": PAPERS})
        self.assertEqual(gaps.status_code, 200, gaps.text)

        with patch("backend.main.validate_pair", side_effect=RuntimeError("NLI model is not configured.")):
            validation = self.client.post("/api/research/validate", json={
                "premise": PAPERS[0]["abstract"],
                "hypothesis": PAPERS[1]["abstract"],
            })
        self.assertEqual(validation.status_code, 503)

        report = self.client.post("/api/research/report", json={"session_id": session_id})
        self.assertEqual(report.status_code, 200, report.text)
        self.assertIn("10.0000/example.1", report.json()["report"])
        self.assertIn("## Short evidence summary", report.json()["report"])
        self.assertIn("| Study and source | Study type | Sample size |", report.json()["report"])
        self.assertIn(
            "[12345678](https://pubmed.ncbi.nlm.nih.gov/12345678/)",
            report.json()["report"],
        )
        pdf = self.client.get(f"/api/research/report/{session_id}/pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.assertIn(b"/Annots", pdf.content)

        history = self.client.get("/api/research/history")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()["sessions"][0]["id"], session_id)
        self.assertEqual(self.client.delete(f"/api/research/history/{session_id}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/research/session/{session_id}").status_code, 404)

    def test_research_history_is_scoped_to_browser_cookie(self):
        started = self.client.post("/api/research/start", json={
            "question": "Heart failure treatment outcomes",
            "limit": 8,
        })
        self.assertEqual(started.status_code, 200, started.text)
        session_id = started.json()["session_id"]

        with TestClient(app) as other_client:
            self.assertNotEqual(
                self.client.cookies.get("medscope_owner"),
                other_client.cookies.get("medscope_owner"),
            )
            self.assertEqual(other_client.get("/api/research/history").json()["sessions"], [])
            self.assertEqual(
                other_client.get(f"/api/research/session/{session_id}").status_code, 404
            )
            self.assertEqual(
                other_client.post(
                    "/api/research/report", json={"session_id": session_id}
                ).status_code,
                404,
            )
            self.assertEqual(
                other_client.delete(f"/api/research/history/{session_id}").status_code,
                404,
            )

        self.assertEqual(
            self.client.get("/api/research/history").json()["sessions"][0]["id"],
            session_id,
        )


if __name__ == "__main__":
    unittest.main()
