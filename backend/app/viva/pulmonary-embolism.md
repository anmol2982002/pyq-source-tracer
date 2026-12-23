---
title: Pulmonary embolism and VTE
icon: droplet
order: 3
sheet: Pulmonary embolism and VTE
chapters: 74, 111
blurb: Pretest probability, Wells scores, ECG and echo signs, risk classes, anticoagulants and thrombolysis.
keywords: PE DVT VTE Wells PERC Geneva D-dimer CTPA heparin alteplase bivalirudin McConnell S1Q3T3 massive submassive YEARS
---

## Algorithm: suspected PE

:::flow Suspected PE: diagnose
> Rosen Fig. 74.8, p. 1032, with PERC from p. 1033 and empirical anticoagulation from p. 1037.
a @1,1-3 start | Breathless, chest pain or syncope, not explained | Oxygen to keep SpO₂ over 90% | ECG, chest X-ray, bedside echo
b @2,1-3 ask | Shock or arrest? | Pressure under 90, or a fall of over 40
c @3,1 danger | Unstable | Bedside echo and leg ultrasound | Big right ventricle or a DVT: **treat now**
d @3,2 do | Stable, high probability | Gestalt over 40% or Wells over 6 | **Anticoagulate first** if unwell and no contraindication
e @3,3 do | Stable, low or intermediate probability | Low and all 8 PERC items clear: stop here | Otherwise send D-dimer
f @4,2 do | CT pulmonary angiogram | V/Q if contrast is unsafe and the X-ray is normal
g @4,3 ok | D-dimer below the cut-off | PE excluded
h @5,1-2 danger | PE confirmed | Go to the treatment chart
i @5,3 ok | Scan negative | PE excluded, unless probability was high: then leg ultrasound
a -> b
b -> c : Yes
b -> d : No
b -> e : No
c -> h
d -> f
e -> g : Negative
e -> f : Positive
f -> h : Clot seen
f -> i : No clot
:::

:::flow Confirmed PE: treat by risk
> Rosen Table 74.7 and Fig. 74.11, pp. 1037–1038.
a @1,1-3 start | PE confirmed | Pressure, right ventricle, troponin, BNP, lactate
b @2,1 ok | **Low risk** | Stable, normal right ventricle and troponin | DOAC
c @2,2 do | **Intermediate risk** | Stable, but right ventricle strained or troponin raised | DOAC or heparin | Call the PE team
d @2,3 danger | **High risk** | Under 90 for 15 min, vasopressors or arrest | IV heparin | Norepinephrine, fluid 250–500 mL only
e @3,1 ok | Home if criteria are met | Review within 7 days
f @3,2 do | Monitored bed or ICU | No routine full-dose lysis | If pressure falls, treat as high risk
g @3,3 ask | Absolute contraindication to lysis?
h @4,3 danger | None: **alteplase 100 mg over 2 h** | Arrest: 50 mg bolus, CPR for at least 60 min
i @4,2 danger | Contraindicated, or lysis failed | Catheter or surgical embolectomy | ECMO as a bridge
a -> b
a -> c
a -> d
b -> e
c -> f
d -> g
g -> h : No
g -> i : Yes
h -> i : Failed
f ~> g
:::

### Why these steps

- **Little fluid.** An overfilled right ventricle pushes the septum into the left ventricle and output falls. {R 1037}
- **Avoid intubation.** Positive pressure lowers preload and can cause arrest. If you must, start vasopressors first. {R 1037}
- **Norepinephrine first.** It supports coronary flow to the strained right ventricle. {R 1037} [Std]
- **Clot size does not set the risk.** Haemodynamics and right ventricular function do. {R 1036}

# Diagnosis

## Q: What is pretest probability, and why do we need it?
sheet: Pre test probablity
say: It is my estimate, before testing, of how likely PE is. It decides whether to stop, send a D-dimer, or go straight to a scan.

- **Three ways to estimate it:** gestalt, Wells, revised Geneva. An experienced clinician’s gestalt is the most accurate. {R 1033}
- **Why it matters:** the same result means different things in different patients. A negative CTPA has a negative predictive value of only about **60%** when pretest probability is high. {R 1034}
- **Test threshold:** below about 2% probability, testing does more harm than good. {R 1033}

| Probability | Gestalt | Do |
| --- | --- | --- |
| Very low | Low, **and** all 8 PERC items clear | No test {R 1033, 1034} |
| Low or intermediate | Under 40% | D-dimer {R 1032, 1034} |
| High | Over 40% | Scan, whatever the D-dimer {R 1032} |

:::mnemonic HAD CLOTS | PERC: PE is excluded only if all eight are absent, and gestalt is low
H | Hormone use | Oestrogen
A | Age | 50 or over
D | DVT or PE before |
C | Coughing blood |
L | Leg swelling | One-sided
O | Oxygen | 94% or less
T | Tachycardia | 100 or more
S | Surgery or trauma | Within 4 weeks
:::

{R 1034} {T 394}

**D-dimer cut-offs:** 500 ng/mL; over 50 years use **age × 10**; if probability is low, 1000 is acceptable. {R 1034}

## Q: Give the Wells score for PE
sheet: Welles scoring
say: Seven items. DVT signs and “PE most likely” score 3 each; heart rate, immobility and previous clot 1.5 each; haemoptysis and cancer 1 each.

| Feature | Points |
| --- | --- |
| Clinical signs of DVT | **3** |
| Alternative diagnosis less likely than PE | **3** |
| Heart rate over 100 | **1.5** |
| Surgery or immobilisation within 4 weeks | **1.5** |
| Previous DVT or PE | **1.5** |
| Haemoptysis | **1** |
| Active cancer, treated within 6 months or palliative | **1** |

{R 1033}

| Total | Three-tier probability | PE found in |
| --- | --- | --- |
| Under 2 | Low | 3.4% |
| 2–6 | Intermediate | 27.8% |
| Over 6 | High | 78.4% |

{R 1033} {T 394}

**Weakness:** “alternative less likely” is subjective, yet carries most of the score’s power. {R 1033}

:::check A slip in the book
The footnotes to Rosen’s PE score tables say “probability of deep vein thrombosis” {R 1033}. They mean **pulmonary embolism**. The DVT score is a separate table.
:::

## Q: What is the modified Wells score?
sheet: Modified wells criteria
say: The items are the same but there are two groups, not three. Four or less means PE unlikely, so send a D-dimer. More than 4 means PE likely, so go to CTPA.

| Version | Unlikely | Likely |
| --- | --- | --- |
| **Modified (two-tier)**, same points | 4 or less | Over 4 {T 394, 396} |
| **Simplified**, 1 point for each item | 0–1 | 2 or more [Std] |
| Rosen’s two-tier version | 0–6, “non-high” | Over 6 {R 1033} |

*Why modify it?* The ED decision is binary, D-dimer or scan, so two tiers fit better. {R 1033}

*Which to quote?* Say 4, which is what most guidelines and examiners use [Std]. Add that Rosen accepts D-dimer up to 6. {R 1032}

### Do not confuse it with Wells for DVT {T 394}

- **1 point each:** active cancer; leg paralysis or plaster; bedridden over 3 days or surgery within 12 weeks; tenderness along the deep veins; whole leg swollen; calf over 3 cm larger; pitting oedema in that leg; collateral veins; previous DVT (modified version).
- **Minus 2:** another diagnosis at least as likely.
- **2 or more:** DVT likely, so ultrasound. **1 or less:** D-dimer first.

## Q: What are the signs of PE on ECG, chest X-ray and POCUS?
sheet: Signs of pulmonary embolism on ecg/ xray chest/ and pocus
say: Sinus tachycardia is the commonest ECG finding. The X-ray is often near normal. On echo I look for a dilated right ventricle, and in the legs for a vein that will not compress.

### ECG {R 1032}

- **Sinus tachycardia:** the commonest
- **T inversion V1–V4**
- **S1Q3T3** (McGinn-White)
- **Right bundle branch block**, incomplete or complete
- Others: right axis, P pulmonale, new atrial fibrillation [Std]

Any one of the strain signs roughly doubles the probability of PE. *Reason:* sudden pressure load on the right ventricle. A change from narrow tachycardia to right bundle branch block warns of collapse. {R 1032, 1036}

### Chest X-ray

- **Main use:** to find another cause, such as pneumonia, pneumothorax or failure {R 1032}
- **Non-specific:** atelectasis, small effusion, raised hemidiaphragm {T 391} [Std]
- **Hampton’s hump:** a pleural-based wedge, meaning infarction {R 1032}
- **Westermark’s sign:** a dark area beyond the block, from lost blood flow. Both classic signs occur in under 5% {T 391}
- **The clue:** hypoxia with clear lungs and a clear film {T 391}

### POCUS

| View | Look for |
| --- | --- |
| Heart | Right ventricle as large as the left or larger, in diastole {R 1033} |
| | Septum bowing to the left, the “D-shaped” ventricle {R 1024, 1036} |
| | **McConnell’s sign:** free wall still, apex moving [Std] |
| | TAPSE under 17 mm {R 948} |
| | Clot in transit in the right heart {R 1040} |
| | Dilated inferior vena cava with little collapse [Std] |
| Leg veins | A femoral or popliteal vein that does not compress. With PE symptoms, this **is** the diagnosis {R 1026, 1032} |
| Lung | Usually normal sliding with an A profile; sometimes small peripheral wedges [Std] |

:::alert Limits
A normal echo does not exclude PE. [Std] Many patients with PE have no DVT on ultrasound, so a negative leg scan does not exclude it either. {R 1032}
:::

## Q: What are the risk factors for PE?
sheet: Risk factors for pulmonary embolism
say: Virchow’s triad: stasis, vessel injury, hypercoagulability. Recent surgery under general anaesthesia, trauma, previous clot, cancer, immobility and oestrogen matter most. Half have no risk factor.

| Stasis | Vessel injury | Hypercoagulable |
| --- | --- | --- |
| Limb or whole-body immobility | Surgery within 4 weeks, especially with general anaesthesia | Active cancer |
| Long travel (minimal risk) | Trauma within 4 weeks | Pregnancy and after delivery |
| Heart failure, obesity [Std] | Central line [Std] | Oestrogen |
| | Previous DVT | Thrombophilia; antiphospholipid and nephrotic syndromes [Std] |

{R 1024}; the triad grouping is standard teaching. [Std]

- **Strongest in ED patients:** one swollen leg, recent surgery with general anaesthesia, haemoptysis, older age, low SpO₂. {R 1024}
- **Not significant in ED studies:** smoking, family history, inactive cancer. {R 1024}
- **Unprovoked clot:** hidden cancer shows itself within a year in 4–11%. {R 1023}

# Severity and treatment

## Q: Classify PE as mild, moderate and severe
sheet: Classification - mild/ moderate / severe pulmonary embolism
say: By haemodynamics and the right ventricle, not by clot size. Low risk, intermediate or submassive, and high risk or massive.

| | Low (mild) | Intermediate (submassive) | High (massive) |
| --- | --- | --- | --- |
| Blood pressure | Normal | Normal | Under 90 for 15 min, **or** a fall over 40, **or** vasopressors, **or** pulse under 40 |
| Right ventricle | Normal | Strained on echo or CT | Strained |
| Troponin, BNP | Normal | Either may be raised | Raised |
| Early mortality | Under 1–3% | 3–15% | 15–50% |
| Treatment | DOAC, often at home | Anticoagulate, monitor | Lysis or embolectomy, ICU |

{R 1036, 1037}

- **Subdivide intermediate:** *intermediate-high* has both right ventricular strain and raised troponin; *intermediate-low* has one or neither, with a raised PESI. {R 1036} [Std]
- **Simplified PESI**, 1 point each: age over 80, cancer, chronic heart or lung disease, pulse 110 or more, systolic under 100, SpO₂ under 90%. **Zero is low risk.** {T 398}
- **Early warning in a “stable” patient:** lactate 2 mmol/L or more, syncope, rising shock index. {R 1032, 1036, 1037}

:::update New categories in 2026
The 2026 AHA/ACC guideline uses A to E: A no symptoms, B symptoms with a low score, C raised severity score, D early failure (brief hypotension or normotensive shock), E cardiopulmonary failure. C to E are admitted. [U: AHA/ACC acute PE guideline, 2026]
:::

## Q: How do you manage pulmonary embolism?
sheet: Management of pulmonary embolism
say: Support oxygen and pressure, anticoagulate early, classify risk, then add reperfusion only for high-risk patients or those who deteriorate.

1. **Oxygen** to keep SpO₂ above 90%. *Reason:* hypoxia constricts lung vessels further. Avoid intubation if you can. {R 1037}
2. **Pressure:** one bolus of 250–500 mL, then ==norepinephrine==. Add dobutamine only with it. {R 1037}
3. **Anticoagulate.** Before the scan if probability is high with instability, syncope, hypoxaemia or right heart strain. {R 1037}
4. **Stratify** with pressure, echo or CT, and troponin. {R 1037}
5. **Reperfuse** high risk: systemic lysis; catheter or surgical embolectomy if lysis is contraindicated or fails; ECMO as a bridge. {R 1037, 1038, 1040}
6. **Filter** in the vena cava only when anticoagulation is absolutely contraindicated, or when another clot from a large proximal DVT would be fatal. {R 1040}

### Special groups

| Patient | Choose | Why |
| --- | --- | --- |
| Most patients | Apixaban or rivaroxaban | As fast as LMWH, no monitoring {R 1037} |
| Pregnant | LMWH twice daily | DOACs untested {R 1037} |
| Creatinine clearance under 30 | Unfractionated heparin | Others accumulate {R 1037, 1039} |
| Lysis or surgery possible | Unfractionated heparin | Short half-life, reversible {R 1039} |
| Antiphospholipid syndrome | LMWH, then warfarin | DOACs less reliable {R 1037} [Std] |
| Past HIT | Fondaparinux, argatroban or DOAC | Avoids heparin {R 1039} |
| Lone subsegmental clot, no DVT, no risk | May withhold and watch | Often a false positive {R 1034, 1039} |

**Who can go home?** Normal vital signs, no right heart strain, normal troponin, no major heart disease, clearance over 30, low bleeding risk, no iliofemoral DVT, and support at home. {R 1039}

**How long?** At least 3 months. Longer if unprovoked or the cause persists. [Std]

## Q: Anticoagulants in PE: heparin, its dose, and bivalirudin
sheet: Short viva on anticoagulant/ dose of unfractionated heparin / bivalirudin in pulmonary embolism
say: Unfractionated heparin 80 units/kg bolus, then 18 units/kg/hour, adjusted to aPTT 1.5 to 2.5 times normal. DOACs are first line in stable patients. Bivalirudin is reserved for heparin-induced thrombocytopenia.

*Why anticoagulate:* it does not dissolve the clot. It stops growth and recurrence while the body’s own fibrinolysis works. {T 397}

| Drug | Dose | Notes |
| --- | --- | --- |
| **Unfractionated heparin** | ==80 U/kg IV, then 18 U/kg/h== | aPTT 6-hourly, target 1.5–2.5 times control [Std]. For renal failure, or before lysis {R 1029} {T 397} |
| **Enoxaparin** | ==1 mg/kg SC 12-hourly==, or 1.5 mg/kg daily | Avoid under 30 mL/min {R 1029} |
| **Fondaparinux** | 5 mg under 50 kg, 7.5 mg for 50–100 kg, 10 mg over 100 kg, SC daily | Not in renal failure {T 397} |
| **Rivaroxaban** | ==15 mg twice daily for 21 days, then 20 mg daily==, with food | No heparin lead-in {T 397} |
| **Apixaban** | ==10 mg twice daily for 7 days, then 5 mg twice daily== | No heparin lead-in {R 1029} |
| **Dabigatran** | 150 mg twice daily | Needs 5–10 days of heparin first {T 397} |

:::check Wrong rivaroxaban dose in Rosen
Rosen’s table prints rivaroxaban as **5 mg** twice daily for 21 days {R 1029}. This is a misprint. The correct starting dose is **15 mg** {T 397}.
:::

### Bivalirudin

- **What:** a direct thrombin inhibitor. It blocks free **and** clot-bound thrombin and needs no antithrombin. {T 348} [Std]
- **In PE:** not a routine drug, and Rosen’s PE chapter does not list it. Use it when heparin cannot be given: HIT, especially if critically ill or a procedure is planned. {R 1493}
- **Dose in HIT:** ==about 0.15 mg/kg/h IV, no bolus==, to aPTT 1.5–2.5 times baseline. Reduce in renal failure. [Std]
- **Not** the PCI dose, which is 0.75 mg/kg then 1.75 mg/kg/h. {T 345}
- **Argatroban** is the alternative: 2 µg/kg/min, 0.5–1.2 if the liver is failing or the patient is critically ill. {R 1493} *Pearl:* argatroban is cleared by the liver, bivalirudin mostly by enzymes and partly by the kidney. [Std]

### Reversal

| Drug | Antidote |
| --- | --- |
| Heparin | Protamine, 1 mg per 100 U [Std], full effect |
| LMWH | Protamine, only about 50% {R 1039} |
| Rivaroxaban, apixaban | Andexanet alfa, or 4-factor PCC 50 U/kg {R 1039} |
| Dabigatran | Idarucizumab {R 1029} |
| Warfarin | Vitamin K with 4-factor PCC, or plasma {R 1029} |
| Bivalirudin | None. Stop it: half-life about 25 min [Std] |

## Q: Indications and contraindications for thrombolysis in PE
sheet: Indication and contraindication of throbolysis
say: Definite indication: high-risk PE with shock, or cardiac arrest from PE. Not for low risk. In intermediate risk, only if the patient is deteriorating and bleeding risk is low.

| Risk | Lyse? | Reason |
| --- | --- | --- |
| High, or arrest due to PE | **Yes** | Untreated mortality is highest {R 1036, 1039, 1040} |
| Intermediate | **Not routinely** | PEITHO: less collapse, no fewer deaths, more brain haemorrhage {R 1039, 1040} |
| Low, or DVT alone | **No** | Bleeding risk with no gain {R 1040} |

| Absolute contraindications | Relative contraindications |
| --- | --- |
| Any haemorrhagic stroke | Age over 75, dementia |
| Ischaemic stroke within 1 year | Any stroke; TIA within 30 days |
| Intracranial metastasis | Any metastatic cancer |
| Active bleeding; GI bleed within 30 days | Past GI bleed; haematuria |
| Head injury with loss of consciousness, 7 days | Recent fracture, or a fall with head strike |
| Chest, abdominal, skull or spinal surgery, 14 days | Surgery 30–60 days ago; orthopaedic surgery |
| Intraocular haemorrhage | Clopidogrel or similar drug |
| Liver failure with INR over 1.7 | INR over 1.7 from warfarin |
| Bacterial endocarditis; large pericardial effusion; pregnancy | Recent dental extraction |

{R 1038, 1039}

:::tip Say this
In a patient dying of PE, contraindications become relative. [Std] Discuss with the PE response team, and think of catheter or surgical embolectomy first.
:::

**Risk to quote:** major bleeding 9–22%, intracranial 1.5–3%, highest over 65 years. {R 1040}

## Q: Which thrombolytic do you use in PE, and at what dose?
sheet: Doc for thromobolysis with dose
say: Alteplase, 100 mg intravenously over 2 hours. In cardiac arrest, a 50 mg bolus, with CPR continued for at least 60 minutes.

| Situation | Drug and dose |
| --- | --- |
| **Standard** | ==Alteplase 100 mg over 2 h==, given as 10 mg bolus then 90 mg {R 1039} {T 397} |
| **Too unstable to wait** | Alteplase 50 mg bolus, repeat after 15 min {R 1039} |
| **Cardiac arrest** | Alteplase or tenecteplase 50 mg bolus {R 1040} |
| **Tenecteplase** | Single bolus by weight, 30–50 mg {R 1039} {T 1502} |
| **Reteplase** | 10 U over 2 min, repeat at 30 min {R 1039} |
| **Streptokinase** | 250,000 U, then 100,000 U/h for 1–3 days {T 1501}; 24 h is usual in PE [Std] |
| **Catheter-directed** | 4–24 mg over 12–24 h {R 1040} |
| **Reduced dose** | Alteplase 25–50 mg over 2 h; promising, not yet standard {R 1039, 1040} |

- **Heparin:** stop it before lysis. {R 1039} Restart without a bolus when aPTT is under twice normal. [Std]
- **Watch:** pressure, oxygen need, neurology, puncture sites. Repeat the echo. [Std]
- **Failed:** still in shock, so go to embolectomy or ECMO. {R 1037}
