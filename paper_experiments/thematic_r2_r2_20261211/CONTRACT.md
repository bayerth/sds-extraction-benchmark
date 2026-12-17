# Complete thematic R2 contract

Collection revision: **thematic-r2-r2-20261211**. This brings the seven additional themes into the current R2 family. It does not discard them or claim that a matched R4-versus-R2 model comparison established a lack of benefit.

## Existing four themes

Identifiers, World_GHS_Classification, Physical_Chemical_Properties and Safety_Related_Properties retain their exact R2-r1 schemas, GT bytes and generated ZS/ZS-CoT system prompts. Their schema_revision annotations intentionally remain thematic-r2-r1-20261211. Evaluation delegates to the frozen final R2-r1 scorer v2. All 798 saved-answer primary and fact count triples reproduce exactly; historical scores are not replaced. The collection has its own new policy labels for future combined reporting.

## Seven newly aligned themes

The schemas use schema_version 1.0.1, schema_family thematic and schema_revision thematic-r2-r2-20261211. Inputs are sparse, require their single thematic root, forbid unknown properties and omit unsupported optional fields/defaults. Literal none/n/a, explicit unavailable statements, source digits, Unicode and qualifiers remain content. No numbered REACH subsection scaffolding is added.

Five narrative themes cover section 4 first aid, section 5 firefighting, section 6 release, section 7 handling/storage and section 8 personal protection. Each topic contains records with Text (string or nonempty string list). Preserve complete paragraphs/items and embedded qualifiers. Lists and records may regroup without changing content when ownership is identical. Source_Headings retains the printed path; topic wrappers are metadata. Printed subordinate scope is retained as Exposure_Route, Effect_Type, Audience, Spill_Size, Protection_Detail or Rating_Dimension, or as literal Context for unrecognized subheadings. Material and Conditions describe explicit heading scope. A matching caption can establish scope without a GT lookup. Conflicting explicit scope is retained as an error, never silently overwritten.

Only known redundant topic/route headings are ignored as text facts; unknown subheadings remain scope. Exposure route, acute/over-exposure distinction, responder group, spill size, glove detail and NFPA dimension cannot donate assertions across owners. Qualifiers already embedded in Text must remain there instead of being inferred or duplicated into owner fields.

World_GHS_Labeling retains actual product label elements in section 2. Statement codes and their full text are coupled; an incorrect code cannot borrow matching text. Combined codes stay together; whitespace around plus signs and an immediate code separator are typography. Precaution categories and package limits are ownership constraints. The finite package wrapper/≤ normalization preserves the literal volume and scale; it does not convert 0.125 L to 125 ml. Pictograms come from the actual label and use GHS identifiers; explicit negatives remain literal source assertions.

DE_TRGS_510_Storage_class retains only a printed German product LGK/TRGS-510 assignment, anywhere in the SDS. Joint-storage tables, US flammability/storage classes or hazard-based inferences do not establish an assignment. Code and description stay associated. An absent assignment is the empty thematic object, not a no-data flag or default code.

## Counting and reporting

Primary counts use exact normalized scoped content units: a narrative source paragraph/item, a coupled code/text statement, package limit/statement, storage code/description or other literal label assertion. Fact counts split these same units into sentence/scalar facts within their ownership scope. Paragraph joining can affect the primary metric; sentence-fact equivalence is reported separately. No fuzzy semantic paraphrase matching, numeric/unit conversion or chemical inference is introduced.

Wrong/additional content is FP; missing reference content is FN. An erroneous value can contribute both. Optional content absent on both sides earns no TN credit. Empty LGK against empty LGK has zero content decisions and undefined content F1, with separately reported projected JSON EM. Macro means exclude undefined rates and expose the defined/undefined request counts. Inventing an LGK produces a defined error rate and is not excluded. Source schema validity remains separate.

Narrative record diagnostics refer to aggregate ownership groups; label/assignment diagnostics refer to their coupled owner groups. These counts are not measurements of printed paragraph boundaries. Four-theme diagnostics retain their previous semantics unchanged.

Version-owned reporting fixes a preflight failure in the shared macro reporter: a correct empty LGK caused NaN JSON serialization. The new adapter represents undefined rates as null and uses the scoped R2 legend. Shared source files and previous reports remain untouched.

## Provenance and limits

The seven themes inherit the previously validated thematic R4 content, not a new independent PDF transcription. All 591 narrative text entries across 65 cases are conserved in their original thematic fields. Pictograms, package labels and German product storage assignments retain the existing R4 source evidence. All 195 source dependencies were hash-verified. Full before/after records are retained.

The 131 GT selfchecks, 33 regressions and synthetic native checks verify migration, scope and reporting. They do not estimate LLM extraction accuracy. No new model response, inference configuration or inference run was created. Future generation requires a fresh configuration/output root with Unicode/null-only processing and the new runtime/prompt inputs; successful old responses must not be overwritten or silently regenerated.
