"""The master STEMEd+ discipline list is valid and follows its own rules."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import check_humeta_terms  # noqa: E402

PATH = Path(__file__).resolve().parent.parent / "stemedplus_disciplines.json"


class DisciplineListTests(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(PATH.read_text(encoding="utf-8"))
        self.disciplines = self.doc["disciplines"]

    def test_ids_and_labels_are_unique_and_sorted_by_label(self):
        ids = [d["id"] for d in self.disciplines]
        labels = [d["label"] for d in self.disciplines]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(labels), len(set(labels)))
        self.assertEqual(labels, sorted(labels, key=str.lower))
        for d in self.disciplines:
            self.assertRegex(d["id"], r"^[a-z][a-z0-9_]*$")
            self.assertIn(d.get("scope", "education"), ("education", "field"))

    def test_patterns_compile_and_map_to_anzsrc(self):
        for d in self.disciplines:
            re.compile(r"\b(?:" + d["match"]["terms"] + r")\b", re.IGNORECASE)
            for a in d["match"].get("acronyms", []):
                self.assertRegex(a, r"^[A-Z][A-Z0-9]*$")
            self.assertTrue(d["humeta_disciplines"], d["id"])
            for code in d["humeta_disciplines"]:
                self.assertRegex(code, r"^anzsrc_\d{2,4}$")

    def test_astronomy_environment_and_computing_have_their_own_disciplines(self):
        by_id = {d["id"]: d for d in self.disciplines}
        self.assertEqual(by_id["astronomy_space"]["humeta_disciplines"], ["anzsrc_5101", "anzsrc_5109"])
        self.assertEqual(by_id["environmental_science"]["humeta_disciplines"], ["anzsrc_41"])
        self.assertEqual(by_id["computing"]["humeta_disciplines"], ["anzsrc_46"])
        self.assertGreaterEqual(self.doc["version"], 7)

    def test_broadening_participation_names_roles_not_boilerplate(self):
        """Old and new names of this work (DEI, access and opportunity, belonging) count as offices, roles, and
        programs; equal-opportunity statements and descriptions of the institution do not."""
        d = {x["id"]: x for x in self.disciplines}["broadening_participation"]
        rule = re.compile(r"\b(?:" + d["match"]["terms"] + r")\b"
                          + "".join(r"|\b(?-i:" + a + r")\b" for a in d["match"]["acronyms"]), re.IGNORECASE)
        self.assertTrue(d.get("named_only"))
        for text in ("Director of Broadening Participation in Engineering",
                     "Assistant Director, Office of Diversity, Equity and Inclusion",
                     "DEI Coordinator for the College of Natural Science", "Vice Provost for Access and Opportunity",
                     "Program Coordinator, Office of Access and Engagement", "Director, Center for Inclusive Excellence in STEM",
                     "Associate Dean for Community and Belonging", "LSAMP Program Coordinator", "McNair Scholars Program Director",
                     "Coordinate programs supporting first-generation students in the sciences.",
                     "Postdoc studying students' sense of belonging in introductory chemistry",
                     "Lead recruitment of underrepresented students into geoscience", "First-generation student success coordinator",
                     "Research on equity in STEM education", "Women in Engineering program manager", "Chief Diversity Officer",
                     "Increase the number of students underrepresented in STEM who earn degrees"):
            with self.subTest(text=text):
                self.assertRegex(text, rule)
        for text in ("The University is an equal opportunity employer committed to diversity, equity, and inclusion.",
                     "Women and members of underrepresented groups are encouraged to apply.",
                     "We value diversity and inclusion and foster an inclusive community.",
                     "MSU is committed to inclusive excellence and a welcoming campus.",
                     "We are committed to DEI and to building a diverse faculty.",
                     "Demonstrated commitment to inclusive teaching practices.",
                     "Open access journals and community engagement activities.", "Student success advisor for engineering majors.",
                     "Provide equal access and opportunities to all employees.",
                     "CSU serves a diverse student body, many of whom are first-generation students.",
                     "As a Hispanic-Serving Institution, UTEP educates the region.",
                     "Our students come from historically underrepresented backgrounds.",
                     "Assistant Professor of Physics Education Research"):
            with self.subTest(text=text):
                self.assertNotRegex(text, rule)


class HumetaTermCheckTests(unittest.TestCase):
    """check_humeta_terms.py runs against humeta-profile in the workflow; here it gets a small
    vocabulary so the tests need no network."""

    def vocab(self, *terms):
        return {"vocabularies": {"discipline": {"terms": list(terms)}}}

    def test_missing_and_deprecated_terms_are_reported(self):
        doc = {"disciplines": [{"id": "physics", "humeta_disciplines": ["anzsrc_51", "anzsrc_02", "anzsrc_99"]}]}
        found = check_humeta_terms.problems(doc, self.vocab({"id": "anzsrc_51"}, {"id": "anzsrc_02", "deprecated": True}))
        self.assertEqual(found, ["physics: anzsrc_02 is deprecated in HuMeta",
                                 "physics: anzsrc_99 is not a HuMeta discipline term"])

    def test_current_terms_pass(self):
        doc = json.loads(PATH.read_text(encoding="utf-8"))
        codes = {c for d in doc["disciplines"] for c in d["humeta_disciplines"]}
        self.assertEqual(check_humeta_terms.problems(doc, self.vocab(*({"id": c} for c in codes))), [])


if __name__ == "__main__":
    unittest.main()
