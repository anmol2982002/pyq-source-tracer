---
title: Acute MI
icon: heart
order: 2
sheet: Notes.pdf
chapters: 64, 22, 68
blurb: Differentials, ECG localisation, troponin, scores, reperfusion and complications.
keywords: myocardial infarction STEMI NSTEMI ACS troponin TIMI HEART fibrinolysis tenecteplase alteplase posterior leads MINOCA Killip Sgarbossa Wellens
---

## Algorithm: suspected MI

:::flow Suspected MI in the ED
> Rosen pp. 205–207 and 878–888. The detailed reperfusion chart is in “Chest pain: the ED algorithm”.
a @1,1-3 start | Chest pain or an anginal equivalent | ECG within 10 min | Monitor, IV line, troponin | Aspirin 324 mg chewed
b @2,1-3 ask | ST elevation or an equivalent? | Add V7–V9 and V4R when needed
c @3,1 danger | STEMI | P2Y12 inhibitor and heparin | Call the cath lab now
d @3,2-3 do | No ST elevation | Repeat ECG every 20 min | Troponin 0 and 3 h, or 0 and 1–2 h if high-sensitivity
e @4,1 ask | PCI within 120 min of first contact?
f @4,2 danger | Raised troponin, ST depression or ongoing pain | NSTE-ACS | Heparin, P2Y12 inhibitor
g @4,3 do | Both normal | HEART score
h @5,1 do | Primary PCI | Also for shock, any lysis contraindication, or doubt
i @6,1 do | If not: fibrinolysis within 30 min | Onset under 12 h, no contraindication | Then transfer
j @5,2 do | Catheter in 12–48 h | Within 2 h if unstable
k @5,3 ok | HEART 0–3: home with follow-up | 4 or more: observe or admit
a -> b
b -> c
b -> d
c -> e
d -> f
d -> g
e -> h : Yes
e -> i {lane=left}
f -> j
g -> k
:::

# Recognising it

## Q: How do you tell MI from the other causes of chest pain?
sheet: Chest pain d/ds how to difgerentiate b/w mi and other reason of chest pain imp to emergency medicine
star: 1
say: I compare onset, character, radiation and associated symptoms, then confirm with an ECG within 10 minutes, serial troponin, chest X-ray and bedside echo. No single symptom rules MI in or out.

| Cause | Pain | What gives it away | Test |
| --- | --- | --- | --- |
| **MI** | Pressure over 15–30 min, builds up | Sweating, nausea, spread to either arm or jaw | ECG, troponin {R 208} |
| **Aortic dissection** | Tearing, worst at onset | Pulse or arm pressure difference, new neurology | CT aortogram {R 208, 995} |
| **Pulmonary embolism** | Pleuritic, lateral | Breathless with a clear chest, swollen leg | D-dimer or CTPA {R 209} |
| **Tension pneumothorax** | Sudden, one side | Absent breath sounds with shock | None. Decompress {R 203, 209} |
| **Oesophageal rupture** | After forceful vomiting, worse on swallowing | Air in neck or mediastinum | CT with water-soluble contrast {R 209} |
| **Pericarditis** | Sharp, worse lying flat, better sitting forward | Rub; diffuse concave ST elevation, PR depression | ECG, echo {T 332} |
| **Reflux or spasm** | Burning, after meals | A diagnosis of exclusion. Nitroglycerin relieves spasm too | {T 330, 332} |
| **Chest wall** | Localised, fully reproduced by pressing | Still found in up to 15% of MI | {R 854} |

**Features that raise the odds of MI:** radiation to the right arm or both arms, pain on exertion, sweating, and pain like the previous infarct. **Features that lower them:** pleuritic, sharp, positional or reproducible pain. {T 330}

:::tip Why pain misleads
Heart, aorta, lung and oesophagus send their pain through the same dorsal ganglia, so all can hurt anywhere from jaw to epigastrium. {R 202}
:::

## Q: Give a complete differential of chest pain
sheet: D/ds of chest pain
say: I group them by danger: critical, emergent and non-emergent. I exclude the critical seven first.

| System | Critical | Emergent | Non-emergent |
| --- | --- | --- | --- |
| Heart and vessels | MI, acute ischaemia, dissection, tamponade | Unstable angina, spasm, Prinzmetal, cocaine-induced, myocarditis, pericarditis | Stable valve disease, mitral prolapse, hypertrophic cardiomyopathy |
| Lung | PE, tension pneumothorax | Pneumothorax, mediastinitis | Pneumonia, pleuritis, tumour |
| Gut | Oesophageal rupture | Mallory-Weiss tear, cholecystitis, pancreatitis | Reflux, spasm, peptic ulcer, biliary colic |
| Other | | | Muscle, rib or costochondral pain, root compression, zoster, anxiety |

From Rosen’s Table 22.1. {R 203}

## Q: How does MI present?
sheet: Clinical features of mi and presentation
say: Classically, central pressure for more than 15–30 minutes, spreading to the arms or jaw, with sweating, nausea and breathlessness. But one-third of patients have no chest pain.

- **Pain:** pressure or squeezing, retrosternal, lasting longer than 15–30 minutes. {R 208}
- **With it:** breathlessness, sweating, nausea, vomiting, weakness, dizziness. {R 852}
- **Often normal on examination.** Look for the complications: {R 854}
  - pale, sweaty, anxious
  - slow or fast pulse, low pressure
  - crackles and S3: left ventricular failure {T 330}
  - raised neck veins with a clear chest and low pressure: right ventricular infarct {R 862}
  - a new systolic murmur: papillary muscle or septal rupture {R 854}
- **No chest pain** in one-third overall, and in most patients over 85. These patients have two to three times the in-hospital mortality, because treatment comes late. {R 853}

### Killip class, from the bedside [Std]

| Class | Findings | Original mortality |
| --- | --- | --- |
| I | No failure | 6% |
| II | Crackles, S3, raised neck veins | 17% |
| III | Pulmonary oedema | 38% |
| IV | Cardiogenic shock | 81% |

Mortality today is lower with reperfusion, but the ranking holds. [Std]

## Q: What are anginal equivalents?
sheet: Anginal equivalent symptoms
say: Symptoms of myocardial ischaemia other than chest pain. Breathlessness is the commonest.

- **List:** dyspnoea, nausea, vomiting, sweating, weakness, dizziness, marked fatigue, anxiety. {R 852, 853}
- **Also:** isolated jaw, shoulder or arm pain, new confusion, and “indigestion” unlike the patient’s usual reflux. {T 330} {R 853}
- **Who:** people with diabetes, women, the elderly, dementia, past heart failure or stroke. {R 853}
- **What you do:** a 12-lead ECG within 10 minutes, exactly as for chest pain. {R 205}

*Reason:* in diabetes, autonomic neuropathy blunts cardiac pain. [Std] Unrecognised MI occurs in 40% of people with diabetes and 25% of others. {R 853}

## Q: What are the risk factors for MI?
sheet: Risk factor for mi
say: The major ones are age, smoking, hypertension, diabetes, dyslipidaemia, and a family history of early MI.

- **Non-modifiable:** older age, male sex or menopause, family history of MI before about 50 years. {R 853} {T 330}
- **Modifiable:** smoking, hypertension, diabetes, high lipids, obesity, inactivity. {R 853} {T 330}
- **Ask about, especially if young:** cocaine and other stimulants, early menopause, lupus, rheumatoid arthritis, antiphospholipid syndrome, HIV. {R 853}

:::alert Say this to the examiner
Risk factors predict disease in a population. In the ED their absence does **not** exclude MI in this patient. {R 853}
:::

## Q: What can precipitate an MI?
sheet: Precipitant cause of mi
say: Usually rupture or erosion of a plaque with thrombosis, which is type 1. Otherwise a mismatch between oxygen supply and demand, which is type 2.

| Mechanism | Examples |
| --- | --- |
| **Type 1: plaque event** | Rupture or erosion with thrombus. The plaque is often under 50% narrowed beforehand {R 852} |
| **Type 2: less supply** | Coronary spasm, embolism, severe anaemia, hypotension, bradycardia {R 851} |
| **Type 2: more demand** | Tachyarrhythmia, severe hypertension, sepsis, thyrotoxicosis {R 851} [Std] |
| **Triggers on history** | Exertion, emotional stress, cold, heavy meal, cocaine, stopping antiplatelets [Std] |

*Why it matters:* type 2 improves by treating the cause, for example transfusion or rate control. Reflex anticoagulation and lysis may harm. [Std]

Types 3 to 5 complete the list: sudden cardiac death before markers, related to PCI, and related to bypass surgery. {R 851}

# ECG

## Q: Describe the ECG changes of MI and how they localise it
sheet: Ecg changes and localising sign || Vessel localisation and arrthmias associated in mi
say: The sequence is hyperacute T waves, ST elevation, Q waves, then T inversion. The leads with ST elevation give the wall, and the wall gives the vessel.

### The sequence

1. **Minutes:** tall, broad, asymmetrical hyperacute T waves {R 855}
2. **Minutes to hours:** ST elevation, flat or convex, with reciprocal ST depression {R 855, 856}
3. **Within hours, usually by 8–12:** Q waves {R 858}
4. **Days:** ST settles and T waves invert [Std]

### Wall, vessel and rhythm

| ST elevation in | Wall | Artery | Rhythm problems to expect |
| --- | --- | --- | --- |
| V1–V2 | Septal | LAD, septal branches | Bundle branch block, Mobitz II |
| V1–V4 | Anterior | LAD | VT, VF, complete block with a wide, unstable escape |
| V1–V6, I, aVL | Anterolateral | Proximal LAD | As above, with pump failure |
| I, aVL | High lateral | First diagonal or circumflex | Fewer |
| II, III, aVF | Inferior | Right coronary in about 90%, else circumflex | Sinus bradycardia, Wenckebach, complete block with a narrow escape |
| V4R, and V1 | Right ventricle | Proximal right coronary | High-grade AV block, atrial fibrillation |
| V7–V9, with ST depression V1–V3 | Posterior | Right coronary or circumflex | As for inferior |
| aVR, with widespread ST depression | Left main or multivessel | Left main | VF, shock |

Leads and arteries: {R 859-862}. Blood supply of the conducting system and the frequency of rhythms: {T 349, 350, 351}. Matching the rhythm to the wall combines the two with standard teaching. [Std]

:::tip Why the rhythms differ
- **Inferior:** the right coronary feeds the AV node. The block is at the node, usually early, brief and responsive to atropine. {R 854, 860}
- **Anterior:** the LAD feeds the septum and bundle branches. The block means a large infarct, responds poorly to treatment, and has a grave prognosis. {R 854} {T 349}
:::

### Right coronary or circumflex? {R 861}

- **Right coronary:** ST elevation in III greater than II, with ST depression in aVL or I. Sensitivity 90%, specificity 71%.
- **Circumflex:** III not greater than II, and aVL flat or raised.

### STEMI equivalents you must not miss

| Pattern | Looks like | Means |
| --- | --- | --- |
| Posterior MI | Horizontal ST depression V1–V3, upright T, tall broad R | Right coronary or circumflex occlusion {R 861, 862} |
| de Winter | J-point depression running into tall T waves in V leads, aVR raised | Proximal LAD {R 860} |
| Wellens | Pain-free, deeply inverted (75%) or biphasic (25%) T in V2–V3 | Critical LAD stenosis. Needs a catheter, never a stress test {R 857} {T 343} |
| Sgarbossa-positive LBBB | See “mimics” below | MI within LBBB {R 864} |

:::check aVR
Rosen prints the aVR cut-off as “0.5 mV”, which would be 5 mm {R 860}. The accepted figure is 0.5–1 **mm**. [Std]
:::

## Q: Where do you place posterior leads, and when?
sheet: WHERE to place posterior leads and when
say: V7, V8 and V9 go on the back at the same horizontal level as V4 to V6. I record them whenever there is ST depression in V1 to V3, and in every inferior STEMI.

| Lead | Position |
| --- | --- |
| V7 | Left posterior axillary line [Std] |
| V8 | Under the tip of the left scapula {R 867} |
| V9 | Left paraspinal border {R 867} |

**How:** move the V4, V5 and V6 cables to V7, V8 and V9, and relabel the paper. {T 338}

**When:** {R 868}
- ST depression or elevation in V1–V3
- Equivocal ST elevation in inferior or lateral leads
- All inferior STEMIs
- Hypotension in ACS

**Reading them:** any elevation counts, even under 1 mm, because the electrodes sit further from the heart. {R 867} The usual formal cut-off is 0.5 mm. [Std]

*Why it matters:* posterior MI makes up 15–20% of infarctions and about 5% are isolated {R 861}. The 12-lead shows only ST depression, so an occluded artery is mistaken for NSTEMI.

:::tip Add V4R at the same time
Fifth intercostal space, right mid-clavicular line [Std]. It is the most sensitive lead for right ventricular infarction, which complicates about one-third of inferior MIs. {R 862}
:::

## Q: What else causes ST elevation?
sheet: Other causes of ST elevation in ecg
say: Early repolarisation, pericarditis, left ventricular hypertrophy, LBBB, paced rhythm, ventricular aneurysm, Brugada, hyperkalaemia, hypothermia, spasm, takotsubo, and PE.

:::mnemonic ELEVATION | Causes of ST elevation
E | Electrolytes | Hyperkalaemia
L | LBBB and paced rhythm | Discordant ST change
E | Early repolarisation | Concave, J-point notch
V | Ventricular hypertrophy | Strain in lateral leads
A | Aneurysm | Q waves, unchanging
T | Treatment | Pericardiocentesis, cardioversion
I | Injury | MI, contusion
O | Osborn waves | Hypothermia
N | Non-occlusive spasm | Prinzmetal
:::

Add pericarditis, myocarditis, Brugada, PE, takotsubo and intracranial haemorrhage. Rosen’s list: {R 857}. The mnemonic is standard teaching. [Std]

## Q: How do you separate the ECG mimics from a true MI?
sheet: Mimics of MI in ecg
say: Real MI is regional, convex, has reciprocal changes and evolves on serial ECGs. Mimics are diffuse or fixed.

| Mimic | Clue | Reference |
| --- | --- | --- |
| Early repolarisation | Concave ST, notched J point, mostly V2–V5, under 2 mm, no reciprocal change | {R 863} |
| Pericarditis | Diffuse concave ST under 5 mm, PR depression, PR **up** in aVR | {R 863} |
| LV aneurysm | Q waves already there, no reciprocal change. A T/QRS ratio over 0.36 in any lead favours STEMI | {R 863} |
| LVH | ST elevation only where S waves are deep (V1–V2); strain laterally; fixed | {R 867} |
| LBBB or paced | ST goes **opposite** to the QRS. Use Sgarbossa | {R 865} |
| Takotsubo | Emotional stress, apical ballooning, clean coronaries | {R 867} |
| Hyperkalaemia | Tall narrow T, wide QRS, flat P | [Std] |

### Sgarbossa criteria for LBBB {R 865}

| Finding | Points |
| --- | --- |
| Concordant ST elevation of 1 mm or more | 5 |
| ST depression of 1 mm or more in V1–V3 | 3 |
| Discordant ST elevation of 5 mm or more | 2 |

**3 or more points:** 90% specific for MI. The modified rule replaces the 5 mm criterion with an ST/S ratio over 0.25.

:::alert When in doubt
Repeat the ECG within 20 minutes, and at once if the pain returns. MI moves, mimics do not. Echo and an old ECG settle most of the rest. {R 855, 868}
:::

# Markers and other tests

## Q: Explain troponin: rise, generations, high-sensitivity and delta
sheet: Troponin elevation and generations of troponin/ delta troponin imp
star: 1
say: Troponin I and T are structural proteins of heart muscle. They rise from 2 to 3 hours, and MI needs a value above the 99th percentile that rises or falls, plus clinical evidence of ischaemia.

### Kinetics

- **Rises** 2–3 h after onset. **Stays up** 7 days or more. {R 872} **Peaks** at about 12–24 h. [Std]
- **Two phases:** the free cytosolic pool leaks first, then the slow breakdown of muscle fibres keeps it raised. {R 872}

### Generations

| Assay | What it adds |
| --- | --- |
| 1st–3rd | Improved specificity for the heart, higher detection limits [Std] |
| 4th, conventional | Finds about 80% of MI within 2–3 h of arrival. Usually undetectable in healthy people {T 333} {R 872} |
| 5th, **high-sensitivity** | Ten times the analytical sensitivity. Detectable in over 50% of healthy people. Reported in ng/L {T 333} {R 872} |

### Delta troponin

- **Definition:** the change between two samples. It separates **acute** injury (moving) from **chronic** elevation (flat), as in renal failure. {T 342, 343}
- **High-sensitivity:** 0 and 1 h, or 0 and 2 h, inside a validated pathway with ECG and score. Over 99% sensitive for 30-day events. {R 872}
- **Conventional:** 0 and 3 h with the HEART Pathway. {R 877}
- **What counts as a rise:** use your assay’s own cut-off. When the first value is already raised, a change over 20% is the usual rule. [Std]
- **One undetectable high-sensitivity value** can exclude MI only in a low-risk patient whose pain began more than 3 h ago. {R 872}

:::alert Do not wait for troponin in STEMI
ST elevation with symptoms is enough to reperfuse. {T 342}
:::

## Q: What else raises troponin? Which troponin is more sensitive and specific?
sheet: Other condition for higjer level of troponins amd what is more sensitive and specofic troponin for mi
say: Troponin shows injury, not its cause. Cardiac and systemic illness both raise it. I and T are equally good for MI, but T is raised more often in renal failure, so I is preferred there.

| Group | Causes |
| --- | --- |
| Heart, not ACS | Heart failure, myocarditis, pericarditis, LVH, arrhythmia, contusion, dissection, takotsubo, cardioversion or ablation {R 872} {T 333} |
| Lung | PE, pulmonary hypertension, respiratory failure {T 333} |
| Brain | Stroke, subarachnoid haemorrhage {T 333} |
| Systemic | Sepsis, renal failure, burns, multiple trauma, extreme exertion, drug toxicity {R 872} {T 333} |

**I or T?** {T 333} {R 872}
- For diagnosis and prognosis in ACS they are **equivalent**.
- In renal disease T is raised in 15–50%, I in under 10%.
- **High-sensitivity** assays of either are more sensitive for MI (94–96%, against 85–90%) but less specific.

*In a dialysis patient:* compare with the old value and repeat it. Do not blame the kidney without a baseline. {R 872}

## Q: Name the other cardiac enzymes and when they peak
sheet: Other enzymes with their peak level of detection in blood
say: Myoglobin is first to rise, CK-MB follows, and LDH is last. All have been replaced by troponin.

| Marker | Starts | Peaks | Normal by | Point |
| --- | --- | --- | --- | --- |
| Myoglobin | 1–2 h | 5–7 h | 24 h | Earliest, not specific {R 873} |
| CK-MB | 3 h | 20–24 h | 2–3 days | Useful for **reinfarction**, as it clears early {R 873} [Std] |
| **Troponin I or T** | 2–3 h | 12–24 h | 7 days or more | The marker of choice {R 872} [Std] |
| AST | 6–12 h | 24–48 h | 3–5 days | Historical [Std] |
| LDH | 12–24 h | 48–72 h | 8–14 days | Historical, LDH1 above LDH2 [Std] |

**Newer:** heart-type fatty acid binding protein and ischaemia-modified albumin rise early but are not in routine use. {R 873} **BNP** adds prognosis, not diagnosis. {T 343}

## Q: Which investigations do you send in MI, and why?
sheet: Investigations need to be sent in mi amd theor rationale
say: ECG first, then troponin. The others look for a mimic, a complication, or a risk of bleeding.

| Test | Why |
| --- | --- |
| Serial 12-lead ECG, with V7–V9 and V4R | Diagnosis, vessel, eligibility for reperfusion {R 855, 867} |
| Troponin, serial | Confirms infarction and gives prognosis {R 872} |
| Chest X-ray | Oedema, wide mediastinum, pneumothorax. Must not delay reperfusion {R 205} |
| Bedside echo | Wall motion, right ventricle, tamponade, valves {R 874} |
| CBC, platelets | Anaemia as a cause; baseline before anticoagulants [Std] |
| PT/INR, aPTT | Contraindications to lysis; heparin baseline {T 346} |
| Creatinine | Enoxaparin dose, contrast risk {R 884} |
| Potassium, magnesium | Low levels cause VT and VF. Correct them {T 348} [Std] |
| Glucose, HbA1c | Diabetes, and severe hyperglycaemia worsens outcome [Std] |
| Lipids within 24 h | Baseline for statin treatment [Std] |
| Blood group | Possible surgery or bleeding [Std] |

## Q: Which echo findings must not be missed?
sheet: Echo findings not be missed in mi
say: Regional wall motion abnormality first. Then I look for each killer: tamponade, septal rupture, papillary muscle rupture, right ventricular infarct, thrombus, and an aortic flap.

| Finding | Means | Act |
| --- | --- | --- |
| Regional wall not moving or thinning | Ischaemia or infarct. Seen in up to 90% during pain | Supports ACS {R 874} |
| Fluid with collapsing right heart | Free wall rupture or tamponade | Surgeon now {R 854, 874} |
| Colour jet across the septum | Septal rupture | Surgeon, balloon pump {R 854} |
| Flail leaflet, severe MR | Papillary muscle rupture | Surgeon, balloon pump {R 854} |
| Large, still right ventricle | Right ventricular infarct, or PE | Fluid; avoid nitrates {R 862} |
| Apical thrombus | Stroke risk | Anticoagulate [Std] |
| Aortic root flap or new AR | Dissection causing the MI | No lysis {T 346} |
| Low ejection fraction | Prognosis, shock risk | Plan support {R 854} |

**Limits:** wall motion may be normal in small infarcts and after pain settles. An old scar looks the same as a new one. A normal study during pain has about 98% negative predictive value. {R 874}

## Q: Which murmurs matter in acute MI?
sheet: Murmurs in acute mi and their relevancr
say: A new harsh systolic murmur with sudden collapse means a ruptured papillary muscle or septum until echo proves otherwise. Both need a surgeon.

| | Papillary muscle rupture | Septal rupture |
| --- | --- | --- |
| Murmur | Holosystolic at the apex, to the axilla. **May be soft or absent** | Loud, harsh, holosystolic at the left lower sternal edge |
| Thrill | Rare | Common |
| Infarct | Inferior, often small | Anterior or extensive |
| When | Day 3–5 | Day 3–5 |
| Picture | Flash pulmonary oedema | Shock with biventricular failure |
| Test | Doppler echo | Doppler echo; oxygen step-up over 10% from right atrium to ventricle |
| Bridge | Balloon pump, vasodilator, inotrope | Same |
| Cure | Surgery | Surgery |

{R 854} {T 350, 353}. The biventricular picture and vasodilator use are standard teaching. [Std]

- **Why the papillary murmur may be quiet:** left atrial and ventricular pressures equalise quickly, so little gradient is left. [Std]
- **Why inferior MI:** the posteromedial papillary muscle has a single supply, usually the right coronary. {T 350}
- **Early diastolic murmur:** aortic regurgitation from a **dissection**. Do not give lysis. {R 995}
- **Scratchy, three-part sound:** a pericardial rub, not a murmur. {R 965} [Std]

# Scores

## Q: Describe the TIMI score
sheet: TIMI / scoring in mi
say: TIMI for NSTE-ACS has seven yes-or-no items worth one point each. It predicts death, MI or urgent revascularisation at 14 days.

:::mnemonic AMERICA | The seven TIMI items for unstable angina and NSTEMI
A | Age | 65 or over
M | Markers | Raised troponin
E | ECG | ST deviation of 0.5 mm or more
R | Risk factors | Three or more for coronary disease
I | Ischaemia | Two or more episodes in 24 h
C | Coronary stenosis | Known, 50% or more
A | Aspirin | Used in the last 7 days
:::

| Points | 14-day events |
| --- | --- |
| 0–1 | 5% |
| 2 | 8% |
| 3 | 13% |
| 4 | 20% |
| 5 | 26% |
| 6–7 | 41% |

The items and percentages come from the original TIMI study, not Rosen. [Std]

- **Use:** 3 or more favours an early invasive strategy. [Std]
- **Limit:** TIMI and GRACE were built for patients **already admitted** with ACS. They are not made for discharging patients from the ED. Use HEART or EDACS for that. {R 875}
- **TIMI flow** is a different thing: flow on angiography from grade 0 (none) to 3 (normal). Grade 3 at 90 minutes gives the best survival. {R 884}

## Q: Explain the HEART score and the HEART Pathway
sheet: Heart score and heart pathway
say: HEART scores five items from 0 to 2: history, ECG, age, risk factors and troponin. A score of 0 to 3 with negative serial troponins allows safe discharge.

| | 0 | 1 | 2 |
| --- | --- | --- | --- |
| **H**istory | Non-specific | Mixed | Specific for ACS |
| **E**CG | Normal | Repolarisation change, LBBB, LVH, paced | Significant ST deviation |
| **A**ge | Under 45 | 45–64 | 65 or over |
| **R**isk factors | None | 1–2 | 3 or more, or known atherosclerosis |
| **T**roponin | Normal | 1–3 times the limit | Over 3 times the limit |

| Score | 6-week major events | Plan |
| --- | --- | --- |
| 0–3 | 1.7% | Discharge |
| 4–6 | 12–17% | Observe and test |
| 7–10 | 50–65% | Early invasive care |

Table and outcomes: {R 877}

:::flow The HEART Pathway
> Rosen p. 877. It adds troponin at 0 and 3 hours to the score.
a @1,1-3 start | Possible ACS, no STEMI | HEART score, troponin at 0 and 3 h
b @2,1 ok | Under 4, both troponins negative | Discharge, early follow-up
c @2,2 do | Under 4 with a positive troponin, or 4 and over with negative ones | Observation and testing
d @2,3 danger | 4 or more, troponin positive | Admit, call cardiology
a -> b
a -> c
a -> d
:::

*Why add serial troponin:* the score alone can miss an early MI, because one sample may be taken before troponin rises. {R 872, 877}

# Treatment

## Q: How do you manage acute MI?
sheet: Management of mi
say: Resuscitate, give aspirin, a P2Y12 inhibitor and heparin, relieve pain, and open the artery. PCI if it can be done within 90 to 120 minutes, otherwise fibrinolysis within 30 minutes.

### Drugs in the ED

| Drug | Dose | Reason and caution |
| --- | --- | --- |
| **Aspirin** | ==324 mg chewed==, not enteric-coated | Cuts mortality 23%. Avoid in true allergy, bleeding, suspected dissection {R 882} |
| **Clopidogrel** | 600 mg for PCI, 300 mg with lysis. **No loading dose over 75 years** if lysed | Works with aspirin {T 344} {R 882} [Std] |
| **or Ticagrelor** | 180 mg, then 90 mg twice daily | Faster and reversible {T 344} |
| **or Prasugrel** | 60 mg once anatomy is known | Never after a stroke or TIA {T 344} {R 882} |
| **Heparin** | ==60 U/kg (max 4000), then 12 U/kg/h (max 1000)== | aPTT 1.5–2.5 times control {T 344} |
| **or Enoxaparin** | With lysis: 30 mg IV, then 1 mg/kg SC 12-hourly. GFR under 30: once daily | Preferred with lysis; heparin preferred for PCI {T 344} {R 884} |
| **Nitroglycerin** | 0.4 mg under the tongue, up to 3. IV from 10 µg/min | Only if systolic is over 90. **Not** in right ventricular infarct, or after sildenafil (24 h) or tadalafil (48 h) {R 881} {T 348} |
| **Morphine** | 2–4 mg IV, repeat every 5–30 min | For pain despite nitrates. Watch pressure {R 881} |
| **Oxygen** | Only if SpO₂ is under 94% or breathless | Extra oxygen can enlarge the infarct {R 880} |

### Then

1. **Reperfuse** (next question).
2. **Within 24 h, on the ward:** oral beta blocker if there is no failure, shock or block; ACE inhibitor; high-dose statin. {R 881}
3. **Avoid early IV beta blockers.** They raise the risk of shock. Reserve metoprolol 5 mg IV for severe hypertension or tachyarrhythmia. {R 881}
4. **Admit** to a cardiac care unit.

:::alert Right ventricular infarct is different
Inferior MI, low pressure, raised neck veins, clear lungs. Give normal saline up to 1–2 L, then an inotrope. No nitrates, no diuretics, reperfuse early. *Reason:* the failing right ventricle depends on filling pressure. {T 351}
:::

:::alert Cardiogenic shock
Emergency PCI or CABG whatever the delay. {R 888} Norepinephrine first, add dobutamine once systolic is 90 or more. {T 354, 356} Look for a mechanical cause on echo.
:::

## Q: What are the time targets for PCI and thrombolysis?
sheet: Time for pci and thrombolysis/ door to needle/ door to pci
say: ECG within 10 minutes, needle within 30 minutes, balloon within 90 minutes, or 120 minutes if the patient must be transferred.

:::numbers
≤10 min | door to ECG
≤30 min | door to needle
≤90 min | first contact to device, PCI hospital
≤120 min | first contact to device, with transfer
≤12 h | from onset for fibrinolysis
≤24 h | catheterisation after successful lysis
:::

{R 205, 885, 887} {T 343}

- **Why it matters:** every 30-minute delay to PCI raises 12-month mortality by a relative 7.5%. {R 879}
- **Where time is lost, the four Ds:** door, data (ECG), decision, drug or device. {R 879}
- **“First medical contact” has replaced “door”**, because the clock starts with the ambulance. {T 343}
- **2025 guideline:** keeps 90 and 120 minutes, advises lysis when PCI would take over 120 minutes, and angiography 2–24 h afterwards. [U: ACC/AHA ACS guideline, 2025]

## Q: Indications for thrombolysis, drugs and doses, and how do you monitor the response?
sheet: Indication of iv thrombolysis and how will u monitor the response amd dose of alteplase tecetiplase imp
star: 1
say: STEMI within 12 hours of onset when PCI cannot be done within 120 minutes and there is no contraindication. Tenecteplase is preferred, as a single weight-based bolus.

### Indications {R 885}

- Ischaemic symptoms for **12 hours or less**, and
- ST elevation of 1 mm or more in two contiguous leads (V2–V3: 2 mm in men over 40, 2.5 mm in younger men, 1.5 mm in women), and
- PCI not possible in time
- **Consider** in isolated posterior MI
- **Not** for ST depression, unstable angina, or a new LBBB alone

### Doses {T 344}

| Tenecteplase: one bolus over 5 seconds | Dose |
| --- | --- |
| Under 60 kg | ==30 mg== |
| 60 to under 70 kg | ==35 mg== |
| 70 to under 80 kg | ==40 mg== |
| 80 to under 90 kg | ==45 mg== |
| 90 kg and over | ==50 mg== |

| Other agent | Dose |
| --- | --- |
| **Alteplase, over 67 kg** | ==15 mg bolus, 50 mg over 30 min, 35 mg over 60 min== (100 mg in 90 min) |
| **Alteplase, 67 kg or less** | 15 mg bolus, 0.75 mg/kg over 30 min (max 50), 0.5 mg/kg over 60 min (max 35) {T 344, 1502} |
| **Reteplase** | 10 U over 2 min, repeat at 30 min |
| **Streptokinase** | 1.5 million U over 60 min. Not twice in a lifetime |

- **Why tenecteplase:** single bolus, 14 times more fibrin-specific than alteplase, fewer non-cerebral bleeds in late presenters. {R 885}
- **Over 75 years:** halve the tenecteplase dose, after the STREAM trial. [Std]
- **Always with it:** aspirin, clopidogrel, and enoxaparin or heparin for at least 48 hours. {T 346}

### Monitoring the response

| Watch | Success | Failure |
| --- | --- | --- |
| Pain | Gone or much better | Persists |
| ECG at 60 and 90 min | ST falls by **50% or more** in the worst lead | Less than 50% |
| Rhythm | Accelerated idioventricular rhythm: harmless, do not treat | VT, VF, shock |
| Enzymes | Early, high CK-MB peak (washout) | Late peak |

Rosen judges failure by continuing pain or ST elevation {R 886}. The 50% rule, rhythm and washout are standard teaching. [Std]

**If it fails:** transfer at once for **rescue PCI**. Do not repeat the fibrinolytic. {R 886}

**Watch for bleeding:** neurological checks and blood pressure every 15 minutes at first. [Std] Headache, vomiting, confusion or a sudden rise in pressure means intracranial haemorrhage: stop heparin and lytic, and get a CT. It occurs in 0.5–1% of patients. {T 346}

## Q: Contraindications to thrombolysis?
sheet: Contraindication of iv thrombolysis
say: Absolute: any past intracranial haemorrhage, an intracranial lesion, ischaemic stroke within 3 months, active bleeding, or suspected dissection.

| Absolute | Relative |
| --- | --- |
| Any previous intracranial haemorrhage | Blood pressure over 180/110 that does not settle |
| Structural vascular lesion, such as an AVM | Ischaemic stroke over 3 months ago |
| Intracranial tumour | Anticoagulants, INR over 2–3; bleeding tendency |
| Ischaemic stroke within 3 months | Major surgery within 3 weeks; trauma within 2 weeks |
| Active internal bleeding (not menses) | Internal bleeding within 2–4 weeks; active peptic ulcer |
| Suspected aortic dissection or pericarditis | CPR over 10 minutes; non-compressible vessel puncture |
| Major head or facial injury within 3 months | Pregnancy |
| Brain or spinal surgery within 2 months | Haemorrhagic diabetic retinopathy; past streptokinase, for streptokinase only |

{T 346} {R 885, 886}

:::check Blood pressure limit
The books disagree. Tintinalli prints 180/100 as relative {T 346}. Rosen calls a pressure staying over 200/120 despite treatment a contraindication {R 885}. The ACC/AHA list uses **180/110**. [Std] Treat the pressure first, then reassess.
:::

**These are not contraindications:** age alone, menstruation, background diabetic retinopathy, a past MI or bypass, and short CPR. {R 885, 886}

*If contraindicated:* go for PCI, even with a longer transfer. {R 887}

# Afterwards

## Q: What are the complications of MI?
sheet: Complications of mi
say: I group them as electrical, pump failure, mechanical, inflammatory and embolic, and I give the time each appears.

| Group | Complication | When and what |
| --- | --- | --- |
| **Electrical** | VF | 4–5%. 60% of it within 4 h, so monitor from the door {R 854} |
| | Bradycardia and AV block | 25–30%. Early inferior block responds to atropine {R 854} |
| | AF, VT, idioventricular rhythm | First 24 h {T 349} |
| **Pump** | Heart failure | 15–20% at presentation {T 350} |
| | Cardiogenic shock | Up to 10% of STEMI {R 887} |
| **Mechanical** | Free wall rupture | One-third within 24 h, rest on days 3–5. Tamponade, PEA {R 854} |
| | Septal or papillary rupture | Days 3–5. New murmur, flash oedema {R 854} |
| | Aneurysm | Weeks. Fixed ST elevation {R 863} [Std] |
| **Inflammatory** | Infarct pericarditis | First week. Pleuritic pain, rub {R 854} |
| | Dressler syndrome | 1 week to months. Fever, effusions {R 854} |
| **Embolic** | Mural thrombus, stroke | About 1% {R 854} |
| **Of treatment** | Bleeding, intracranial haemorrhage, groin false aneurysm | {R 855} {T 346} |
| **Ischaemic** | Reinfarction, post-infarct angina | Any time {T 351} |

:::tip Treating the pericarditis
Aspirin 650 mg every 4–6 h, or colchicine. Avoid ibuprofen: it blocks aspirin’s antiplatelet effect and thins the scar. {T 350, 351}
:::

:::check Two books, two answers
Rosen’s pericardial chapter treats delayed post-MI pericarditis with ibuprofen or indomethacin {R 965}. Tintinalli avoids ibuprofen after MI {T 350, 351}. Aspirin satisfies both.
:::

## Q: What is MINOCA?
sheet: MINOCA
say: Myocardial infarction with non-obstructive coronary arteries: a proven MI, no stenosis of 50% or more on angiography, and no other cause for it.

**All three are needed** [U: AHA scientific statement on MINOCA, 2019]
1. Criteria for acute MI are met (troponin rise or fall plus clinical ischaemia)
2. No stenosis of **50% or more** in any major epicardial artery
3. No other specific diagnosis, such as sepsis, PE or myocarditis

| Causes of true MINOCA | Mimics to exclude |
| --- | --- |
| Plaque rupture or erosion that has reopened | Myocarditis |
| Coronary spasm | Takotsubo |
| Microvascular dysfunction | Cardiomyopathy |
| Coronary embolism or thrombophilia | PE |
| Spontaneous coronary dissection | Sepsis, renal failure |

- **Key test:** cardiac MRI. It confirms infarction and exposes myocarditis or takotsubo. [U: AHA scientific statement on MINOCA, 2019]
- **Treat the cause:** aspirin and statin for plaque; calcium channel blocker for spasm; anticoagulation for embolism; usually conservative care for dissection. [Std]
- **ED message:** it is a diagnosis made **after** angiography. Treat as ACS until then.

Rosen does not use the term, but notes that about 10% of MIs come from spasm without significant coronary disease. {R 852}
