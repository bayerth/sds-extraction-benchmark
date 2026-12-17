# Gemma: plain PyMuPDF comparison

Current field_evaluation.compare at threshold 1.0 against existing references. Correct = TP + TN. Exact compares stored postprocessed fields. No new PDF reference audit or model calls. One stored result per document and condition; configurations are not repetitions.

| Mode | Prompt | Layout | Docs | Correct | Exact | TP | TN | FN | FP | WV | Schema-invalid files |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| docling | baseline | document-prefix-v1 | 5 | 16/40 | 12/40 | 12 | 4 | 2 | 2 | 20 | 0 |
| docling | baseline | system-v1 | 5 | 16/40 | 16/40 | 12 | 4 | 4 | 2 | 18 | 0 |
| docling | prompts--v2-04507615 | system-v1 | 1 | 1/8 | 1/8 | 1 | 0 | 0 | 0 | 7 | 0 |
| multimodal | baseline | document-prefix-v1 | 5 | 27/40 | 27/40 | 22 | 5 | 2 | 1 | 10 | 0 |
| multimodal | baseline | system-v1 | 5 | 27/40 | 27/40 | 23 | 4 | 2 | 2 | 9 | 0 |
| multimodal | prompts--v2-04507615 | document-prefix-v1 | 5 | 21/40 | 21/40 | 15 | 6 | 3 | 0 | 16 | 0 |
| multimodal | prompts--v2-04507615 | system-v1 | 5 | 31/40 | 30/40 | 25 | 6 | 2 | 0 | 7 | 0 |
| pymupdf | baseline | document-prefix-v1 | 5 | 28/40 | 28/40 | 24 | 4 | 0 | 2 | 10 | 0 |
| pymupdf | baseline | system-v1 | 5 | 26/40 | 26/40 | 22 | 4 | 1 | 2 | 11 | 0 |
| pymupdf | prompts--v2-04507615 | document-prefix-v1 | 5 | 31/40 | 31/40 | 27 | 4 | 0 | 2 | 7 | 0 |
| pymupdf | prompts--v2-04507615 | system-v1 | 5 | 32/40 | 32/40 | 27 | 5 | 2 | 1 | 5 | 0 |
| pymypdf4llm | baseline | document-prefix-v1 | 5 | 28/40 | 28/40 | 24 | 4 | 1 | 2 | 9 | 0 |
| pymypdf4llm | baseline | system-v1 | 5 | 27/40 | 25/40 | 23 | 4 | 1 | 2 | 10 | 0 |
| pymypdf4llm | prompts--v2-04507615 | document-prefix-v1 | 5 | 28/40 | 28/40 | 25 | 3 | 2 | 3 | 7 | 0 |
| pymypdf4llm | prompts--v2-04507615 | system-v1 | 5 | 27/40 | 27/40 | 23 | 4 | 2 | 2 | 9 | 0 |

## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Abamectin_EN_Merck_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility.", "Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
  - Prediction: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility. Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Abamectin_EN_Merck_prompts--v2-04507615_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility.", "Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
  - Prediction: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility. Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Abamectin_EN_Merck_prompts--v2-04507615_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility.", "Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
  - Prediction: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility. Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Abamectin_EN_Merck_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.Following_Eye_Contact (WV)
  - GT: ["In case of contact, immediately flush eyes with plenty of water for at least 15 minutes.", "If easy to do, remove contact lens, if worn.", "Get medical attention."]
  - Prediction: ["Immediately flush eyes with plenty of water for at least 15 minutes.", "If easy to do, remove contact lens, if worn.", "Get medical attention."]
- World_First_Aid_Measures.First_Aid_Measures.Following_Ingestion (WV)
  - GT: ["If swallowed, DO NOT induce vomiting.", "Get medical attention.", "Rinse mouth thoroughly with water."]
  - Prediction: ["DO NOT induce vomiting.", "Get medical attention.", "Rinse mouth thoroughly with water."]
- World_First_Aid_Measures.First_Aid_Measures.Following_Inhalation (WV)
  - GT: ["If inhaled, remove to fresh air.", "If not breathing, give artificial respiration.", "If breathing is difficult, give oxygen.", "Get medical attention."]
  - Prediction: ["Remove to fresh air.", "If not breathing, give artificial respiration.", "If breathing is difficult, give oxygen.", "Get medical attention."]
- World_First_Aid_Measures.First_Aid_Measures.Following_Skin_Contact (WV)
  - GT: ["In case of contact, immediately flush skin with soap and plenty of water.", "Remove contaminated clothing and shoes.", "Get medical attention.", "Wash clothing before reuse.", "Thoroughly clean shoes before reuse."]
  - Prediction: ["Immediately flush skin with soap and plenty of water.", "Remove contaminated clothing and shoes.", "Get medical attention.", "Wash clothing before reuse.", "Thoroughly clean shoes before reuse."]
- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility.", "Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
  - Prediction: ["May cause an allergic skin reaction.", "Causes serious eye irritation.", "Harmful if inhaled.", "Suspected of damaging fertility. Suspected of damaging the unborn child.", "May cause damage to organs through prolonged or repeated exposure."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_CarbonDioxide_EN_Linde_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.Following_Inhalation (WV)
  - GT: ["Remove victim to uncontaminated area wearing self contained breathing apparatus.", "Keep victim warm and rested.", "Call a doctor.", "Perform cardiopulmonary resuscitation if breathing stopped."]
  - Prediction: ["Remove victim to uncontaminated area wearing self contained breathing apparatus. Keep victim warm and rested. Call a doctor. Perform cardiopulmonary resuscitation if breathing stopped."]
- World_First_Aid_Measures.First_Aid_Measures.Following_Skin_Contact (WV)
  - GT: ["In case of frostbite spray with water for at least 15 minutes.", "Apply a sterile dressing.", "Obtain medical assistance."]
  - Prediction: ["In case of frostbite spray with water for at least 15 minutes. Apply a sterile dressing. Obtain medical assistance."]
- World_First_Aid_Measures.First_Aid_Measures.General_Information (FP)
  - GT: []
  - Prediction: ["Remove victim to uncontaminated area wearing self contained breathing apparatus. Keep victim warm and rested. Call a doctor. Perform cardiopulmonary resuscitation if breathing stopped."]
- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation.", "Symptoms may include loss of mobility/consciousness.", "Victim may not be aware of asphyxiation.", "See section 11."]
  - Prediction: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation. Symptoms may include loss of mobility/consciousness. Victim may not be aware of asphyxiation."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_CarbonDioxide_EN_Linde_prompts--v2-04507615_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.Following_Inhalation (WV)
  - GT: ["Remove victim to uncontaminated area wearing self contained breathing apparatus.", "Keep victim warm and rested.", "Call a doctor.", "Perform cardiopulmonary resuscitation if breathing stopped."]
  - Prediction: ["Remove victim to uncontaminated area wearing self contained breathing apparatus. Keep victim warm and rested. Call a doctor. Perform cardiopulmonary resuscitation if breathing stopped."]
- World_First_Aid_Measures.First_Aid_Measures.Following_Skin_Contact (WV)
  - GT: ["In case of frostbite spray with water for at least 15 minutes.", "Apply a sterile dressing.", "Obtain medical assistance."]
  - Prediction: ["In case of frostbite spray with water for at least 15 minutes. Apply a sterile dressing. Obtain medical assistance."]
- World_First_Aid_Measures.First_Aid_Measures.General_Information (FP)
  - GT: []
  - Prediction: ["Remove victim to uncontaminated area wearing self contained breathing apparatus. Keep victim warm and rested. Call a doctor. Perform cardiopulmonary resuscitation if breathing stopped."]
- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation.", "Symptoms may include loss of mobility/consciousness.", "Victim may not be aware of asphyxiation.", "See section 11."]
  - Prediction: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation. Symptoms may include loss of mobility/consciousness. Victim may not be aware of asphyxiation."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_CarbonDioxide_EN_Linde_prompts--v2-04507615_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: fenced; schema errors: []

- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation.", "Symptoms may include loss of mobility/consciousness.", "Victim may not be aware of asphyxiation.", "See section 11."]
  - Prediction: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation.", "Symptoms may include loss of mobility/consciousness.", "Victim may not be aware of asphyxiation."]
- World_First_Aid_Measures.Treatment (FN)
  - GT: ["None."]
  - Prediction: []
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_CarbonDioxide_EN_Linde_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.Following_Inhalation (WV)
  - GT: ["Remove victim to uncontaminated area wearing self contained breathing apparatus.", "Keep victim warm and rested.", "Call a doctor.", "Perform cardiopulmonary resuscitation if breathing stopped."]
  - Prediction: ["Remove victim to uncontaminated area wearing self contained breathing apparatus.", "Keep victim warm and rested.", "Perform cardiopulmonary resuscitation if breathing stopped."]
- World_First_Aid_Measures.First_Aid_Measures.General_Information (FP)
  - GT: []
  - Prediction: ["Call a doctor."]
- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation.", "Symptoms may include loss of mobility/consciousness.", "Victim may not be aware of asphyxiation.", "See section 11."]
  - Prediction: ["Low concentrations of CO2 cause increased respiration and headache.", "In high concentrations may cause asphyxiation.", "Symptoms may include loss of mobility/consciousness."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Chlorine_EN_Hach_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.General_Information (WV)
  - GT: ["No hazards which require special first aid measures.", "Use first aid treatment according to the nature of the injury."]
  - Prediction: ["No hazards which require special first aid measures. Use first aid treatment according to the nature of the injury."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Chlorine_EN_Hach_prompts--v2-04507615_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: fenced; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.General_Information (WV)
  - GT: ["No hazards which require special first aid measures.", "Use first aid treatment according to the nature of the injury."]
  - Prediction: ["No hazards which require special first aid measures. Use first aid treatment according to the nature of the injury."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Chlorine_EN_Hach_prompts--v2-04507615_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.General_Information (WV)
  - GT: ["No hazards which require special first aid measures.", "Use first aid treatment according to the nature of the injury."]
  - Prediction: ["No hazards which require special first aid measures. Use first aid treatment according to the nature of the injury."]
- World_First_Aid_Measures.Symptoms (FN)
  - GT: ["See Section 11 for additional Toxicological Information."]
  - Prediction: []
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_Chlorine_EN_Hach_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.General_Information (WV)
  - GT: ["No hazards which require special first aid measures.", "Use first aid treatment according to the nature of the injury."]
  - Prediction: ["No hazards which require special first aid measures. Use first aid treatment according to the nature of the injury."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_DylonDishwasher_EN_Henkel_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.Following_Eye_Contact (WV)
  - GT: ["Rinse immediately with plenty of running water (for 10 minutes).", "Seek medical attention if necessary."]
  - Prediction: ["Rinse immediately with plenty of running water (for 10 minutes). Seek medical attention if necessary."]
- World_First_Aid_Measures.First_Aid_Measures.Following_Inhalation (WV)
  - GT: ["Move to fresh air.", "In case of breathing difficulties seek immediate medical advise."]
  - Prediction: ["Move to fresh air. In case of breathing difficulties seek immediate medical advise."]
- World_First_Aid_Measures.First_Aid_Measures.Following_Skin_Contact (WV)
  - GT: ["Rinse with water.", "Take off all clothing contaminated by the product."]
  - Prediction: ["Rinse with water. Take off all clothing contaminated by the product."]
- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["After inhalation: Irritation of the respiratory tract, coughing.", "Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "After skin contact: Temporary irritation of the skin (redness, swelling, burning).", "After eye contact: Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "After ingestion: Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting.", "Vomit may get into the lungs causing damage (aspiration)."]
  - Prediction: ["After inhalation: Irritation of the respiratory tract, coughing. Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "After skin contact: Temporary irritation of the skin (redness, swelling, burning).", "After eye contact: Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "After ingestion: Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting. Vomit may get into the lungs causing damage (aspiration)."]
- World_First_Aid_Measures.Treatment (WV)
  - GT: ["After inhalation: No special action.", "After skin contact: No special action.", "After eye contact: No special action.", "After ingestion: Do not induce vomiting.", "Single administration of a non-carbonated beverage (water or tea)."]
  - Prediction: ["After inhalation: No special action.", "After skin contact: No special action.", "After eye contact: No special action.", "After ingestion: Do not induce vomiting. Single administration of a non-carbonated beverage (water or tea)."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_DylonDishwasher_EN_Henkel_prompts--v2-04507615_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: fenced; schema errors: []

- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["After inhalation: Irritation of the respiratory tract, coughing.", "Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "After skin contact: Temporary irritation of the skin (redness, swelling, burning).", "After eye contact: Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "After ingestion: Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting.", "Vomit may get into the lungs causing damage (aspiration)."]
  - Prediction: ["After inhalation: Irritation of the respiratory tract, coughing. Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "After skin contact: Temporary irritation of the skin (redness, swelling, burning).", "After eye contact: Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "After ingestion: Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting. Vomit may get into the lungs causing damage (aspiration)."]
- World_First_Aid_Measures.Treatment (WV)
  - GT: ["After inhalation: No special action.", "After skin contact: No special action.", "After eye contact: No special action.", "After ingestion: Do not induce vomiting.", "Single administration of a non-carbonated beverage (water or tea)."]
  - Prediction: ["Do not induce vomiting.", "Single administration of a non-carbonated beverage (water or tea)."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_DylonDishwasher_EN_Henkel_prompts--v2-04507615_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: fenced; schema errors: []

- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["After inhalation: Irritation of the respiratory tract, coughing.", "Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "After skin contact: Temporary irritation of the skin (redness, swelling, burning).", "After eye contact: Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "After ingestion: Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting.", "Vomit may get into the lungs causing damage (aspiration)."]
  - Prediction: ["After inhalation: Irritation of the respiratory tract, coughing. Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "After skin contact: Temporary irritation of the skin (redness, swelling, burning).", "After eye contact: Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "After ingestion: Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting. Vomit may get into the lungs causing damage (aspiration)."]
- World_First_Aid_Measures.Treatment (WV)
  - GT: ["After inhalation: No special action.", "After skin contact: No special action.", "After eye contact: No special action.", "After ingestion: Do not induce vomiting.", "Single administration of a non-carbonated beverage (water or tea)."]
  - Prediction: ["After inhalation: No special action.", "After skin contact: No special action.", "After eye contact: No special action.", "After ingestion: Do not induce vomiting. Single administration of a non-carbonated beverage (water or tea)."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_DylonDishwasher_EN_Henkel_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.Symptoms (WV)
  - GT: ["After inhalation: Irritation of the respiratory tract, coughing.", "Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "After skin contact: Temporary irritation of the skin (redness, swelling, burning).", "After eye contact: Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "After ingestion: Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting.", "Vomit may get into the lungs causing damage (aspiration)."]
  - Prediction: ["Irritation of the respiratory tract", "coughing", "Inhalation of larger amounts may cause laryngospasm with shortness of breath.", "Temporary irritation of the skin (redness, swelling, burning).", "Moderate to strong irritation of the eyes (redness, swelling, burning, watering eyes).", "Ingestion may cause irritation of mouth, throat, digestive tract, diarrhea and vomiting.", "Vomit may get into the lungs causing damage (aspiration)."]
- World_First_Aid_Measures.Treatment (WV)
  - GT: ["After inhalation: No special action.", "After skin contact: No special action.", "After eye contact: No special action.", "After ingestion: Do not induce vomiting.", "Single administration of a non-carbonated beverage (water or tea)."]
  - Prediction: ["Do not induce vomiting.", "Single administration of a non-carbonated beverage (water or tea)."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_EthanolBio_EN_Roche_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.Symptoms (FP)
  - GT: []
  - Prediction: ["No information available."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_EthanolBio_EN_Roche_prompts--v2-04507615_document-prefix-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.Symptoms (FP)
  - GT: []
  - Prediction: ["No information available."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_EthanolBio_EN_Roche_prompts--v2-04507615_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: fenced; schema errors: []

- World_First_Aid_Measures.Symptoms (FP)
  - GT: []
  - Prediction: ["No information available."]
## pymupdf_World_First_Aid_Measures_google--gemma-4-e4b_zero-shot_SDS_EthanolBio_EN_Roche_system-v1.json

Conversion: {'converter': 'pymupdf', 'versions': {'pymupdf': '2.1'}, 'pipeline': 'plain-text-sort-false-v1'}; parse: ok; schema errors: []

- World_First_Aid_Measures.First_Aid_Measures.General_Information (WV)
  - GT: ["Do not leave the victim unattended."]
  - Prediction: ["Do not leave the victim unattended.", "The first aid procedure should be established in consultation with the doctor responsible for industrial medicine."]
- World_First_Aid_Measures.Symptoms (FP)
  - GT: []
  - Prediction: ["No information available."]
- World_First_Aid_Measures.Treatment (FN)
  - GT: ["The first aid procedure should be established in consultation with the doctor responsible for industrial medicine."]
  - Prediction: []