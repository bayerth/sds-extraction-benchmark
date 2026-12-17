"""Typeset theme names without changing schema keys or evidence ledgers."""

THEME_NAMES = {
    "Identifiers": "Identifiers",
    "World_GHS_Classification": "GHS Classification",
    "World_GHS_Labeling": "GHS Labelling",
    "Physical_Chemical_Properties": "Physicochemical Properties",
    "Safety_Related_Properties": "Safety-Related Properties",
    "World_First_Aid_Measures": "First Aid Measures",
    "World_Firefighting_Measures": "Firefighting Measures",
    "World_Accidental_Release_Measures": "Accidental Release Measures",
    "World_Handling_and_Storage": "Handling and Storage",
    "World_Personal_Protection_Measures": "Personal Protection Measures",
    "DE_TRGS_510_Storage_class": "German Storage Class"
}


def theme_label(key):
    return r"\emph{" + THEME_NAMES[key] + "}"
