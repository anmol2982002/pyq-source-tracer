---
title: COPD
icon: wind
order: 4
sheet: COPD
chapters: 60, 2, 10
blurb: Spirometry, GOLD, oxygen targets, NIV, HACOR and ventilator settings, with the reason for each number.
keywords: chronic obstructive pulmonary disease emphysema bronchitis BiPAP NIV HACOR auto PEEP plateau pressure mMRC spirometry nebulisation Venturi clubbing
---

## Algorithm: acute exacerbation of COPD

:::flow Exacerbation of COPD in the ED
> Rosen pp. 810–815. Start treatment before the tests come back.
a @1,1-3 start | Known or likely COPD, now more breathless | Sit up, monitor, ECG | **Oxygen to SpO₂ 88–92%** | Blood gas, chest X-ray or lung ultrasound
b @2,1-3 do | Everyone gets | Salbutamol 2.5–5 mg + ipratropium 0.5 mg, **air-driven** | Prednisolone 40 mg | Antibiotic if sputum is purulent with more dyspnoea or volume
c @3,1-3 ask | Is it only COPD? | Look for pneumothorax, pneumonia, PE, heart failure, MI
d @4,1 ok | pH over 7.35, improving | Nebulise hourly, then 2–4 hourly | Home if back to baseline with support
e @4,2 do | **pH 7.35 or less, PaCO₂ 45 or more**, or tiring | Start NIV | IPAP 12–15, EPAP 5
f @4,3 danger | Arrest, vomiting, facial trauma, or coma not due to CO₂ | No NIV
g @5,2 ask | Recheck at 1–2 h | pH, rate, consciousness, HACOR
h @6,2 ok | Better | Continue NIV, admit to HDU
i @6,3 danger | Worse or no better | **Intubate** | Rate 10–14, tidal volume up to 8 mL/kg, long expiration
a -> b
b -> c
c -> d
c -> e
c -> f
e -> g
g -> h : Yes
g -> i : No
f -> i {lane=right}
:::

If the patient has a do-not-intubate decision, NIV is the ceiling of care. Agree this before starting. {R 812}

# Definition and assessment

## Q: Define COPD
sheet: Define copd
say: A common, preventable and treatable lung disease with persistent respiratory symptoms and airflow limitation, due to airway or alveolar damage from noxious particles or gases. It is confirmed by a post-bronchodilator FEV1/FVC below 0.7.

- **Chronic bronchitis**, defined by symptoms: productive cough on most days for 3 months in each of 2 consecutive years. {R 807}
- **Emphysema**, defined by anatomy: permanent enlargement of air spaces beyond the terminal bronchioles with destroyed walls. {R 807} [Std]
  - *Centriacinar:* upper lobes, smokers
  - *Panacinar:* lower lobes, alpha-1 antitrypsin deficiency
- **Exacerbation:** worsening of symptoms beyond day-to-day variation that needs extra treatment. {R 809}

**Risk factors:** smoking, age over 40, occupational dust, indoor smoke from biomass fuel, air pollution, alpha-1 antitrypsin deficiency. {R 806} Only about 15% of smokers develop it. {T 467}

## Q: Compare obstructive and restrictive disease on spirometry
sheet: Obstructive versus restrictive /spirometry
say: Obstruction is a low FEV1/FVC ratio, below 0.7. Restriction is a normal or high ratio with a low FVC, confirmed by a low total lung capacity.

| | Obstructive | Restrictive |
| --- | --- | --- |
| Problem | Air cannot get **out** | Air cannot get **in** |
| FEV1 | Much reduced | Reduced |
| FVC | Normal or reduced | Reduced |
| **FEV1/FVC** | **Below 0.7** | **Normal or raised** |
| TLC, RV | Raised (air trapping) | Reduced |
| Flow–volume loop | Scooped-out expiration, shifted left | Tall, narrow, shifted right |
| DLCO | Low in emphysema, normal in asthma | Low if lung disease, normal if chest wall |
| Examples | COPD, asthma, bronchiectasis | Fibrosis, effusion, kyphoscoliosis, neuromuscular weakness, obesity |

The 0.7 cut-off and raised RV and TLC: {R 808, 809}. The rest is standard teaching. [Std]

- **Why does the ratio fall?** Narrow, floppy airways slow the first second more than the total volume. [Std]
- **Asthma or COPD?** Repeat after a bronchodilator. A rise in FEV1 of 12% and 200 mL suggests asthma. [Std]
- **In the ED:** spirometry is unreliable in a breathless patient. Do not use it to decide treatment. {T 469}

## Q: Describe the GOLD classification
sheet: Gold classification imp
star: 1
say: First confirm FEV1/FVC below 0.7. Then grade 1 to 4 by FEV1, and group A, B or E by symptoms and exacerbations. The grade tells severity; the group guides treatment.

| Grade | FEV1, % predicted, after bronchodilator |
| --- | --- |
| **GOLD 1**, mild | 80 or more |
| **GOLD 2**, moderate | 50–79 |
| **GOLD 3**, severe | 30–49 |
| **GOLD 4**, very severe | Under 30 |

{R 809}

### Groups

| Group | Exacerbations in the past year | Symptoms | First treatment |
| --- | --- | --- | --- |
| **A** | None that count | mMRC 0–1, CAT under 10 | One bronchodilator |
| **B** | None that count | mMRC 2 or more, CAT 10 or more | LABA + LAMA |
| **E** | Frequent or severe | Any | LABA + LAMA; add inhaled steroid if eosinophils are 300 or more |

[U: GOLD report, 2026] Symptom cut-offs: [Std]

:::update ABCD is out of date
Rosen prints the 2020 ABCD table {R 809}. GOLD merged C and D into **E** in 2023. Group E used to need two moderate exacerbations or one admission. The 2026 report lowers it to **one** moderate or severe exacerbation. [U: GOLD report, 2026]
:::

*Why two systems?* FEV1 correlates poorly with symptoms and quality of life. {R 809} {T 467}

## Q: Grade breathlessness on the mMRC scale
sheet: Mmrc grading of dyspnea imp*
star: 1
say: Five grades, 0 to 4, from breathless only on strenuous exercise to too breathless to leave the house.

| Grade | Breathless when |
| --- | --- |
| **0** | Only with strenuous exercise |
| **1** | Hurrying on the level or walking up a slight hill |
| **2** | Walks slower than people of the same age, or stops at own pace on the level |
| **3** | Stops after about 100 metres, or a few minutes on the level |
| **4** | Too breathless to leave the house, or on dressing |

[Std] Rosen uses the scale for grouping but does not print it. {R 809}

**Use:** grade 2 or more puts the patient in group B. [Std] In an exacerbation, ask for the grade **before** this illness: it guides goals of care.

## Q: Clinical features of COPD. What do clubbing and cyanosis tell you?
sheet: Clinical features /clubbing /cyanosis
say: Progressive breathlessness, chronic cough and sputum in a smoker, with a hyperinflated chest, wheeze and prolonged expiration. Cyanosis means hypoxaemia. Clubbing is not a feature of COPD, so I look for cancer or bronchiectasis.

| Look | Find |
| --- | --- |
| General | Tripod position, pursed lips, accessory muscles, wasting {T 467, 468} |
| Hands | Tar stains, **flapping tremor**, bounding pulse (CO₂ retention) [Std] |
| Chest | Barrel shape, reduced expansion, hyper-resonant, quiet breath sounds, wheeze {T 467} |
| Heart | Raised neck veins, loud P2, right ventricular heave, ankle swelling: cor pulmonale {T 467} [Std] |
| Mind | Drowsy or confused: hypercapnia. Needs a gas now {T 467} |

### Cyanosis {R 102, 104}

- **Central:** tongue and lips. Low arterial saturation or abnormal haemoglobin. Seen once deoxygenated haemoglobin reaches about 5 g/dL [Std], so **anaemia hides it** and polycythaemia shows it early.
- **Peripheral:** fingers only, tongue pink. Poor flow: cold, shock, vessel disease.
- **SpO₂ stuck at 85%** whatever oxygen you give: think methaemoglobinaemia.

### Clubbing

- **Causes:** lung cancer, bronchiectasis, empyema, fibrosis, cyanotic heart disease, endocarditis, cirrhosis, inflammatory bowel disease. {R 104, 105} [Std]
- **Grades:** 1 fluctuant nail bed; 2 lost nail-fold angle (Schamroth window gone); 3 bulbous tip; 4 painful wrists and ankles from periostitis. [Std]

:::alert Clubbing in COPD
Do not blame the COPD. Arrange chest imaging for **bronchogenic carcinoma** or bronchiectasis. [Std]
:::

## Q: What is the single-breath test?
sheet: Single breathe test imp
star: 1
say: At the bedside it is the single-breath count. The patient breathes in fully and counts aloud at a normal pace, about two numbers a second. A normal adult reaches 40 to 50. Below 15 to 20 suggests a severely reduced vital capacity.

| Test | How | Meaning |
| --- | --- | --- |
| **Single-breath count** | Deep breath, count aloud at about 2 per second | Normal 40–50. Under 15–20 suggests vital capacity under about 15–20 mL/kg [Std] |
| **Breath-holding (Sabrasez)** | Deep breath, hold | Normal over 25 s. Under 15 s is poor reserve [Std] |
| **Single-breath DLCO** | Inhale trace CO, hold 10 s, exhale | Low in emphysema, fibrosis, PE [Std] |
| **Single-breath nitrogen** | One breath of 100% O₂, measure exhaled N₂ | Closing volume, a sign of small-airway disease [Std] |

- **Why it helps:** it needs no equipment and can be repeated. A **falling** count is the warning. [Std]
- **Where it matters most:** neuromuscular weakness such as myasthenia and Guillain-Barré. Tintinalli uses counting from 1 to 25 in one breath to screen these patients. {T 1160}
- **In COPD:** it tracks progress only. The decision on ventilation rests on the clinical state and pH. {R 812}

If the examiner means a laboratory test, they usually want **DLCO**.

## Q: What is the differential diagnosis of COPD?
sheet: D/ds of copd imp
star: 1
say: For the chronic disease: asthma, heart failure, bronchiectasis, tuberculosis. For an acute exacerbation I must exclude pneumothorax, PE, pneumonia, heart failure and MI.

| Diagnosis | Points to it |
| --- | --- |
| **Asthma** | Young, variable, family history, reversible {T 469} |
| **Heart failure** | Orthopnoea, raised neck veins, basal crackles. BNP under 100 makes it unlikely {T 469} |
| **Pneumothorax** | Sudden, one side quiet. A bulla can mimic it: CT if unsure {R 811} |
| **PE** | No clear trigger, pleuritic pain, new right heart failure. Found in 20–25% of severe unexplained exacerbations {R 810} {T 469} |
| **Pneumonia** | Fever, focal signs, consolidation {T 469} |
| **ACS** | ECG and troponin. Breathlessness may be the only symptom {T 469} |
| **Bronchiectasis** | Copious sputum, clubbing, coarse crackles [Std] |
| **Tuberculosis** | Weight loss, night sweats, upper-lobe disease [Std] |
| **Lung cancer** | Haemoptysis, clubbing, weight loss [Std] |
| **Metabolic acidosis, sepsis** | Fast breathing with a clear chest {R 810} |

# Oxygen

## Q: What SpO2 do you aim for, and why?
sheet: Spo2 levels to be maintained uimp * and why
star: 2
say: 88 to 92 percent, with a PaO2 of just over 60. Lower starves the tissues; higher raises CO2.

:::numbers
88–92% | target SpO₂
over 60 mmHg | target PaO₂
:::

{R 812}

### Why not higher? {R 812}

1. **V/Q mismatch, the main reason.** Hypoxia normally shuts vessels to poorly ventilated alveoli. Oxygen reopens them, so blood flows where no CO₂ can leave.
2. **Haldane effect.** Oxygenated haemoglobin carries less CO₂, so CO₂ is released into plasma. A normal person breathes more; a tired COPD patient cannot.
3. **Loss of hypoxic drive.** The textbook answer, but only a minor part.

### Why not lower?

Hypoxia kills faster than hypercapnia. It causes arrhythmia, pulmonary vasoconstriction and arrest. [Std]

:::alert Never withhold oxygen
If the patient is severely hypoxic, give what is needed, then titrate down. Recheck the gas after 20–30 minutes. {T 469} If CO₂ rises with acidosis, **start NIV**. Do not simply remove the oxygen. [Std]
:::

## Q: How does a pulse oximeter work, and when is it wrong?
sheet: Pulse ox
say: It shines red light at 660 nm and infrared at 940 nm through a pulsing vessel. The ratio absorbed gives the percentage of oxygenated haemoglobin.

- **Principle:** deoxyhaemoglobin absorbs more red; oxyhaemoglobin absorbs more infrared. Only the pulsatile part is counted. {R 104} [Std]

| Error | Effect |
| --- | --- |
| Carbon monoxide | **Falsely normal or high** {R 104, 105} [Std] |
| Methaemoglobin | Fixed near **85%** {R 104} |
| Shock, cold, vasopressors | Weak signal, unreliable {R 104} |
| Movement, nail polish, bright light | False low [Std] |
| Dark skin | May read a few percent **high** [Std] |
| Severe anaemia | Saturation normal, oxygen content low [Std] |
| Below 70–80% | Inaccurate [Std] |

- **It says nothing about ventilation.** On oxygen, SpO₂ may be 95% while PaCO₂ is 100. Get a blood gas. [Std]
- **Lag:** a finger probe runs 30–60 s or more behind the arteries, which matters during intubation. [Std]
- **Saturation gap** between calculated and oximeter values: ask for co-oximetry. {R 105}

## Q: Describe the oxygen delivery devices
sheet: Oxygen delivery devices imp*
star: 1
say: Variable-performance devices are nasal prongs, simple mask and non-rebreather. Fixed-performance devices are Venturi and high-flow nasal oxygen. In COPD I choose a Venturi mask at 24 or 28 percent.

| Device | Flow, L/min | FiO₂ | Use and limits |
| --- | --- | --- | --- |
| Nasal prongs | 2–5 | 20–40% | Can eat and talk. About 4% per litre [Std] {T 174} |
| Simple mask | 6–10 | 40–60% | Never under 5 L/min: CO₂ is rebreathed [Std] {T 174} |
| **Venturi** | By colour | 24, 28, 31, 35, 40, 60% | **Exact FiO₂**. First choice in COPD {T 469} [Std] |
| Non-rebreather | 10–15 | 60–70% in practice | Reservoir must stay full. Use with care in COPD {T 174, 181, 469} |
| High-flow nasal | Start 40, up to 60 | 21–100% | Warm, humid, clears dead space, 1–3 cm PEEP {R 27, 28} |
| Bag-valve-mask with reservoir | 15 | Near 100% | Apnoea, preoxygenation [Std] |
| NIV | By machine | Titrate | Supports ventilation as well {R 27} |

**Venturi colours** [Std]: blue 24% (2 L), white 28% (4 L), orange 31% (6 L), yellow 35% (8 L), red 40% (10 L), green 60% (15 L).

- **Why is Venturi exact?** Oxygen through a narrow jet draws in a fixed proportion of air. Total flow exceeds the patient’s inspiratory flow, so breathing pattern does not alter FiO₂. [Std]
- **Why are the others variable?** A breathless patient inhales 60 L/min or more, so room air dilutes the oxygen. [Std]

:::check Non-rebreather
Tintinalli’s table says “near 100%” {T 174}, but its intubation chapter gives **60–70%** at 15 L/min, and 90–97% at flush rate {T 181}. The second is the realistic figure.
:::

# Drugs

## Q: Nebulisation: drugs, dose and frequency
sheet: Nebulisation dose and frequency *
star: 1
say: Salbutamol 2.5 to 5 mg with ipratropium 0.5 mg, driven by air. Every 20 minutes for the first hour if severe, then hourly, then every 2 to 4 hours.

| Drug | Dose | How often |
| --- | --- | --- |
| **Salbutamol** | ==2.5–5 mg== nebulised {T 70}, or 4–8 puffs by spacer [Std] | 20–60 min at first, then 2–4 hourly {R 811} {T 469} |
| **Ipratropium** | ==0.5 mg== nebulised {T 469} | With salbutamol, then 4–6 hourly [Std] |
| **Budesonide** | 1–2 mg nebulised [Std] | Optional if systemic steroid cannot be given [Std] |

- **How salbutamol works:** β₂ receptor, raised cyclic AMP, smooth muscle relaxes. {R 811}
- **How ipratropium works:** blocks muscarinic receptors. {R 811} {T 468}
- **Why air-driven?** Oxygen at 6–8 L/min for 10 minutes can raise PaCO₂. Give oxygen by nasal prongs alongside. {T 469} [Std]
- **Spacer or nebuliser?** Equally effective. Use a nebuliser when the patient is too breathless to coordinate. {R 811}
- **No continuous nebulisation.** {R 811}
- **Watch for:** tremor, tachycardia, low potassium, raised lactate. {T 469} [Std]
- **Not recommended:** aminophylline and heliox. {R 811, 812} Magnesium is not routine. {T 470}

## Q: What is the role of steroids and antibiotics?
sheet: Antibiotics and steroids role
say: Every exacerbation needing ED care gets prednisolone 40 mg for 5 days. Antibiotics only when sputum is purulent with more dyspnoea or volume, when there is pneumonia, or when ventilated.

### Steroids {R 811}

- ==Prednisolone 40 mg by mouth daily for 5 days==. No taper. [Std]
- **Why:** less airway inflammation, quicker recovery, better oxygenation and lung function, shorter stay.
- **Why 5 days:** as good as longer courses with less harm.
- **IV only** if vomiting, in shock or unable to swallow. Absorption is equal otherwise. {T 470}
- **Watch glucose.** {T 470}

### Antibiotics {R 811}

**Give if** (Anthonisen rule): increased **purulence** plus increased dyspnoea or sputum volume; or pneumonia; or NIV or intubation is needed.

| Patient | Choose |
| --- | --- |
| Usual | Azithromycin 500 mg daily [Std] for 5 days, **or** co-amoxiclav or doxycycline for 7 days |
| Severe obstruction, bronchiectasis, ventilated, recent admission, or past *Pseudomonas* | Anti-pseudomonal cover, such as piperacillin–tazobactam or cefepime [Std] {T 470} |

- **Bugs:** *H. influenzae*, *S. pneumoniae*, *M. catarrhalis*. Bacteria cause 30–50%; viruses, mostly rhinovirus, are commoner. {R 809, 810}
- **Procalcitonin:** may reduce prescribing on the ward, but do not withhold antibiotics in the ICU. {R 811}

# Non-invasive ventilation

## Q: NIV or BiPAP in COPD: when and how?
sheet: Niv /bipap imp*
star: 1
say: First-line support for hypercapnic failure: PaCO2 45 or more with pH 7.35 or less. I start at IPAP 12 to 15 over EPAP 5 and raise IPAP until the work of breathing falls.

### Indications, any one {R 812}

- PaCO₂ 45 mmHg or more **and** pH 7.35 or less
- Severe breathlessness with fatigue or accessory muscle use
- Hypoxaemia that persists on oxygen

### How it helps

| Setting | Does | Start | Adjust |
| --- | --- | --- | --- |
| **IPAP** | Bigger breaths, clears CO₂, rests muscles | ==12–15 cmH₂O== | Up 2–3 every few minutes, maximum 25 {R 812} |
| **EPAP** | Splints airways, offsets auto-PEEP, aids oxygenation | ==5 cmH₂O== | Rarely above 8 [Std] {R 27, 812} |
| **FiO₂** | Oxygen | As needed | SpO₂ 88–92% {R 812} |

- **Evidence:** cuts intubation by 65%, shortens stay and lowers mortality (NNT 12). {R 27}
- **Before starting:** exclude pneumothorax, take a gas, explain the mask, agree what to do if it fails. {R 812}
- **Full face mask first.** {R 28}
- **Recheck at 1–2 h.** A better pH and respiratory rate within 1–4 h predict success. {R 812}

:::tip Think of the difference
IPAP minus EPAP is the pressure support. To clear **CO₂**, widen it by raising IPAP. To improve **oxygen**, raise EPAP or FiO₂. {R 28}
:::

:::check Maximum IPAP
Rosen’s COPD chapter allows up to 25 cmH₂O {R 812}. Its ventilation chapter says avoid going above 20, because of gastric distension {R 28}. Go above 20 only in COPD, slowly, with the patient watched.
:::

## Q: What are the contraindications to NIV?
sheet: Contraindication of niv uimp*
star: 2
say: Arrest, inability to protect the airway, vomiting, facial injury and uncontrolled shock. Drowsiness from CO2 alone is not a contraindication, if watched closely.

| Absolute | Relative |
| --- | --- |
| Respiratory or cardiac arrest {R 812} | Reduced consciousness **not** due to CO₂ {R 812} |
| Need for immediate intubation {R 27} | Shock or unstable arrhythmia {R 27} {T 470} |
| Facial trauma or burns, so no seal {R 812} | Agitated or uncooperative {T 470} |
| Active vomiting, high aspiration risk {R 812} | Thick, copious secretions {T 470} |
| Fixed upper airway obstruction [Std] | Recent facial, airway or upper GI surgery [Std] |
| Undrained pneumothorax [Std] | |

*Why is CO₂ narcosis allowed?* It often clears within an hour of NIV. Stay at the bedside, and intubate if there is no improvement. {R 812} [Std]

## Q: How do you recognise NIV failure? Explain the HACOR score
sheet: Failure of niv /hacore score
say: Failure means no improvement in pH, rate or consciousness after 1 to 2 hours. HACOR scores heart rate, acidosis, consciousness, oxygenation and respiratory rate; above 5 at one hour predicts failure.

### Clinical failure

- **Overall failure rate:** 10–15%. {R 812}
- **Predictors:** GCS under 11, pH staying under 7.25, rate over 35. {R 27}
- **Also:** intolerance, mask leak, secretions, new shock. {R 812} [Std]

### HACOR score, 0 to 25

| Item | Points |
| --- | --- |
| **H**eart rate | 120 or less: 0. Over 120: 1 |
| **A**cidosis, pH | 7.35 or more: 0. 7.30–7.34: 2. 7.25–7.29: 3. Under 7.25: 4 |
| **C**onsciousness, GCS | 15: 0. 13–14: 2. 11–12: 5. 10 or less: 10 |
| **O**xygenation, PaO₂/FiO₂ | Over 200: 0. 176–200: 2. 151–175: 3. 126–150: 4. 101–125: 5. 100 or less: 6 |
| **R**espiratory rate | 30 or less: 0. 31–35: 1. 36–40: 2. 41–45: 3. 46 or more: 4 |

[U: Duan et al., Intensive Care Medicine, 2017] GCS points: [Std]

- **Over 5 at 1 hour:** high risk of failure. **Intubate early**; delay raises mortality. [U: Duan et al., Intensive Care Medicine, 2017]
- **Caution:** the original score was built in **hypoxaemic** failure. A COPD version gives more weight to pH (under 7.20 scores 8) and to consciousness. Over 5 at 1–2 h means about a 50% chance of failure. [U: Duan et al., COPD version, 2019]
- HACOR is not in Rosen. Rosen’s own predictors are listed above.

:::alert Do not persist with failing NIV
Patients who failed a trial of NIV did worse than those intubated straight away. {R 27}
:::

# Intubation and the ventilator

## Q: When do you intubate a patient with COPD?
sheet: Indication of intubation *
star: 1
say: When NIV fails or cannot be used, in arrest, or when consciousness, secretions, shock or hypoxaemia cannot be controlled. The decision is clinical, not a single gas value.

- Cannot tolerate NIV, or NIV has failed
- Respiratory or cardiac arrest
- Persistently reduced consciousness
- Cannot clear secretions, or massive aspiration {T 470}
- Shock not responding to fluid and vasopressors
- Life-threatening hypoxaemia despite less invasive support

{R 812}

**Before you do it:** check the patient’s wishes. Mortality after intubation for COPD is **lower** than for other causes of respiratory failure, so do not refuse it on gloom alone. {R 812}

**During:** ketamine is a good induction agent (bronchodilator) [Std]; give a fluid bolus and have a vasopressor ready; use a wide tube, size 8 or more [Std]; **bag slowly**. *Reason:* fast bagging traps air, cuts venous return and causes arrest.

## Q: Give the ventilator settings for COPD, with reasons
sheet: *Ventilator seetings imp/i:e ratio / flow rate / flow pattern / respiratory rate / fio2/ mode /tidal volume/ auto peep/ p peak / p plat *
star: 1
say: Volume assist-control, tidal volume up to 8 mL per kg predicted weight, rate 10 to 14, PEEP 5, FiO2 for 88 to 92 percent, and a long expiration with I:E of 1:4 or more. I accept a high CO2 as long as pH is above 7.2.

| Setting | Value | Why |
| --- | --- | --- |
| **Mode** | Volume assist-control | Rests the muscles and guarantees minute volume. No mode is proven better {R 812, 813} |
| **Tidal volume** | ==Up to 8 mL/kg== predicted weight | Limits hyperinflation {R 813} |
| **Rate** | ==10–14/min== | The **most effective** way to give time to exhale. Not below 10 {R 813} |
| **Inspiratory time** | 0.8–1 s | Shorter inspiration, longer expiration {R 813} |
| **I:E ratio** | ==1:4 or longer== | At 12/min each breath lasts 5 s. One second in leaves 4 s out [Std] |
| **Flow rate** | 60–100 L/min | High flow shortens inspiration [Std] |
| **Flow pattern** | Square (constant) | Delivers volume faster than decelerating flow {R 813} |
| **FiO₂** | For SpO₂ 88–92% | As above {R 813} |
| **PEEP** | 5 cmH₂O; later up to 50–80% of total PEEP | Splints collapsing airways and makes triggering easier {R 814} |
| **pH** | Accept over 7.2 | Permissive hypercapnia. Chasing CO₂ causes air trapping {R 813, 814} |

### Peak and plateau pressure

| | Peak (Ppeak) | Plateau (Pplat) |
| --- | --- | --- |
| Shows | **Resistance** plus compliance | **Compliance**, the alveolar pressure |
| Measure | During flow | 0.5 s end-**inspiratory** hold [Std] |
| Aim | High values are expected; over 40–45, look for a cause {R 813} | **Under 30 cmH₂O** {R 813} |

| Pattern | Think of |
| --- | --- |
| High peak, normal plateau | Bronchospasm, mucus plug, kinked or bitten tube {R 814} |
| Both high | Pneumothorax, one-lung intubation, oedema, **auto-PEEP** {R 814} [Std] |

### Auto-PEEP

- **What:** air trapped because the next breath starts before the last has left. {R 810}
- **Measure:** 3–5 s end-**expiratory** hold. ==Auto-PEEP = total PEEP minus set PEEP==. Rosen’s example: 17 − 5 = 12. {R 813, 814}
- **See it:** expiratory flow does not return to zero before the next breath. [Std]
- **Harm:** low blood pressure, barotrauma, failure to trigger. {R 813, 814} [Std]

:::flow Sudden hypotension on the ventilator
> Rosen pp. 30 and 814.
a @1,1-2 danger | Ventilated COPD patient, pressure drops
b @2,1-2 do | **Disconnect the ventilator** for 10–15 s | Let the chest empty, then bag slowly on 100% oxygen
c @3,1 ok | Pressure returns | It was **auto-PEEP** | Lower the rate, then the tidal volume; bronchodilators; sedate
d @3,2 danger | Still low | Treat as **tension pneumothorax** | Decompress, then chest tube | Check tube position and fluid
a -> b
b -> c
b -> d
:::
