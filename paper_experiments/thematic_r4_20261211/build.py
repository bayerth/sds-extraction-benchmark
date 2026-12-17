"""Build the seven remaining thematic contracts from frozen R4 section references."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[1]
SECTIONS = ROOT / "ground_truth_v3-r4"
SCHEMAS = ROOT / "schemas_thematic_r4"
REFERENCES = ROOT / "ground_truth_thematic_r4"
THEMES = {
    "02": "World_GHS_Labeling",
    "04": "World_First_Aid_Measures",
    "05": "World_Firefighting_Measures",
    "06": "World_Accidental_Release_Measures",
    "07": "World_Handling_and_Storage",
    "08": "World_Personal_Protection_Measures",
    "LGK": "DE_TRGS_510_Storage_class",
}

# Apply to printed headings, from the outermost to the innermost heading.
# Symptom subheadings denoting exposure routes remain under symptoms.
ROUTES = {
    "04": {
        "General_Information": r"general|allgemein|descri|beschreibung",
        "Following_Inhalation": r"inhal|einatmen",
        "Following_Skin_Contact": r"skin|hautkontakt",
        "Following_Eye_Contact": r"eye|augenkontakt",
        "Following_Ingestion": r"ingest|swallow|verschlucken",
        "Symptoms": r"symptom|acute health effects",
        "Treatment": r"physician|medical attention|treatment|ärztliche",
        "Protection_of_First_Aid_Responders": r"protection of first",
    },
    "05": {
        "Unsuitable_Media": r"unsuitable|ungeeignete",
        "Suitable_Media": r"suitable extinguishing|geeignete löschmittel",
        "Extinguishing_Media": r"extinguishing media|löschmittel",
        "Fire_Ratings": r"NFPA",
        "Hazardous_Combustion_Products": r"combustion products|decomposition products",
        "Specific_Hazards": r"hazards|reaktivität|gefahren|reactivity",
        "Protective_Equipment": r"protective equipment|schutzausrüstung",
        "Firefighting_Procedures": r"firefighters|fire-fighters|brandbekämpfung|specific methods",
        "Other_Information": r"further information|weitere angaben|zusätzliche hinweise",
    },
    "06": {
        "Personal_Precautions": r"personal precautions|personenbezogene",
        "Environmental_Precautions": r"environmental precautions|umweltschutz",
        "Containment": r"how to contain|methods for containment",
        "Cleaning_Up": r"clean|rückhaltung|spill",
        "References_to_Other_Sections": r"reference to other sections|verweis",
        "Other_Information": r"notice|other information|secondary hazards",
    },
    "07": {
        "Handling_and_Storage": r"safe handling and storage",
        "Fire_and_Explosion_Prevention": r"fire|brand-",
        "Hygiene_Measures": r"hygiene",
        "Safe_Handling": r"handling|handhabung",
        "Storage_Incompatibilities": r"^incompatible|materials to avoid",
        "Storage_Conditions": r"storage|lager",
        "Specific_End_Uses": r"end use|endanwendungen",
    },
    "08": {
        "Hand_Protection": r"hand protection|type of material|material thickness|breakthrough times",
        "Skin_and_Body_Protection": r"skin protection|body protection|other protection measures",
    },
}
PPE = {
    "Eye_and_Face_Protection", "Hand_Protection", "Skin_and_Body_Protection",
    "Respiratory_Protection", "Thermal_Hazards", "General_Protective_and_Hygiene_Measures",
    "Other_Information",
}
PPE_EXCLUDED = {
    "Occupational_Exposure_Limits", "Biological_Limits", "DNEL_and_PNEC",
    "Control_Parameter_Notes", "Engineering_Controls", "Environmental_Exposure_Controls",
}
# Page numbers are one-based in the distributed PDFs.
STORAGE = {
    "Acetone_DE-EN_Roth_T906": (17, "3", "flammable or desensitizing explosive liquids"),
    "CarbonDioxide_EN_Linde": (15, "2A", "Gases (except aerosol dispensers and lighters)."),
    "Loctite406_DE_Henkel": (12, "10", None),
    "ecovio_PS1606_DE_BASF": (4, "11", "Brennbare Feststoffe"),
}
# Standard identifiers transcribed from the rendered label pictograms.
PICTOGRAMS = {
    "Acetone_DE-EN_Roth_T906": (2, ["GHS02", "GHS07"]),
    "CarbonDioxide_EN_Linde": (3, ["GHS04"]),
    "Chlorine_EN_Hach": (1, ["GHS05"]),
    "Gasoline_EN_Phillips": (1, ["GHS02", "GHS07", "GHS08", "GHS09"]),
    "Loctite406_DE_Henkel": (2, ["GHS07"]),
    "Piryt_EN_AkzoNobel": (2, ["GHS02", "GHS08", "GHS07"]),
    "SULFURIC_EN_Univar": (1, ["GHS05"]),
    "Abamectin_EN_Merck": (1, ["GHS08", "GHS07"]),
    "DylonDishwasher_EN_Henkel": (1, ["GHS07"]),
    "WATERBORNE_EN_BASF": (1, ["GHS02", "GHS07"]),
}


LABEL_FRAMEWORKS = {
    "Acetone_DE-EN_Roth_T906": (2, "Labelling according to Regulation (EC) No 1272/2008 (CLP)"),
    "CarbonDioxide_EN_Linde": (3, "Labelling according to Regulation (EC) No. 1272/2008 [CLP]"),
    "Loctite406_DE_Henkel": (1, "Kennzeichnungselemente (CLP):"),
    "DylonDishwasher_EN_Henkel": (1, "Label elements (CLP):"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def emit(path, value, check):
    data = (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()
    if check:
        if path.read_bytes() != data:
            raise ValueError(f"Stale generated file: {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def obj(properties, required=()):
    result = {"type": "object", "properties": properties, "additionalProperties": False}
    if required:
        result["required"] = list(required)
    return result


def array(items):
    return {"type": "array", "items": items, "minItems": 1}


STRING = {"type": "string", "minLength": 1}
PASSAGE = obj({"Source_Headings": array(STRING), "Text": array(STRING)}, ["Text"])


def fields(section):
    if section == "08":
        return PPE
    return set(ROUTES[section]) | {"Other_Information"}


def schema(section, theme):
    definitions = {}
    if section == "LGK":
        assignment = obj({"Code": STRING, "Description": STRING})
        assignment["minProperties"] = 1
        props = {"Storage_Class": array(assignment)}
        scope = "Report only the explicitly assigned German TRGS 510 product storage class. Omit absent assignments."
    elif section == "02":
        statement = obj({"Code": STRING, "Text": STRING})
        statement["minProperties"] = 1
        precaution = obj({"Category": STRING, **statement["properties"]})
        precaution["anyOf"] = [{"required": ["Code"]}, {"required": ["Text"]}]
        props = {key: array(STRING) for key in (
            "Signal_Words", "Pictograms", "Supplementary_Hazard_Statements",
            "Hazard_Inducing_Components", "Special_Labeling", "Labeling_Verdict", "Regulatory_Framework")}
        props.update(Hazard_Statements=array(statement), Precautionary_Statements=array(precaution),
                     Package_Labeling=array(obj({"Package": STRING, "Statements": array(STRING)}, ["Package", "Statements"])))
        props["Pictograms"]["description"] = "Use GHS codes for identifiable symbols. Preserve an explicit negative as printed."
        scope = "Extract product label elements in section 2. Keep printed codes and text together. Preserve package-specific labeling."
    else:
        definitions["Passage"] = PASSAGE
        props = {key: array({"$ref": "#/$defs/Passage"}) for key in sorted(fields(section))}
        scope = (f"Extract {theme.removeprefix('World_').replace('_', ' ').lower()} from section {int(section)}. "
                 "Group source text by topic. Keep printed heading paths, qualifiers and explicit negatives. Omit absent fields.")
        if section == "08":
            scope += " Exclude exposure limits, engineering controls and environmental controls."
    result = {"$schema": "https://json-schema.org/draft/2020-12/schema",
              "$id": f"urn:sds-extraction:thematic-r4:{theme}", "title": theme,
              "schema_revision": "thematic-r4", "description": scope, **obj({theme: obj(props)}, [theme])}
    if definitions:
        result["$defs"] = definitions
    return result


def section_data(path):
    return read(path)[path.stem]


def scopes(node):
    for key, value in node.items():
        if re.fullmatch(r"\d+\.\d+", key):
            yield from scopes(value)
        else:
            yield key, value


def passages(group, headings=()):
    if "Label" in group:
        headings = (*headings, group["Label"])
    if group.get("Text"):
        assert isinstance(group["Text"], list)
        yield headings, group["Text"]
    for child in group.get("Groups", []):
        yield from passages(child, headings)


def route(section, headings):
    field = "Other_Information"
    for heading in headings:
        if section == "04" and field == "Symptoms":
            continue
        for key, pattern in ROUTES[section].items():
            if re.search(pattern, heading, re.I):
                field = key
                break
    return field


def narrative(section, node):
    result = {}
    source_text = Counter()

    def append(key, lines, headings=()):
        if not lines:
            return
        assert key in fields(section), (section, key)
        record = {"Source_Headings": list(headings)} if headings else {}
        record["Text"] = lines
        result.setdefault(key, []).append(record)

    def convert(key, value):
        if section == "08" and key in PPE_EXCLUDED:
            return
        if key == "Source_Groups":
            for group in value:
                for headings, lines in passages(group):
                    source_text.update(lines)
                    append(route(section, headings), lines, headings)
        elif isinstance(value, dict):
            for subkey, content in value.items():
                convert(subkey, content)
        else:
            source_text.update(value)
            append({"Suitable": "Suitable_Media", "Unsuitable": "Unsuitable_Media"}.get(key, key), value)

    for key, value in scopes(node):
        convert(key, value)
    assert source_text == Counter(line for records in result.values() for record in records for line in record["Text"])
    return result


def labeling(doc, node):
    block = node.get("2.2", node)
    result = dict(block.get("Label_Elements", {}))
    if doc in PICTOGRAMS:
        result["Pictograms"] = PICTOGRAMS[doc][1]
    for group in block.get("Source_Groups", []):
        label = group["Label"]
        if label == "Precautionary statements":
            result["Precautionary_Statements"] = [
                {"Category": child["Label"], "Text": line}
                for child in group["Groups"] for line in child["Text"]]
        elif label in {"Kennzeichnungselemente", "GHS label elements"}:
            for line in group["Text"]:
                key = "Regulatory_Framework" if line.startswith("Entsprechend der Verordnung") else "Labeling_Verdict"
                result.setdefault(key, []).append(line)
    if doc in LABEL_FRAMEWORKS:
        result["Regulatory_Framework"] = [LABEL_FRAMEWORKS[doc][1]]
    if doc == "Acetone_DE-EN_Roth_T906":
        packages = []
        for line in result.pop("Special_Labeling"):
            if line.startswith("Labelling of packages"):
                packages.append({"Package": line, "Statements": []})
            else:
                packages[-1]["Statements"].append(line)
        result["Package_Labeling"] = packages
    return result


def main(check):
    paper = sorted(SECTIONS / d.name for d in (ROOT / "ground_truth_thematic_r2").iterdir() if d.is_dir())
    additional = sorted(SECTIONS / "additional" / f.parent.name for f in
                        (ROOT / "ground_truth_additional").glob("*/World_First_Aid_Measures.json"))
    manifest = {}
    for section, theme in THEMES.items():
        contract = schema(section, theme)
        Draft202012Validator.check_schema(contract)
        validator = Draft202012Validator(contract)
        emit(SCHEMAS / f"{theme}.json", contract, check)
        for folder in paper + additional:
            doc = folder.name
            paths = [next(folder.glob(f"{number}_*.json")) for number in
                     (("07", "15") if section == "LGK" else (section,))]
            pdf_dir = ROOT / ("data/sds_paper" if folder in paper else "data/sds/additional")
            pdf = pdf_dir / f"SDS_{doc}.pdf"
            evidence = {"section_inputs": {str(p.relative_to(ROOT)): digest(p) for p in paths},
                        "pdf": str(pdf.relative_to(ROOT)), "pdf_sha256": digest(pdf)}
            if section == "LGK":
                body = {}
                if doc in STORAGE:
                    page, code, description = STORAGE[doc]
                    record = {"Code": code}
                    if description:
                        record["Description"] = description
                    body = {"Storage_Class": [record]}
                    evidence["assignment_page"] = page
            elif section == "02":
                body = labeling(doc, section_data(paths[0]))
                if doc in LABEL_FRAMEWORKS:
                    evidence["label_framework_page"] = LABEL_FRAMEWORKS[doc][0]
                if doc in PICTOGRAMS:
                    evidence["pictogram_page"] = PICTOGRAMS[doc][0]
            else:
                body = narrative(section, section_data(paths[0]))
            value = {theme: body}
            validator.validate(value)
            target = REFERENCES / folder.relative_to(SECTIONS) / f"{theme}.json"
            emit(target, value, check)
            manifest[str(target.relative_to(ROOT))] = {**evidence, "sha256": digest(target)}
    emit(PACKAGE / "references.json", manifest, check)
    print(f"{len(THEMES)} schemas, {len(paper)} paper SDS, {len(additional)} additional SDS, {len(manifest)} validated references")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare generated bytes without writing files")
    main(parser.parse_args().check)
