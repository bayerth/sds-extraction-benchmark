# Thematic R2-r1 contract (final scorer v2)

Revision: `thematic-r2-r1-20261211`, schema version 1.0.1. This is the coordinated correction of the four R2 themes, separate from the seven thematic R4 themes and the 16-section contracts. Official code: `contract_v2.py`, `scorer_v2.py`, `runtime_v2.py`. Primary policy: `thematic-r2-r1-scoped-content-v2`; fact policy: `thematic-r2-r1-scoped-facts-v2`.

## Target scope

Identifiers cover current declared product names/aliases and product/SDS identifier numbers. Dates, titles, supplier/contact information, constituent IDs, customs/waste/emergency codes and superseded IDs are outside scope. Such model extras are penalized; they are not silently filtered to raise F1. GHS covers declared product classification, its framework, explicit overall product hazardous/non-hazardous verdicts, explicitly identified product ATEs and complete product-specific regulatory reproductive warnings. Endpoint-only negatives, transport/constituent classifications and unrelated Notes remain errors. No absent-field TN credit is awarded.

## Canonical representation and compatibility

- Identifier Type is a collection-specific enum. Finite role aliases are exported in role_aliases.json. SDS/document/reference numbers are one role; product, article and other product numbers remain distinct roles. Product and SDS roles never interchange. No identifier value, digit, leading zero or suffix is inferred or repaired. A conflicting known Type cannot be overridden by Source_Label.
- Numeric Value/Unit, Conditions, Method and explicit bibliographic Source have separate roles. Only completely recognized citation, method or condition syntax moves fields. Ambiguous residual text is retained. Scientific case, unit magnitude, comparator and source digits remain significant. No physical unit or temperature conversion is performed.
- Physical_State, Color, Odor and Form use literal descriptive Value. A scalar Assessment-only representation of that same field is a legacy alias when no Value or Status exists. Simultaneous Value/Assessment and status explanations remain distinct assertions. This is the final v2 correction; v1 is preserved as a preliminary edition.
- Assessment-only statements can be regrouped only within the same property and identical material, with no conditions/methods/status/results attached. Strings and lists keep all assertions. Measurements can join complementary Method/Source annotations only for identical Value, Unit, Material and Conditions, with at most one explicit method signature in that bucket. Distinct results, owners, conditions or conflicting methods never donate values or annotations.
- Positive overall hazardous statements embedded in the legacy framework field are split symmetrically into their framework and complete product verdict. Known legal wrappers have a finite normalization; unrecognized wording is retained. Only the separator immediately after an H code is typographic. Hazard codes and hazard-statement associations remain significant.
- ATE status assertions explicitly listing dust/mist, vapor and gas can expand into those atmospheres. Exact ATEmix inhalation captions can become Conditions. Numeric estimates are never distributed to multiple atmospheres.

All projections use only the supplied answer or reference plus frozen schema catalogs. They do not read target GT or copy its content into predictions. The same operations apply symmetrically to predictions and references, including all model controls.

## Scoring and record ownership

Primary TP/FP/FN are exact normalized scoped content units. A Value plus its Unit is one measurement unit in both matched and unmatched records; extra measurements no longer receive a different unit definition. Counter intersections define TP, prediction-only units FP and reference-only units FN. Wrong values contribute FP and FN. Fact scoring splits these same scoped units into normalized sentence/scalar facts.

Eligible records align one-to-one using maximum exact scoped overlap. The former constant-weight alignment could depend on row order. Material constraints apply before the single-row shortcut, closing a single-record owner bypass. Different condition/method contexts stay anchored. Duplicate layouts do not create extra correct content. Formal schema validity and projected JSON EM are reported separately from content F1.

Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Undefined ratios are null. Headline comparisons average case F1; pooled rates use summed counts and have a different denominator. Historical and corrected rates are labeled separately.

## GT changes and validation limits

Forty references inherit R2 content through the bounded typed/role migration. Hach and Piryt positive product verdicts are assigned to their proper role. Hach's three independently printed ATEmix inhalation atmospheres are preserved separately. Three extra source-confirmed Roth annotations are added: ECHA Chem for pH and autoignition, and printed closed-cup notation for the identical −17°C flash point. Source review and full before/automatic/after records are retained.

Reference primary units: original R2 524; inherited facts under the new representation 535; corrected references 538. These counts change through typed fields, verdict/atmosphere splits and three annotations. They do not represent newly generated model facts. Inherited reference coverage outside the targeted review is not independently revalidated in full.

No new prompt generation was tested. Old responses can still contain out-of-scope content or errors. The revision is a bounded correction, not a claim that every remaining FP/FN has been independently adjudicated.
