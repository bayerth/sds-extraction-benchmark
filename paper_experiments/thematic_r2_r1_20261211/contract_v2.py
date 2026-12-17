"""Final R2-r1 projection: also accept literal descriptive scalar field placement."""
from paper_experiments.thematic_r2_r1_20261211.contract import *
from paper_experiments.thematic_r2_r1_20261211 import contract as previous


def project(data, theme):
    result, issues = previous.project(data, theme)
    if theme == 'Physical_Chemical_Properties':
        general = result.get(theme, {}).get('General', {})
        if isinstance(general, dict):
            for field in TEXT_VALUES:
                rows = general.get(field, [])
                for row in rows if isinstance(rows, list) else []:
                    # These four properties have literal descriptive values. R2
                    # permitted their scalar text in Assessment; no text is edited.
                    if isinstance(row, dict) and 'Value' not in row and 'Status' not in row and isinstance(row.get('Assessment'), str):
                        row['Value'] = row.pop('Assessment')
    return result, issues
