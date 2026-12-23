---
title: Diabetic ketoacidosis
icon: zap
order: 9
sheet: Endocrinology
chapters: 115, 113, 114
blurb: Definition, fluids, potassium, insulin, dextrose, precipitants, stopping the drip and high anion gap acidosis.
keywords: DKA ketoacidosis ketone betahydroxybutyrate BOHB insulin potassium HAGMA MUDPILES anion gap euglycemic HHS neutralising drip hypokalaemic acidosis
---

## Algorithm: diabetic ketoacidosis

:::flow DKA in the ED
> Rosen pp. 1551–1555; Tintinalli pp. 1435–1439. Order: fluid, potassium, insulin, dextrose, cause.
a @1,1-3 start | Suspected DKA | Glucose, **ketones**, venous gas, potassium | ECG at once, creatinine, urine | Look for the trigger
b @2,1-3 do | Fluid first | **1 L isotonic in the first hour** | Shock: as fast as possible | Child: 20 mL/kg
c @3,1-3 ask | Potassium?
d @4,1 danger | Under 3.3 | **Hold insulin** | Replace potassium first
e @4,2 do | 3.3 to 5.5 | Start insulin | Potassium in each litre, if passing urine
f @4,3 do | Over 5.5 | Start insulin | No potassium yet | Recheck in 2 h
g @5,1-3 do | Insulin 0.1 unit/kg/h IV | Glucose hourly, potassium 2-hourly | Aim: fall of 50–75 mg/dL each hour
h @6,1-3 do | Glucose reaches 250 | **Add 5% dextrose, do not stop insulin** | Halve the insulin rate
i @7,1-3 ask | Resolved? pH over 7.3, bicarbonate 18 or more, gap closed
j @8,2-3 ok | Yes, and eating | Long-acting insulin under the skin | Stop the drip 2 h later
k @8,1 danger | Not clearing | Check line and insulin | Look for sepsis | Other acid?
a -> b
b -> c
c -> d : Low
c -> e : Normal
c -> f : High
d -> g : When 3.3 or more
e -> g
f -> g
g -> h
h -> i
i -> j : Yes
i -> k : No
:::

### Why these steps

- **Why fluid first?** It restores the circulation, and lowers glucose by itself. {R 1554}
- **Why potassium before insulin?** Insulin drives potassium into cells. A low level can drop further and stop the heart. {R 1553, 1554}
- **Why keep insulin when glucose is normal?** Insulin stops ketone production. **Glucose corrects before the acidosis.** {R 1554} {T 1438}
- **Why no routine bicarbonate?** It worsens low potassium, delays ketone clearance and can worsen brain acidosis. {R 1555}

# Diagnosis

## Q: Define DKA. What level of beta-hydroxybutyrate is diagnostic?
sheet: Defination of DKA ; levels of betahydroxy buturate also asked
say: Diabetes, ketones and acidosis, all three. Beta-hydroxybutyrate of 3 mmol/L or more, with pH below 7.3 or bicarbonate below 18. Glucose is usually over 200 but may be normal.

| Letter | Current criterion | Older books |
| --- | --- | --- |
| **D: diabetes** | Glucose **200 mg/dL or more**, or known diabetes | Over 250 {T 1435} |
| **K: ketones** | **BOHB 3 mmol/L or more**, or urine ketones 2+ | Over 3 {T 1436} |
| **A: acidosis** | pH **under 7.3** or bicarbonate **under 18** | pH under 7.3, bicarbonate under 15 {T 1435} |

Current criteria: [U: ADA/EASD hyperglycaemic crisis consensus, 2024]. Rosen defines it as high glucose, high anion gap acidosis and raised ketoacids. {R 1543}

### Severity

| | Mild | Moderate | Severe |
| --- | --- | --- | --- |
| pH | 7.25–7.30 | 7.0–7.25 | **Under 7.0** |
| Bicarbonate | 15–18 | 10–15 | **Under 10** |
| Mind | Alert | Alert or drowsy | Stupor, coma |

{T 1435} The 2024 consensus adds BOHB over 6 mmol/L as severe. [U: ADA/EASD hyperglycaemic crisis consensus, 2024]

### BOHB levels

| mmol/L | Meaning |
| --- | --- |
| Under 0.6 | Normal [Std] |
| 0.6–1.5 | Ketosis, repeat [Std] |
| 1.5–3 | High risk of DKA [Std] |
| **3 or more** | **DKA range** {T 1436} |

- **Why blood and not urine?** The urine strip detects acetoacetate, **not beta-hydroxybutyrate**, the main ketone. It can be weak early, and seem to worsen as the patient improves. {R 1545} {T 1436}
- **Euglycaemic DKA:** glucose under 250. Think of **SGLT2 inhibitors**, pregnancy, starvation, alcohol, recent insulin. {T 1435} Start dextrose with the insulin. {R 1555}
- **Venous gas is enough.** Venous pH is about 0.03 lower than arterial. {R 1552} {T 1436}

## Q: What precipitates DKA?
sheet: Precipitant factors for dka
say: The five I's: Infection, Insulin missed, Infarction, Infant for pregnancy, and Intoxication or drugs. Infection and missed insulin are the commonest. About a quarter are new diabetics.

:::mnemonic 5 I’s | Look for the trigger in every patient
I | Infection | Pneumonia, urine, foot, sepsis
I | Insulin lack | Missed dose, pump blocked, new diabetes
I | Infarction | Heart, brain, bowel
I | Infant | Pregnancy
I | Intoxication | Alcohol, cocaine, steroids, thiazides, antipsychotics, SGLT2 inhibitors
:::

{R 1552} {T 1435}

**Others:** pancreatitis, GI bleed, pulmonary embolism, trauma, surgery, thyrotoxicosis, Cushing's. {T 1435}

**So every patient needs:** ECG, chest X-ray, urine, foot and perineal examination, pregnancy test, and lipase if there is abdominal pain. {R 1553} [Std]

**Trap:** fever is not caused by DKA itself, so look for infection. No fever does not exclude it. {R 1552} {T 1435} A raised white count alone reflects ketosis, not infection. {R 1553}

## Q: What are the clinical features of DKA?
sheet: Clinical features of dka
say: It develops over about a day. Polyuria and thirst come first, then vomiting, abdominal pain, dehydration, deep breathing with a fruity smell, and drowsiness.

| Mechanism | Feature |
| --- | --- |
| **High glucose** | Polyuria, thirst, blurred vision, weight loss |
| **Volume loss** | Tachycardia, low BP, dry mouth, poor skin turgor |
| **Acidosis** | **Kussmaul breathing**, vomiting, abdominal pain |
| **Ketones** | Fruity (acetone) breath |
| **High osmolality** | Drowsy, coma |
| **Low potassium** | Weakness, ileus, arrhythmia |

{R 1551, 1552} {T 1435, 1438}

- **Abdominal pain** occurs in about half, mostly children. In adults it more often means real abdominal disease. {R 1552} If it persists after acidosis clears, image. [Std]
- **Conscious level follows osmolality** (over 320), not pH. {T 1435} If drowsy with lower osmolality, look for another cause. [Std]

## Q: Signs and symptoms of DKA on examination
sheet: Signs and symptoms of dka
say: Symptoms: thirst, polyuria, vomiting, abdominal pain, weakness. Signs: tachycardia, dehydration, Kussmaul breathing, acetone breath and altered mind. Then I examine for the cause.

| Symptoms | Signs |
| --- | --- |
| Polyuria, polydipsia, polyphagia | Tachycardia, postural drop, low BP |
| Nausea, vomiting | Dry mucosa, poor turgor |
| Abdominal pain | Soft tender abdomen, ileus |
| Weakness, weight loss | **Deep, sighing breathing** |
| Blurred vision | Acetone breath |
| Confusion | Low GCS; normal or low temperature |

{R 1552} {T 1435}

**Danger signs:** GCS under 12, systolic under 90, potassium under 3.5, pH under 7.0, SpO₂ under 92%. These need ICU. [Std]

**DKA or HHS?** {R 1552, 1556} {T 1436}

| | DKA | HHS |
| --- | --- | --- |
| Patient | Younger, type 1 | Older, type 2 |
| Onset | About a day | Days to weeks |
| Glucose | Over 250 | Over 600 |
| pH | Under 7.3 | Over 7.3 |
| Ketones | High | Little or none |

# Acid–base

## Q: What are the causes of high anion gap metabolic acidosis?
sheet: Causes of HAGMA
say: MUDPILES. Lactic acidosis is the commonest, about half of cases. Anion gap is sodium minus chloride plus bicarbonate, normal around 12.

:::mnemonic MUDPILES | Rosen p. 1521
M | Methanol | Visual loss, high osmolar gap
U | Uraemia | Creatinine
D | DKA, alcoholic ketoacidosis | Ketones
P | Paraldehyde, polyethylene glycol, paracetamol | Drug history
I | Iron | Also isoniazid
L | Lactate | Sepsis, shock, seizure, metformin
E | Ethylene glycol | Kidney failure, oxalate crystals
S | Salicylates | Mixed respiratory alkalosis
:::

{R 1521} Clues: [Std].

- **Anion gap** = Na − (Cl + HCO₃). Rosen takes **over 15** as raised. {R 1517, 1521}
- **Low albumin hides a gap:** add 2.5 for each 1 g/dL below 4. [Std]
- **Delta gap** = rise in gap − fall in bicarbonate. Over +6 means an added metabolic alkalosis; under −6, an added normal-gap acidosis. {R 1552}
- **Osmolar gap over 10** suggests a toxic alcohol. A normal one does not exclude it. {R 1520}
- **Expected PaCO₂** = 1.5 × HCO₃ + 8 (± 2). {R 1552}

## Q: What are the causes of hypokalaemic metabolic acidosis?
sheet: Causes of hypokalemic metabolic acidosis
say: Diarrhoea, renal tubular acidosis types 1 and 2, acetazolamide, ureteric diversion into bowel, and DKA under treatment. Low potassium normally goes with alkalosis, so this pair is a short list.

| Cause | Clue |
| --- | --- |
| **Diarrhoea**, laxatives, fistula | Commonest; urine anion gap **negative** |
| **Type 1 (distal) RTA** | Urine pH **over 5.5**, kidney stones |
| **Type 2 (proximal) RTA** | Fanconi, myeloma, tenofovir |
| **Acetazolamide, topiramate** | Drug history |
| **Ureterosigmoidostomy** | Past surgery |
| **DKA**, especially on insulin | Ketones, high gap |
| **Toluene** (glue sniffing) | Young, severe weakness |

{T 76} DKA, RTA and diarrhoea: {R 1528}. Clues and toluene: [Std].

- **Type 4 RTA gives high potassium**, not low. {R 1526}
- **Urine anion gap** = Na + K − Cl. Negative: gut loss. Positive: kidney. [Std]
- **Treatment order: potassium first, then bicarbonate.** Bicarbonate pushes potassium into cells. [Std]

# Treatment

## Q: How do you manage DKA?
sheet: Management of dka
say: Five things in order: fluid, potassium, insulin, dextrose when glucose reaches 250, and treat the trigger. I check glucose hourly and potassium and gas every 2 hours.

1. **ABC, monitor, two IV lines, ECG.** Avoid intubation if possible: no ventilator easily matches the patient's own breathing. If unavoidable, set a high rate. {R 1553}
2. **Fluid:** 1 L isotonic in the first hour. {R 1554}
3. **Potassium** {R 1554}:

| Level | Action |
| --- | --- |
| **Under 3.3** | **No insulin.** Give 10–20 mEq/h with ECG monitoring until 3.3 or more {R 1554} {T 1438} |
| **3.3–5.5** | ==20–40 mEq in each litre==, with insulin, if passing urine |
| **Over 5.5** | No potassium. Insulin. Recheck in 2 h |

4. **Insulin:** ==regular insulin 0.1 unit/kg/h IV==. No bolus needed. {R 1554}
5. **Dextrose:** add at 250 mg/dL. {T 1438} Rosen uses 250–300. {R 1554}
6. **Trigger:** antibiotics, ECG, and so on. {R 1553}
7. **Magnesium** 1–3 g if low. **Phosphate** only if under 1.0 mg/dL. {R 1554, 1555}
8. **Bicarbonate:** not routine. {R 1555} Consider if pH is **under 7.0**. [U: ADA/EASD hyperglycaemic crisis consensus, 2024]
9. **ICU** if severe; most need admission. {R 1555}

### Monitor {T 1436, 1438}
Glucose hourly. Potassium, gas and anion gap every 2 h. Urine output, GCS.

### Complications {R 1555}
- **Low potassium, low glucose:** from treatment
- **Cerebral oedema:** mostly children, 6–10 h into treatment. Headache, drowsiness, slow pulse. ==Mannitol 0.5–1 g/kg== or 3% saline at once. {R 1554, 1555} Dose: [Std]
- Lung oedema, thrombosis, high-chloride acidosis

:::check Potassium cut-off
Rosen starts insulin at 3.3 {R 1554}. Tintinalli’s text says 3.5, and its figure 3.3 {T 1437, 1438}. The 2024 consensus uses 3.5 [U: ADA/EASD hyperglycaemic crisis consensus, 2024]. Say “at least 3.3, and I prefer 3.5”.
:::

## Q: What is the fluid of choice for resuscitation?
sheet: Fluid of choice for resuscitation
say: Isotonic crystalloid. Normal saline is traditional; Ringer's lactate or another balanced fluid is now preferred because it avoids high-chloride acidosis. One litre in the first hour.

| Time | Fluid |
| --- | --- |
| **First hour** | ==1 L, or 15–20 mL/kg== {R 1554} {T 1438} |
| **1–3 h** | Second litre {R 1554} |
| **Then** | 250–500 mL/h. **0.45% saline** if corrected sodium is normal or high; 0.9% if low {T 1438} |
| **Glucose 250** | 5% dextrose in 0.45% saline {T 1438} |

- **Deficit:** 3–5 L in severe adult DKA by Rosen {R 1554}, about 100 mL/kg by Tintinalli. {T 1437}
- **Balanced or saline?** Both books accept either. {R 1554} {T 1438} The newer consensus prefers balanced, as acidosis clears faster. [U: ADA/EASD hyperglycaemic crisis consensus, 2024]
- **Is the potassium in Ringer's a worry?** No. It is only 4–5 mEq/L. [Std]
- **Heart or kidney failure, elderly:** 250–500 mL at a time, reassess with ultrasound. {R 1553} [Std]
- **Corrected sodium:** add 1.6 for each 100 mg/dL of glucose above 100. {R 1553} Tintinalli says 2.4 is more accurate at high glucose. {T 1436}

## Q: How fast should glucose fall?
sheet: Goals for glucose level decrement hrly
say: 50 to 75 mg/dL each hour. When it reaches 250 I add dextrose and hold it between 150 and 200 until the ketosis clears.

| Measure | Target |
| --- | --- |
| **Glucose** | Falls **50–75 mg/dL/h** {T 1438} |
| **BOHB** | Falls 0.5 mmol/L/h [Std] |
| **Bicarbonate** | Rises 3 mmol/L/h [Std] |
| **pH** | Rises at least 0.03/h {T 974} |
| **Hold glucose at** | 150–200 mg/dL until resolved {T 1438} |

- **Too fast:** water moves into the brain and may cause cerebral oedema; potassium and glucose may crash. {T 1437, 1438}
- **Too slow:** check fluids, insulin line and infection. {T 1438}

## Q: What dose of insulin do you start, and what if glucose does not come down?
sheet: Insulin dose what to start and what can be done if glucose is not coming down(check for insulin wheather it is working or denatured)
say: Regular insulin 0.1 unit/kg/h. If glucose does not fall by 10% or 50 mg/dL in the first hour, I first check the patient's fluid, then the line, pump and insulin vial, then increase the dose.

**Start:** ==regular insulin 0.1 unit/kg/h==, for example 50 units in 50 mL saline, 1 unit/mL. {R 1554} Mixing: [Std]

Tintinalli also allows 0.14 unit/kg/h with no bolus. {T 1438}

### If glucose is not falling
1. **Fluid:** is the patient still dry? Commonest reason. {T 1438}
2. **Line:** disconnected, kinked, leaking into tissue? Is the pump rate right? [Std]
3. **Insulin:** is it right, in date, kept cold, never frozen or left in heat? Regular insulin should be **clear**: throw it away if cloudy or clumped. Make a **new syringe from a new vial**. [Std]
4. **Tubing:** insulin sticks to plastic. Flush 20 mL through the line before starting. [Std]
5. **Dextrose** running by mistake, or drugs mixed in it? [Std]
6. **Patient:** infection is the main cause of true non-response, 1–2% of cases. {T 1438} Also steroids, pregnancy, obesity. {R 1555} [Std]
7. **Then raise the dose:** ==bolus 0.14 unit/kg and continue==, or increase by 1 unit/h {T 1438}, or double the rate. {T 974}

**Test the acid too.** If glucose falls but acidosis does not, look for sepsis, lactate, toxic alcohol or high chloride from saline. {R 1552} [Std]

**Mild DKA:** rapid-acting insulin under the skin, 0.3 unit/kg then 0.2 unit/kg every 2 h, is as good if closely watched. {T 1439}

## Q: When do you start the neutralising drip, and why?
sheet: When to start neutralising drip and what is the rationale of this
say: When glucose reaches about 250, I add 5% dextrose and carry on with insulin at a lower rate. The insulin is for the ketones, and the dextrose is to prevent hypoglycaemia while it works.

“Neutralising drip” means dextrose fluid with insulin to cover it. In practice, one bag of 5% dextrose with regular insulin at about 1 unit for each 2–4 g of glucose, or dextrose and an insulin pump side by side. [Std]

**When**
- Glucose falls to **250** {T 1438}; Rosen allows 250–300. {R 1554}
- **Euglycaemic DKA: from the start** of insulin. {R 1555}

**What**
- ==5% dextrose in 0.45% saline, 150–250 mL/h==, with potassium. {T 1438} Rate: [Std]
- Lower insulin to ==0.02–0.05 unit/kg/h==. {T 1438}
- Aim for glucose 150–200. Use 10% dextrose if it drops lower. {T 1438}

**Why**
1. **Glucose falls to normal hours before ketones clear.** {T 1438}
2. **Only insulin stops ketone production.** Stop it, and acidosis returns. {R 1554}
3. **Dextrose prevents hypoglycaemia** and a rapid fall in osmolality, which can swell the brain. {R 1555}

## Q: When do you start subcutaneous insulin, and why overlap?
sheet: When to start subcutenous insulin and rationale behind this
say: When DKA has resolved and the patient can eat. I give long-acting insulin under the skin and keep the drip running for 2 more hours, because IV insulin is gone within minutes.

**Resolved means** glucose under 200 and any two of: bicarbonate 18 or more, venous pH over 7.3, normal anion gap; **and** able to eat. {T 1437, 1438} BOHB under 0.6 is the best single marker. [Std]

:::check Bicarbonate for resolution
Tintinalli gives 18 or more in one place {T 1437}, and over 15 in another {T 1438}. Use **18**, which matches the current consensus.
:::

**How**
1. Give ==long-acting insulin== under the skin (glargine) before a meal. {T 1439}
2. **Keep the drip for 2 h more**; Tintinalli allows 2–4 h. {T 1439}
3. Add rapid-acting insulin with meals. {T 1439}
4. **Dose:** restart the usual dose. **New diabetic: 0.5–0.8 unit/kg/day**, half as long-acting. {T 1439} [Std]

**Why overlap?** IV insulin has a half-life of only 3–10 minutes. {R 1554} Long-acting insulin takes 3–4 h to begin. {R 1548} A gap with no insulin brings the ketoacidosis back within an hour. {T 1439}

**Why not earlier?** The dry, shocked patient absorbs insulin from under the skin poorly. {R 1554}

**Do not switch on glucose alone.** The gap must be closed. {T 1438}
