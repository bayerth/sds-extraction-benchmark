from copy import deepcopy
import unittest
from scorer import (
    evaluate_fact_based,
    evaluate_fields,
    heading,
    normalize,
    repair_keys,
    FACT_POLICY,
    v7,
)

PPE = "World_Personal_Protection_Measures"


def example(text="Use goggles.", **metadata):
    return {PPE: {"Eye_and_Face_Protection": [dict(Text=text, **metadata)]}}


class PolicyTests(unittest.TestCase):
    def test_scaffolding(self):
        ref = example()
        pred = example(
            Source_Headings=[
                "SECTION 8",
                "8.2 Exposure controls",
                "Eye/face protection",
            ]
        )
        before = deepcopy(pred)
        self.assertEqual(v7.evaluate_fact_based(pred, ref)["fact_based_tp"], 0)
        for a, b in [(pred, ref), (ref, pred)]:
            f = evaluate_fact_based(a, b)
            self.assertEqual(f["fact_based_f1"], 1)
            self.assertEqual(f["fact_based_policy"], FACT_POLICY)
            self.assertEqual(evaluate_fields(a, b).counts["TP"], 1)
        self.assertEqual(pred, before)
        self.assertEqual(normalize(normalize(pred, PPE), PPE), normalize(pred, PPE))

    def test_scope_and_units(self):
        for label in (
            "SECTION 7",
            "R2 (C)/SR (C)",
            "8.2 Full contact",
            "8.3. Personal Protective Equipment",
        ):
            self.assertNotEqual(
                normalize(example(Source_Headings=[label]), PPE), example()
            )
        self.assertEqual(normalize(example("22 ° C, cm3"), PPE), example("22 °C, cm³"))
        for text in ("23 °C", "22 °F", ">22 °C"):
            self.assertEqual(
                evaluate_fact_based(example(text), example("22 °C"))["fact_based_tp"], 0
            )

    def test_conflicts(self):
        for key in ("Conditions", "Material", "Audience"):
            self.assertNotEqual(
                normalize(example(**{key: "A"}), PPE),
                normalize(example(**{key: "B"}), PPE),
            )
        self.assertEqual(
            normalize(example(Material="Use goggles."), PPE),
            example(Material="Use goggles."),
        )
        obj = {
            PPE: {
                "Hand_Protection": [
                    dict(
                        Text="Butyl",
                        Material="Butyl",
                        Source_Headings=["type of material"],
                    )
                ]
            }
        }
        self.assertNotIn("Material", normalize(obj, PPE)[PPE]["Hand_Protection"][0])
        self.assertIn("Material", obj[PPE]["Hand_Protection"][0])

    def test_numeric_scope(self):
        for value in ("8.2", "8.2 mm", "8.2 mg/m³", "8.2 °C"):
            obj = example(Context=[value])
            self.assertEqual(normalize(obj, PPE), obj)

    def test_measurements_are_not_outline_numbers(self):
        for key in ("Context", "Source_Headings"):
            for unit in ("µm", "μm", "mil", "seconds", "mm", "mg/m³", "µm thick", "new_unit"):
                with self.subTest(key=key, unit=unit):
                    a, b = [
                        example(**{key: [f"{number} {unit}"]})
                        for number in ("8.2", "8.3")
                    ]
                    self.assertEqual(normalize(a, PPE), a)
                    self.assertEqual(normalize(b, PPE), b)
                    for pred, ref in ((a, b), (b, a)):
                        self.assertEqual(evaluate_fact_based(pred, ref)["fact_based_f1"], 0)
                        counts = evaluate_fields(pred, ref).counts
                        self.assertEqual(counts["section_exact_matches"], 0)
                        self.assertEqual(counts.get("TP", 0), 0)

    def test_heading_evidence(self):
        for key in ("Context", "Source_Headings"):
            for label, expected in (
                ("8.2 Exposure controls", "Exposure controls"),
                ("8.2 Begrenzung und Überwachung der Exposition", "Begrenzung und Überwachung der Exposition"),
                ("8.2 Full contact", "Full contact"),
                ("SECTION 8.2 Custom heading", "Custom heading"),
                ("8.2.1 Custom heading", "Custom heading"),
                ("8.2 unknown", "8.2 unknown"),
            ):
                with self.subTest(key=key, label=label):
                    self.assertEqual(
                        normalize(example(**{key: [label]}), PPE), example(**{key: [expected]})
                    )

    def test_extended_headings_keep_their_full_scope(self):
        for theme, number, title in (
            ("World_Handling_and_Storage", "7.1", "Precautions for Safe Handling and Storage Conditions"),
            ("World_Accidental_Release_Measures", "6.3", "Other information relating to spills and releases"),
        ):
            self.assertEqual(heading(f"{number} {title}", theme), title)
            measure = f"{number} mil {title}"
            self.assertEqual(heading(measure, theme), measure)

    def test_optional_keys(self):
        schema = {"properties": {"Text": {}}}
        x = {" Text": "A", "Text": "B"}
        self.assertEqual(repair_keys(x, schema), x)
        self.assertEqual(
            repair_keys({" Text": "A", " X": "Y"}, schema), {"Text": "A", " X": "Y"}
        )
        self.assertEqual(normalize({" Text": "A"}, PPE), {" Text": "A"})

    def test_wrong_version(self):
        with self.assertRaises(ValueError):
            evaluate_fact_based(example(), example(), v7.FACT_POLICY)
        with self.assertRaises(ValueError):
            evaluate_fields(example(), example(), threshold=0.9)
