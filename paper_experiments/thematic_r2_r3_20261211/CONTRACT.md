# R2-r3 evaluation boundaries

Prediction and reference use the same pure projection. It does not read a PDF,
GT corpus, opposite-side answer, model identity or document ID. Source-confirmed
GT edits are made separately, before evaluation, with exact migration provenance.

## Preserved behavior

The four original themes retain their R2-r1-v2 engine. Of the seven new themes,
first aid, firefighting, accidental release, GHS labeling and LGK retain the final
R2-r2-v2 projection/count behavior. All 200 actual cases in these five themes are
verified unchanged. The new rules concern PPE and handling/storage.

Ordinary primary units remain normalized literal paragraphs/items. Fact units
remain sentences in their canonical thematic field and semantic owner. There is
no fuzzy matching, paraphrase or translation credit, unit conversion, GT-derived
repair, imputation of missing content or automatic deletion of duplicate facts.
Known inline source-label boundaries can be represented as metadata instead of
text. Meaningful qualifier values and their associated assertions remain coupled.

## Confirmed projection fixes

- Finite, field-specific PPE label aliases include German hand/body labels,
  hygiene, remarks, thermal protection and the advisory-information heading.
  Combined Skin/Hand and Other Protective Equipment labels are accepted only in
  their relevant fields. Unknown qualified headings remain semantic scope.
- Dot-terminated section-7/8 subsection numbering can be removed from a
  heading-derived context. Explicit numeric conditions such as `7.1 mm` are not
  stripped. Unknown heading wording, values, comparators and other qualifiers
  remain literal. Source-heading metadata remains verbatim.
- Finite inline glove labels become condition/detail/value records. Recognized
  splash/full-contact scopes and the two complete printed German glove-condition
  headings retain all limits and qualifiers. The single printed Materialen /
  Materialien typo variation is canonicalized only inside that heading metadata.
  Arbitrary Text spelling is not corrected. Wrong conditions/details or explicit
  heading/attribute conflicts remain mismatches; conflicts also taint ownership.
- Printed storage inline labels (static accumulation, portable containers,
  container materials, further storage information and German LGK label) can be
  metadata. Their payload and label ownership are retained. The labels do not
  authorize moving unrelated text between arbitrary fields.
- `Safe_Handling` and `Handling_and_Storage` can denote the same whole source block
  only with a recognized safe-handling parent. `Storage_Conditions` and
  `Handling_and_Storage` similarly require a recognized storage parent. Explicit
  static-accumulation and residual other-advice/flammability headings have finite
  canonical routes. Specific end-use, hygiene or incompatibility fields do not
  automatically receive another field's text merely because it occurs elsewhere.

## Repeated unheaded PPE summaries

A source block explicitly headed `8.3. Personal Protective Equipment`, without
subtopic headings or other owner qualifiers, can be stored as a combined summary
or split topic records. Both project to a scoped summary group while retaining
all text and multiplicity. For an unnumbered generic parent alone, the projection
requires exact repetition of the same assertions in an earlier Exposure Controls
block **within that same JSON answer**, with the same topic for typed records.
This avoids treating every generic PPE parent as a summary or reading GT to infer
the intended group. A wrong topic, meaningful qualifier, material or condition
cannot borrow a value from the repeated block. An already projected internal
summary scope is retained for idempotence. Paragraph grouping can still affect
primary F1; sentence facts can match the combined and split summary forms.

Printed repetitions in Linde and Ricca are preserved. No general deduplication is
performed. R1/R2 source-block labels are not generic topic wrappers and are never
globally stripped. The Roche image-CoT source-group interpretation remains
strictly scored pending a separate resolution of that ambiguous scope policy.

## GT corrections and limits

Nine source-backed reference changes cover Gasoline page furniture and inline
labels, Piryt compound spelling/combined-block placement, Acetone sentence and
heading ancestry, Loctite safe-handling item segmentation and glove records,
Roche scoped glove values, and the two printed PPE occurrences in Linde/Ricca.
The old GT editions remain intact. Qualifier text moved to owner metadata is
preserved but is no longer counted as a separate flat Text assertion; therefore
reference unit totals differ between editions. Predicted primary and fact unit
totals remain identical in every one of the 280 actual cases.

The two printed respiratory ventilation sentences absent from all four Loctite
and Univar answers remain FN (eight decisions). The Loctite rn-to-m error remains
wrong. The broad generation-prompt exclusion of engineering controls is not
rewritten retrospectively; its possible causal role is untested. Other unresolved
or genuinely wrong field routing, missing source labels and literal transcription
changes remain errors. No blanket cross-field matching is introduced.

Correct empty LGK references/predictions still have zero decisions and undefined
F1, reported separately through normalized projected EM. Macro means explicitly
exclude those 24 cases. Projected EM still includes retained heading metadata and
ordered record structure, with existing normalized string/list equivalence; it is
neither byte identity nor the same metric as paragraph/item F1.
