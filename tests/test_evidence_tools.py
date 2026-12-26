import unittest

from backend.agents.comparison_agent import compare_papers
from backend.agents.extraction_agent import extract_evidence
from backend.agents.research_gap_agent import identify_gaps
from backend.services.embedding_service import rank_papers


class EvidenceToolTests(unittest.TestCase):
    def test_bm25_ranks_query_match_ahead_of_unrelated_record(self):
        papers = [
            {"title": "Insulin therapy in type 2 diabetes", "abstract": "Treatment outcomes"},
            {"title": "Ocean biodiversity survey", "abstract": "Marine ecosystems"},
        ]
        ranked = rank_papers("type 2 diabetes insulin", papers)
        self.assertIn("diabetes", ranked[0]["title"])
        self.assertGreater(ranked[0]["relevance_score"], ranked[1]["relevance_score"])

    def test_extraction_does_not_infer_missing_fields(self):
        paper = {
            "title": "Example record",
            "abstract": "The study examined a treatment in adults. The findings suggest benefit.",
            "authors": [],
        }
        result = extract_evidence(paper)
        self.assertEqual(result["sample_size"], "Not reported")
        self.assertEqual(result["population"], "Not reported")
        self.assertEqual(result["intervention_or_exposure"], "Not reported")

    def test_comparison_is_labeled_as_lexical(self):
        result = compare_papers([
            {"title": "Heart failure treatment", "abstract": "Clinical outcomes in heart failure"},
            {"title": "Heart failure outcomes", "abstract": "Treatment and clinical outcomes"},
        ])
        self.assertEqual(len(result["pairs"]), 1)
        self.assertIn("not semantic", result["pairs"][0]["interpretation"])

    def test_gap_screening_qualifies_result_set_coverage(self):
        result = identify_gaps([
            {"title": "Rare biomarker", "abstract": "Single retrieved abstract about biomarker use"},
        ])
        self.assertIn("not claims", result["explanation"])
        self.assertIn("result limit", result["warning"])


if __name__ == "__main__":
    unittest.main()
