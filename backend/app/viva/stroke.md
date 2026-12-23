---
title: Stroke and TIA
icon: brain
order: 7
sheet: Stroke
chapters: 87, 15
blurb: Mimics, time windows, FAST, ROSIER, NIHSS, ASPECTS, thrombolysis, care after lysis, TIA, haemorrhage and nystagmus.
keywords: CVA NIHSS alteplase tenecteplase thrombectomy TIA ABCD2 ASPECTS ROSIER FAST HINTS intracerebral haemorrhage ICH aphasia
---

## Algorithm: suspected acute stroke

:::flow Acute stroke in the ED
> Rosen pp. 1230–1242. Last known well sets the clock, not the time of discovery.
a @1,1-3 start | Sudden focal deficit | Airway, SpO₂, **glucose** | **Last known well** | NIHSS, IV line, stroke call
b @2,1-3 do | Plain CT within 20–25 minutes | CT angiogram in the same visit | Do not wait for other blood results
c @3,1-3 ask | Blood on CT?
d @4,1 danger | Haemorrhage | Reverse anticoagulant | Systolic to about 140 | Neurosurgeon, ICU
e @4,3 ask | No blood: disabling and within 4.5 h? | No contraindication
f @5,3 do | Yes: thrombolyse | BP under 185/110 first | **Tenecteplase 0.25 mg/kg, or alteplase 0.9 mg/kg**
g @5,2 note | No, or over 4.5 h | Advanced imaging if selected | Otherwise aspirin, BP allowed up to 220/120
h @6,2-3 ask | Large vessel blocked, within 24 h?
i @7,3 ok | Yes: thrombectomy | Do not wait to see if lysis works
j @7,2 ok | No: stroke unit | Swallow test, find the cause | CT at 24 h if lysed
a -> b
b -> c
c -> d : Yes
c -> e : No
e -> f : Yes
e -> g : No
f -> h
g -> h
h -> i : Yes
h -> j : No
:::

### Why these steps

- **Why glucose first?** Low sugar copies stroke, and is cured in a minute. {R 1230, 1233}
- **Why CT before anything else?** Bleed and infarct cannot be told apart at the bedside. {R 1230}
- **Why speed?** Between dead core and normal brain is the penumbra. It is alive but fails with time. {R 1226}
- **A normal CT does not exclude stroke.** Infarct may not show for 6–12 h. {R 1231}

# Recognise

## Q: What are the mimics of stroke?
sheet: Mimics of stroke
say: Hypoglycaemia first, then seizure with Todd's paralysis, complicated migraine, infection, mass or subdural, Bell's palsy, peripheral vertigo and functional weakness.

| Mimic | Clue |
| --- | --- |
| **Hypoglycaemia** | Finger-prick glucose; may leave a focal deficit for days {R 1230} |
| **Seizure, Todd’s paralysis** | Fit seen; weakness clears quickly {T 1122} |
| **Complicated migraine** | Past episodes, aura, spreading symptoms {T 1122} |
| **Subdural, epidural** | Falls, alcohol, anticoagulant {R 1230} {T 1122} |
| **Tumour, abscess** | Gradual onset, fever {R 1230} {T 1122} |
| **Meningitis, encephalitis** | Fever, neck stiffness, seizure {T 1122} |
| **Hyponatraemia, hyperosmolar state** | Blood tests {T 1122} |
| **Hypertensive encephalopathy, PRES** | Slow, global, very high pressure {R 1231} {T 1122} |
| **Bell’s palsy** | Forehead is also weak {R 1227, 1230} |
| **Wernicke** | Eye signs, ataxia, confusion {R 1230} |
| **Labyrinthitis, Ménière** | Vertigo without other signs {T 1122} |
| **Drug toxicity** | Lithium, phenytoin, carbamazepine {T 1122} |
| **Multiple sclerosis** | Young, gradual, repeated {T 1122} |
| **Functional** | Signs do not fit anatomy {T 1122} |

**Do not miss a stroke with a different cause:** aortic dissection, carotid dissection, cerebral venous thrombosis, endocarditis. {R 1230, 1231, 1236}

## Q: Describe FAST and ROSIER
sheet: Emergency scoring system - FAST /ROSIER
say: FAST is Face, Arm, Speech, Time, for the public and ambulance. ROSIER is for the ED: it subtracts points for seizure and syncope. A score above zero means stroke is likely.

:::mnemonic BE FAST | Balance and Eyes catch posterior strokes
B | Balance | Sudden loss
E | Eyes | Loss of vision or double vision
F | Face | One side droops
A | Arm | Drifts when both are held up
S | Speech | Slurred, wrong words or mute
T | Time | Note last known well, call the team
:::

Face, arm and speech form the Cincinnati scale {R 1227}: any one abnormal has 66% sensitivity and 87% specificity. {T 1121}

### ROSIER, after excluding low glucose [Std]

| Item | Points |
| --- | --- |
| Loss of consciousness or syncope | **−1** |
| Seizure | **−1** |
| Asymmetric face weakness | +1 |
| Asymmetric arm weakness | +1 |
| Asymmetric leg weakness | +1 |
| Speech disturbance | +1 |
| Visual field defect | +1 |

- **Range −2 to +5. Above 0: stroke likely.** Zero or less: unlikely, but not excluded. [Std]
- **Limit:** can miss posterior stroke. Not for a TIA with no signs left. [Std]

ROSIER is not in Rosen or Tintinalli.

## Q: Explain the NIHSS and its significance
sheet: NIHSS scoring system and its significance
say: Eleven items, score 0 to 42. It measures severity, helps to choose reperfusion, predicts bleeding and outcome, and tracks change. It under-scores posterior strokes.

| Item | Test | Max |
| --- | --- | --- |
| 1a | Level of consciousness | 3 |
| 1b | Month and age | 2 |
| 1c | Open and close eyes, grip | 2 |
| 2 | Horizontal gaze | 2 |
| 3 | Visual fields | 3 |
| 4 | Facial palsy | 3 |
| 5 | Arm drift, 10 seconds, each side | 4 + 4 |
| 6 | Leg drift, 5 seconds, each side | 4 + 4 |
| 7 | Limb ataxia | 2 |
| 8 | Sensation | 2 |
| 9 | Language | 3 |
| 10 | Dysarthria | 2 |
| 11 | Neglect | 2 |

{R 1229} {T 1123, 1124}

| Score | Severity |
| --- | --- |
| 0 | No measurable deficit |
| 1–4 | Minor |
| 5–15 | Moderate |
| 16–20 | Moderate to severe |
| 21–42 | Severe |

[Std]

**Significance**
- **Reperfusion:** 6 or more with a large vessel occlusion qualified for early thrombectomy. {R 1239} Over 25 was excluded from lysis at 3–4.5 h. {R 1235}
- **Bleeding risk** after lysis rises with the score. {R 1238}
- **Follow-up:** a rise of 4 or more is significant worsening. Repeat the CT. [Std]
- **Rules:** score what you see, take the first answer, do not coach. {T 1122}

**Limits**
- Favours anterior and left-sided strokes. {T 1122}
- **A disabling stroke can score 0**, as in severe truncal ataxia. Always make the patient walk. {R 1228}
- **Disability, not the number, decides thrombolysis.** {R 1236, 1237}

## Q: Which score is used for posterior circulation stroke?
sheet: Score for posterior circulation syndrome
say: POST-NIHSS for clinical severity, and pc-ASPECTS for imaging. At the bedside I use BE-FAST, HINTS and gait, because NIHSS misses these strokes.

| Tool | What it adds |
| --- | --- |
| **POST-NIHSS** | NIHSS plus abnormal cough (5), dysphagia (4), gait or truncal ataxia (3) |
| **pc-ASPECTS** | Start at 10. Subtract 1 for each thalamus, cerebellar hemisphere and PCA territory; **2 for midbrain; 2 for pons** |
| **HINTS** | For continuous vertigo with nystagmus {R 147} |

pc-ASPECTS of 8 or more predicts a better outcome after basilar reperfusion. [Std] POST-NIHSS and pc-ASPECTS: [Std]; not in Rosen.

**Suspect posterior stroke if:** {R 1224, 1227}
- **Crossed signs:** cranial nerve on one side, limbs on the other
- **5 Ds:** dizziness, diplopia, dysarthria, dysphagia, dystaxia
- Loss of consciousness, vomiting, homonymous hemianopia

**CT is poor in the posterior fossa.** Ask for CT angiogram and diffusion MRI. {R 1231, 1232}

## Q: What stroke features are there other than weakness?
sheet: Stroke features other than weakness
say: Aphasia, neglect, visual field loss, gaze deviation, sensory loss, ataxia, vertigo, diplopia, dysphagia, and altered consciousness. They tell me the vessel.

| Vessel | Features beyond weakness |
| --- | --- |
| **MCA** (arm and face over leg) | Aphasia if dominant; **neglect** if non-dominant; hemianopia; eyes look **towards** the lesion {R 1227} {T 1122, 1124} |
| **ACA** (leg over arm) | Poor judgement, grasp and suck reflexes, **incontinence**, gait apraxia {R 1226} |
| **PCA** | Homonymous hemianopia, visual agnosia, alexia, third nerve palsy {R 1227} |
| **Basilar** | Coma, diplopia, **locked-in**: only blinking and upgaze {T 1125} |
| **PICA, lateral medulla (Wallenberg)** | Vertigo, Horner, same-side face numbness, opposite-side body pain and temperature loss {R 1224} |
| **Cerebellum** | Vertigo, vomiting, ataxia, headache {T 1125} |
| **Lacunar** | Pure motor or pure sensory, no cortical signs {T 1125} |
| **Ophthalmic** | Painless loss of vision in one eye {R 1226} |

**Atypical, more in women:** confusion, general weakness, syncope, dysphagia. {T 1122}

## Q: How do you assess power, tone and aphasia?
sheet: How to assess power / tone / aphasia in stroke patient
say: Power by drift and then MRC grading, comparing sides. Tone by passive movement of a relaxed limb. Aphasia by fluency, comprehension, repetition and naming.

### Power
1. **Pronator drift:** arms out, palms up, eyes closed, 10 seconds. Sensitive for mild weakness. {R 1227}
2. **Legs:** hold at 30 degrees for 5 seconds. {R 1229}
3. **MRC grade**, near and far muscle groups: [Std]

| Grade | Meaning |
| --- | --- |
| 0 | None |
| 1 | Flicker |
| 2 | Moves with gravity removed |
| 3 | Against gravity |
| 4 | Against some resistance |
| 5 | Normal |

**In coma:** pain on each side, look for asymmetry of movement and grimace. {R 1229} [Std]

### Tone {R 1227} [Std]
- Move the relaxed limb: roll the forearm, lift the knee quickly.
- **Early:** often **flaccid**. **After days to weeks:** spastic, clasp-knife, brisk reflexes.
- Plantar response is up from early on. {R 1227}

### Aphasia

| Type | Fluent | Understands | Repeats |
| --- | --- | --- | --- |
| **Broca** | **No** | Yes | No |
| **Wernicke** | Yes | **No** | No |
| **Conduction** | Yes | Yes | **No** |
| **Global** | No | No | No |

Broca and Wernicke: {R 1227}. Repetition and conduction: [Std].

- **Test:** spontaneous speech, a command without gesture, repeat a phrase, name a pen, read, write. {R 1229} [Std]
- **Aphasia is not dysarthria.** Dysarthria is slurred speech with correct words. {R 1227}
- **Why it matters:** aphasia puts the lesion in the dominant cortex, usually left MCA, and is **disabling even with normal power**. {R 1227} [Std]

## Q: Central versus peripheral nystagmus
sheet: Central versus peripheral nustgmus
say: Peripheral nystagmus beats one way, is horizontal with a torsional part, and settles when the eyes fix. Central nystagmus is vertical, purely torsional or changes direction with gaze.

| | Peripheral | **Central** |
| --- | --- | --- |
| Direction | Horizontal-torsional; upbeat-torsional in posterior canal BPPV | **Pure vertical, pure torsional** |
| With gaze | Same direction always | **Changes direction** |
| Visual fixation | Reduces it | No effect |
| On Hallpike | Delay of a few seconds, under 1 minute, tires | No delay, does not tire |
| Head impulse | **Abnormal** (catch-up saccade) | **Normal** |
| Skew | Absent | **Present** |
| Hearing | May be affected | Rarely |
| Gait | Veers but can stand | **Cannot stand unaided** |
| Other signs | None | Usually present |

{R 145, 146, 147} Fixation: [Std].

- **HINTS** is for **continuous** vertigo with nystagmus only. **Any one central sign means stroke until proved otherwise.** {R 147}
- **A normal head impulse is the worrying one.** The reflex arc is intact, so the lesion is central. {R 147} [Std]
- **Caution:** Rosen says HINTS by non-experts is not accurate enough alone to exclude stroke. Use MRI freely if there are vascular risks. {R 147}

# Imaging and time

## Q: What is the window period for stroke treatment?
sheet: Window period of stroke protocol
say: IV thrombolysis within 4.5 hours of last known well. Thrombectomy within 6 hours as standard, and up to 24 hours if imaging shows brain to save.

| Treatment | Window | Condition |
| --- | --- | --- |
| **IV thrombolysis** | **0–4.5 h** | CT, clinical criteria {R 1235, 1236} |
| | 4.5–9 h, or wake-up | Mismatch on CT perfusion or MRI (DWI positive, FLAIR negative) {R 1236} |
| **Thrombectomy** | **0–6 h** | ICA or M1 blocked, NIHSS 6 or more, ASPECTS 6 or more {R 1239} |
| | 6–24 h | Mismatch, by DAWN or DEFUSE 3 {R 1239, 1240} |

### Targets from arrival

| Step | Target |
| --- | --- |
| Doctor | 10 min |
| CT done | 25 min; now aim for 20 |
| CT read | 45 min |
| **Needle** | **60 min**, better 30 |

{R 1233, 1236} {T 1126}

- **Clock starts at last known well.** For wake-up stroke it is bedtime, or the last time seen normal. {R 1224, 1233} {T 1131}

:::update Wider windows
Lysis from 4.5–9 h or on waking with salvageable brain, and up to 24 h in selected patients on advanced imaging. Thrombectomy to 24 h now includes selected patients with a large core (ASPECTS 3–5) and basilar occlusion. [U: AHA/ASA acute ischaemic stroke guideline, 2026]
:::

## Q: Explain the ASPECTS score
sheet: ASPECT scoring
say: Alberta Stroke Program Early CT Score. Ten MCA regions on plain CT. Start at 10 and subtract one for each region with early ischaemic change. Six or more favours reperfusion.

| Level | Regions |
| --- | --- |
| **Ganglionic: deep (3)** | Caudate, lentiform, internal capsule |
| **Ganglionic: cortical (4)** | Insula, M1, M2, M3 |
| **Above the ganglia (3)** | M4, M5, M6 |

[Std]

- **Early changes:** lost grey–white border, lost insular ribbon, sulci gone, hypodensity. {R 1231} A **bright MCA** shows the clot but is not scored. [Std]
- **10:** normal. **8–10:** small core. **7 or less:** more bleeding and poorer outcome. [Std]
- **6 or more:** the standard cut-off for thrombectomy within 6 h. {R 1239}
- **Early changes alone do not stop lysis.** Extensive clear hypodensity, over one-third of the MCA territory, does. {R 1231, 1232, 1235}
- **Limit:** anterior circulation only. Use pc-ASPECTS for posterior. [Std]

# Thrombolysis

## Q: Indications and contraindications of IV thrombolysis
sheet: Indication and contraindication of iv thrombolysis
say: Give it to an adult with a disabling ischaemic stroke within 4.5 hours, no blood on CT, glucose over 50 and pressure below 185/110. Any past brain bleed, recent head injury or brain surgery, or active bleeding tendency rules it out.

### Indications {R 1235}
- Age 18 or over, with no upper limit within 3 h
- **Disabling** deficit, whatever the NIHSS
- Within 4.5 h of last known well
- BP under 185/110, or can be brought there safely
- Glucose over 50 mg/dL

### Contraindications {R 1235, 1236} {T 1130}

| Group | Item |
| --- | --- |
| **Brain** | Bleed on CT; **any past intracranial haemorrhage**; suspected SAH; large clear hypodensity; tumour within the brain |
| **Last 3 months** | Ischaemic stroke, severe head injury, brain or spine surgery |
| **Bleeding** | GI cancer, or GI bleed in 21 days |
| **Blood** | Platelets under **100,000**; INR over **1.7**; aPTT over 40 s; PT over 15 s |
| **Drugs** | Treatment-dose LMWH in 24 h (Tintinalli prints 48 h {T 1130}); DOAC in 48 h unless tests are normal; IIb/IIIa inhibitor |
| **Vascular** | **Aortic dissection**, infective endocarditis |
| **Pressure** | Stays over 185/110 |
| **Mild and not disabling** | No benefit |

### Weigh up, not absolute {T 1130, 1131}
- Major surgery or trauma in 14 days; arterial puncture that cannot be compressed in 7 days; pregnancy

### Not contraindications
- Aspirin with or without clopidogrel; seizure at onset if the deficit is from stroke; menstruation {R 1235} {T 1130, 1131}
- **Do not wait for platelets or INR** unless you suspect a problem. Glucose is the only essential blood test. {R 1235} {T 1132}

### Dose

| Drug | Dose |
| --- | --- |
| **Alteplase** | ==0.9 mg/kg, maximum 90 mg==. 10% bolus over 1 min, rest over 60 min {R 1234} |
| **Tenecteplase** | ==0.25 mg/kg single bolus, maximum 25 mg== {R 1234} |

:::check Dangerous dose in Tintinalli
Tintinalli’s stroke chapter lists tenecteplase 30–50 mg by weight {T 1132}. That is the **heart attack** dose. For stroke the dose is 0.25 mg/kg, maximum **25 mg** {R 1234}. The higher 0.4 mg/kg dose is not recommended. [U: AHA/ASA acute ischaemic stroke guideline, 2026]
:::

## Q: What do you do after IV thrombolysis?
sheet: What should be done after iv thrombolysis / bp management / rbs / ct angio / ncct
say: ICU or stroke unit for 24 hours. Pressure below 180/105. Neuro checks every 15 minutes at first. Glucose 140 to 180. No antiplatelet or anticoagulant until a 24-hour CT shows no bleed. CT angiogram for thrombectomy without waiting.

| Item | What to do |
| --- | --- |
| **BP** | Keep **180/105 or less** for 24 h {T 404} |
| **Checks** | BP and neurology every **15 min for 2 h, 30 min for 6 h, hourly for 16 h** {R 1234} |
| **BP drug** | Labetalol 10 mg IV, repeat every 10–20 min; or nicardipine 5 mg/h, up to 15 {R 1234} |
| **Glucose** | **140–180 mg/dL**. Treat under 60 {R 1234} |
| **CT angiogram** | Do it with the first CT. **Never delay lysis for it, and never wait to judge lysis before thrombectomy** {R 1231, 1240} |
| **Plain CT** | At **24 h** before any antithrombotic [Std]. At once if worse {R 1238} |
| **Aspirin** | Start after the clean 24 h CT [Std]. No IV aspirin within 90 min of alteplase {R 1236} |
| **Avoid** | Nasogastric tube, urinary catheter, arterial puncture if they can wait [Std] |
| **Swallow** | Nil by mouth until tested {R 1233} |
| **Temperature** | Treat over 38 °C {R 1234} |

### Bleeding after lysis {R 1238}
1. **Suspect if:** new headache, vomiting, sudden rise in pressure, falling GCS or worse NIHSS. [Std]
2. **Stop the infusion.** Urgent plain CT. {T 1132}
3. Fibrinogen, CBC, PT, cross-match. {T 1132}
4. ==Cryoprecipitate 10 units== over 10–30 min; aim for fibrinogen 150 mg/dL or more.
5. Neurosurgeon.

Symptomatic bleeding occurs in 2–7%. {R 1238}

**Tongue or lip swelling:** alteplase angioedema, more with ACE inhibitors. Stop the drug, treat as angioedema, prepare for the airway. {T 1132}

### BP if not lysed
Treat only above **220/120**, unless there is MI, dissection, heart failure or encephalopathy. {R 1233} **Why?** The penumbra depends on pressure. Lower by about 15% in 24 h. [Std]

:::update Do not over-treat
Pushing systolic below 140 after lysis gives no benefit over 180. Tight glucose of 80–130 is not recommended. [U: AHA/ASA acute ischaemic stroke guideline, 2026]
:::

# TIA

## Q: How does TIA differ from stroke?
sheet: TIA versus Stroke
say: Both are focal ischaemia. In TIA there is no infarct on imaging. In stroke there is. The old 24-hour rule is no longer used.

| | TIA | Stroke |
| --- | --- | --- |
| Definition | Short focal deficit, **no acute infarct** {R 1225, 1242} | Infarct or haemorrhage |
| Duration | Usually under 1 h [Std] | Persists |
| Diffusion MRI | Negative | **Positive** |
| At examination | Often normal | Deficit |
| Thrombolysis | No | If eligible |
| Meaning | **Warning:** about 10% have a stroke in 3 months, half within 2 days {R 1225} | Damage done |

- **Why change the definition?** Many “TIAs” under 24 h show an infarct on MRI. {R 1225, 1242}
- **Do not wait to see if it is a TIA.** If a disabling deficit is still present, treat as stroke. [Std]

## Q: How do you manage a TIA?
sheet: TIA management
say: Treat it as an emergency. Image the brain and vessels the same day, do an ECG, start dual antiplatelets for 21 days if high risk and no AF, and fix carotid stenosis or AF.

1. **Tests:** glucose, ECG, CT or preferably diffusion MRI, **CT or MR angiogram or carotid Doppler before discharge**. {R 1224, 1232}
2. **Antiplatelet, not cardioembolic:** ==aspirin 300 mg + clopidogrel 300–600 mg==, then 75 mg each for **21 days**, then one drug. Best within 24 h. {R 1242} Doses: [Std]
3. **Atrial fibrillation:** anticoagulate instead. {R 1242}
4. **Carotid stenosis 50–99% on the symptomatic side:** endarterectomy or stent, ideally in 2 weeks. {R 1232} [Std]
5. **Long term:** high-dose statin, BP under 130/80, diabetes, stop smoking. [Std]

### ABCD2 {R 1242}

| Item | Points |
| --- | --- |
| Age 60 or over | 1 |
| BP 140/90 or more | 1 |
| Clinical: one-sided weakness / speech only | 2 / 1 |
| Duration: 60 min or more / 10–59 min | 2 / 1 |
| Diabetes | 1 |

Stroke in 2 days: 0–3, 1%; 4–5, 4.1%; 6–7, 8%. {R 1242}

**Do not send home on ABCD2 alone.** It predicts risk poorly. {R 1242} {T 1180}

**Admit if:** repeated TIAs, AF, carotid stenosis, infarct on MRI, or no imaging within 24 h. {R 1242} [Std]

# Haemorrhage and prevention

## Q: How do you manage haemorrhagic stroke?
sheet: Hmg stroke management
say: Airway, reverse any anticoagulant, bring systolic to about 140, control intracranial pressure, treat seizures but do not give prophylaxis, and call neurosurgery, urgently for cerebellar bleeds.

1. **Airway:** intubate if GCS is 8 or less, or falling. Record the neurology first. {R 1230} [Std]
2. **BP:** if systolic is 150–220, lower to **140**. Avoid a drop of 60 or more within 1 h. {R 1240} Labetalol or nicardipine; **avoid nitrates**, as they raise ICP. {R 1240}
3. **Reverse** at once:

| Drug | Antidote {R 1240} |
| --- | --- |
| **Warfarin**, INR 1.4 or more | ==Vitamin K 10 mg slow IV + PCC==. FFP only if no PCC |
| **Dabigatran** | Idarucizumab 5 g |
| **Rivaroxaban, apixaban** | Andexanet, or 4-factor PCC |
| **Alteplase** | Cryoprecipitate {R 1238} |
| **Aspirin, clopidogrel** | No routine platelets; give if going to surgery. Desmopressin 0.4 µg/kg may be considered |
| **Heparin** | Protamine 1 mg per 100 units [Std] |

4. **Raised ICP:** head up 30 degrees, 3% saline or mannitol. External drain for hydrocephalus. **No steroids.** {R 1241} [Std]
5. **Seizures:** treat, but no prophylaxis. {R 1241}
6. **Surgery:** **cerebellar bleed** with worsening, brainstem compression or hydrocephalus needs evacuation as soon as possible. {R 1241}
7. Avoid high or low glucose, treat fever. {R 1241}
8. **CT angiogram** if young, lobar or no hypertension, for an aneurysm or AVM. {R 1226, 1233}

**ICH score** (GCS, volume 30 mL or more, ventricular blood, below the tentorium, age 80 or more), 0–6. Mortality is 0% at zero and 100% at 5. {R 1230} Do not use it alone to stop care: early aggressive care is advised, with no new DNR order until the second full day. {R 1241}

**Volume** = A × B × C ÷ 2. {R 1231}

**Common sites:** putamen, thalamus, cerebellum, pons. {R 1226}

## Q: What are the risk factors for ischaemic stroke?
sheet: Risk factors for ischemic stroke
say: Hypertension is the most important modifiable one. Then AF, diabetes, smoking, high lipids, carotid disease and previous TIA. In the young, think of dissection and clotting disorders.

| Group | Factors |
| --- | --- |
| **Cannot change** | Age, male sex, family history, past stroke or TIA {R 144} [Std] |
| **Can change** | **Hypertension**, diabetes, smoking, high lipids, obesity, alcohol, inactivity {R 144, 1225} [Std] |
| **Heart** | **AF (fivefold)**, recent MI, valve disease, endocarditis, PFO {R 1225, 1232} [Std] |
| **Vessel** | Carotid plaque, **dissection**, fibromuscular dysplasia, vasculitis {R 1225, 1231} |
| **Blood** | Antiphospholipid antibodies, protein C or S deficiency, sickle cell, polycythaemia {R 1225} |
| **Other** | Pregnancy, oral contraceptive, cocaine, amphetamine, migraine {R 1225} |

- **By type:** lacunar with hypertension and diabetes; embolic with AF; thrombotic with atheroma. {R 1225}
- **Young patient:** ask about neck pain, trauma or manipulation. Dissection is the leading identified cause. {R 1225}
