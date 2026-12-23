---
title: Pneumonia
icon: wind
order: 5
sheet: Pneumonia
chapters: 62, 63, 119, 120
blurb: CAP, HAP and VAP, antibiotics by organism, examination, CURB-65 and SMART-COP, X-ray, CT and lung ultrasound.
keywords: CAP HAP VAP CURB65 SMART-COP procalcitonin BLUE protocol lights criteria COVID influenza consolidation bronchial breathing
---

## Algorithm: suspected pneumonia

:::flow Suspected pneumonia in the ED
> Rosen pp. 831–838. Isolate first if influenza, COVID-19 or tuberculosis is possible.
a @1,1-3 start | Fever, cough, breathless, or an old patient newly confused | Mask and isolate if infectious | SpO₂, full vital signs | Chest X-ray or lung ultrasound
b @2,1-3 ask | Shock or respiratory failure?
c @3,1 danger | Severe: treat now | Oxygen, high-flow or intubation | Cultures, lactate | **Antibiotics within 1 hour** | Fluids, norepinephrine | ICU
d @3,2-3 do | Stable: score severity | **CURB-65** | Ask about past *Pseudomonas* or MRSA, IV antibiotics in 90 days, HIV, aspiration
e @4,1 danger | CURB-65 of 3 or more, or SMART-COP of 3 or more | Consider ICU | Beta-lactam + macrolide or quinolone | Add MRSA or *Pseudomonas* cover if at risk
f @4,2 do | CURB-65 of 2 | Admit | Ceftriaxone + azithromycin
g @4,3 ok | CURB-65 of 0–1 | Home if SpO₂ is over 90% walking, can swallow and has support | Amoxicillin or doxycycline
h @5,1-3 do | Effusion on imaging? | Tap it if large | **pH under 7.2, pus or organisms: chest drain**
a -> b
b -> c : Yes
b -> d : No
d -> e
d -> f
d -> g
e -> h
f -> h
:::

# Definition and cause

## Q: Define pneumonia
sheet: Define pneumonia
say: Acute infection of the lung parenchyma, that is the alveoli and distal airways, causing consolidation, with fever, cough and a new infiltrate on imaging.

- **How it starts:** usually microaspiration of throat organisms. Disease follows a weak host, a virulent organism or a large dose. {R 829}
- **Other routes:** inhalation (*Legionella*, tuberculosis), and blood (*S. aureus* in tricuspid endocarditis). {R 830} [Std]
- **Diagnosis:** clinical picture plus a new infiltrate. The film may be normal at first and change over 2 days, so a normal X-ray must **not** stop antibiotics if the picture fits. {R 833}

| Pathological type | Pattern |
| --- | --- |
| Lobar | Whole lobe, *S. pneumoniae*, *Klebsiella* |
| Bronchopneumonia | Patchy, around airways |
| Interstitial | Viruses, *Mycoplasma*, *Pneumocystis* |

{R 832}

## Q: Define CAP, HAP and VAP
sheet: Def of CAP /HAP /VAP
say: CAP is acquired outside hospital. HAP starts 48 hours or more after admission. VAP starts 48 hours or more after intubation.

| Type | Definition | Likely organisms |
| --- | --- | --- |
| **CAP** | Not in hospital or long-term care in the past 14 days | *S. pneumoniae*, atypicals, viruses |
| **HAP** | New, **48 h or more** after admission, not incubating before | Gram-negatives, *S. aureus* with MRSA |
| **VAP** | New, **48 h or more** after intubation | *Pseudomonas*, *Acinetobacter*, MRSA |

{T 439} {R 831} [Std]

- **Why 48 hours?** Hospital flora colonises the throat in that time. Earlier infection was brought in from home. [Std]
- **HCAP is abandoned.** The 2019 ATS/IDSA guideline dropped it because it led to overuse of broad drugs. Use individual risk factors and local resistance instead. {R 832}
- **Preventing VAP from the ED:** head up 30 degrees or more, suction, gastric tube, cuff pressure 20–30 cmH₂O. {R 30}

## Q: Which organisms cause pneumonia?
sheet: Common causative agents for pneumonia
say: Streptococcus pneumoniae is the commonest bacterial cause, then Haemophilus influenzae. Atypicals and viruses are common in milder disease.

| Clue | Think of |
| --- | --- |
| Sudden single rigor, rusty sputum, pleuritic pain | *S. pneumoniae* {R 831} |
| COPD, slow worsening | *H. influenzae*, *Moraxella* {R 831} |
| Alcohol, diabetes, red jelly sputum, bulging fissure | *Klebsiella* {R 830, 831, 832} |
| After influenza, necrotising, cavities, injecting drugs | *S. aureus*, including MRSA {R 830} |
| Young, dry cough, headache, erythema multiforme | *Mycoplasma* {R 830, 831} |
| Diarrhoea, confusion, water systems | *Legionella* {R 829, 830, 831} |
| Bronchiectasis, cystic fibrosis, neutropenia, recent IV antibiotics | *Pseudomonas* {R 829, 831} |
| Stroke, foul sputum, bad teeth, abscess | Anaerobes {R 830} |
| HIV with CD4 under 200, dry cough, desaturates on walking | *Pneumocystis jirovecii* {R 831} |
| Weight loss, night sweats, upper lobes | Tuberculosis {R 832, 835} |
| Outbreak, winter | Influenza, SARS-CoV-2, RSV {R 830} |

**Caution:** clinical pattern suggests, but never proves, the organism. The typical–atypical split is unreliable at the bedside. {R 831}

# Clinical assessment

## Q: What are the clinical features of pneumonia?
sheet: Clinical features of pneumonia
say: Fever, productive cough and breathlessness, often with pleuritic pain. In the elderly it may be only confusion or a fall in function.

- **Symptoms:** cough, purulent sputum, fever, rigors, breathlessness, pleuritic pain. {R 831}
- **Signs:** fever, fast breathing and pulse, low SpO₂, crackles, consolidation. {R 831} {T 442}
- **Elderly:** confusion or falls, no fever, sometimes already septic. {R 831}
- **Lower lobe:** upper abdominal or back pain that mimics a surgical abdomen. {R 831}
- **Useful negative:** normal vital signs **and** a normal chest examination make pneumonia unlikely. {R 831}

## Q: What do you find on physical examination?
sheet: Physical examination findings
say: Over consolidation: reduced movement, increased vocal fremitus, dull percussion, bronchial breathing, crackles and increased vocal resonance, with the trachea central.

| Finding | Consolidation | Effusion | Pneumothorax | Collapse |
| --- | --- | --- | --- | --- |
| Trachea | Central | Away if large | Away if tension | **Towards** |
| Movement | Reduced | Reduced | Reduced | Reduced |
| Vocal fremitus | **Raised** | Reduced | Absent | Reduced |
| Percussion | Dull | **Stony dull** | **Hyper-resonant** | Dull |
| Breath sounds | **Bronchial** | Absent | Absent | Reduced |
| Added sounds | Crackles, rub | Rub above it | None | None |
| Vocal resonance | **Raised** | Reduced | Reduced | Reduced |

Effusion: {R 845}. Pneumothorax: {R 840} {T 457}. Consolidation and collapse: standard teaching. [Std]

**General look:** rate, SpO₂, confusion, blood pressure, cold sores, rash (*Mycoplasma*), oral thrush (HIV), teeth (aspiration). {R 830, 831, 832} [Std]

## Q: Which signs come by palpation and which by auscultation?
sheet: Which findings come in auculatation which comes in palpation
say: Palpation gives tracheal position, chest expansion and vocal fremitus. Auscultation gives breath sounds, added sounds and vocal resonance.

| Method | Look for | In consolidation |
| --- | --- | --- |
| **Inspection** | Rate, accessory muscles, symmetry | Lag on the affected side |
| **Palpation** | Trachea and apex, expansion, **tactile vocal fremitus**, tenderness | Trachea central, expansion reduced, fremitus **raised** |
| **Percussion** | Note over each zone | Dull |
| **Auscultation** | Breath sounds, crackles, rub, **vocal resonance** | Bronchial breathing, coarse crackles, bronchophony, **aegophony, whispering pectoriloquy** |

[Std]

- **Why is sound raised over consolidation?** Solid lung with an **open bronchus** carries high-pitched sound to the chest wall. In effusion, fluid reflects it away. [Std]
- **Aegophony:** “ee” is heard as “ay”. It is specific for pneumonia but seldom found. {T 442} Also heard at the top of an effusion, over compressed lung. {R 845}

# Severity

## Q: Explain CURB-65 and SMART-COP, and how you use them
sheet: CURB65 / SMART COP scoring with relevence
say: CURB-65 predicts 30-day mortality and decides home or admission. SMART-COP predicts who will need ventilation or vasopressors, so it decides ICU.

### CURB-65, one point each {R 838} {T 446}

:::mnemonic CURB | plus age 65
C | Confusion | New
U | Urea | BUN over 20 mg/dL, or urea over 7 mmol/L
R | Respiratory rate | 30 or more
B | Blood pressure | Systolic under 90, or diastolic 60 or less
65 | Age | 65 or over
:::

| Score | 30-day mortality | Do |
| --- | --- | --- |
| 0–1 | 0.7% at zero | Home |
| 2 | 9.2% | Admit |
| 3 or more | Rising to 57% at five | Consider ICU |

{R 838}

### SMART-COP {R 838}

| Item | Cut-off | Points |
| --- | --- | --- |
| **S**ystolic pressure | Under 90 | **2** |
| **M**ultilobar X-ray | | 1 |
| **A**lbumin | Under 3.5 g/dL | 1 |
| **R**espiratory rate | 25 or more (30 or more over age 50) | 1 |
| **T**achycardia | 125 or more | 1 |
| **C**onfusion | New | 1 |
| **O**xygen low | PaO₂ under 70 or SpO₂ 93% or less (over 50: under 60, or 90% or less) | **2** |
| **P**H | Under 7.35 | **2** |

Rosen gives the points {R 838}; the cut-offs are from the original score. [Std]

**Cut-off:** Rosen says above 3 points {R 838}; the original study used **3 or more**. [Std] It found 92% of patients who went on to need intensive support. {R 838}

### Which to use?

- **CURB-65:** quick, and Rosen’s preferred tool for the ED. It **ignores oxygen**, so never discharge a hypoxic patient on a low score. {R 838} [Std]
- **PSI:** best validated for safe discharge, but has 20 items and underrates the young. {R 837} {T 446}
- **Scores support judgement.** Check swallowing, support at home, and SpO₂ over 90% on walking. {R 838}

### Severe CAP, ATS/IDSA {R 836}

- **One major:** ventilation, or septic shock on vasopressors
- **Or three minor:** rate 30 or more; PaO₂/FiO₂ 250 or less; multilobar; confusion; BUN 20 or more; white cells under 4000; platelets under 100,000; temperature under 36 °C; low pressure needing fluid

The number of minor criteria needed, three, is from the guideline. [Std]

# Investigations

## Q: Which investigations do you send, and why?
sheet: Investigations u will do in pneumonia with relevence
say: Chest X-ray, SpO2 or blood gas, blood count and renal function for everyone admitted. Cultures and antigen tests only if severe or at risk of unusual organisms.

| Test | Why |
| --- | --- |
| SpO₂, blood gas | Clinical judgement of oxygenation is unreliable {R 834, 835} |
| Chest X-ray, lung ultrasound | Confirms, shows extent, effusion, abscess {R 832, 833} |
| CBC | Very high count favours bacteria; low count means severe; low lymphocytes suggest HIV {R 833, 834} |
| Urea, electrolytes, liver | CURB-65, drug doses, *Legionella* (low sodium) {R 834} [Std] |
| Lactate | Sepsis [Std] |
| **Blood cultures** | **Only** if severe, ICU, immunocompromised or endovascular risk. Otherwise rarely change care {R 835} |
| Sputum Gram stain and culture | Severe disease, or risk of MRSA or *Pseudomonas* {R 835} |
| Urine antigen | *Legionella*, pneumococcus {R 835} |
| Influenza and COVID-19 PCR | Changes treatment and isolation {R 835, 837} |
| Sputum AFB or CBNAAT, HIV test | If suspected {R 835} [Std] |
| Pleural tap | Large effusion {R 835} |

**Do not delay antibiotics more than 60 minutes for cultures.** {R 835}

## Q: What does pneumonia look like on a chest X-ray?
sheet: X ray of pneumonia imp - features of x ray of pneumonia
star: 1
say: A new opacity with air bronchograms and ill-defined margins, without volume loss. The silhouette sign tells me which lobe.

### Read it in order

1. **Opacity:** patchy or lobar, fluffy edge, bounded by a fissure if lobar {R 832} [Std]
2. **Air bronchogram:** dark airways inside white lung {R 832}
3. **Silhouette sign:** the border that disappears names the lobe [Std]
4. **Volume:** preserved. If the fissure or trachea is pulled, it is collapse [Std]
5. **Complications:** effusion, cavity, abscess with a fluid level {R 832, 833, 834}

| Lost border | Lobe |
| --- | --- |
| Right heart border | Right middle |
| Left heart border | Lingula |
| Right or left diaphragm | Lower lobe, same side |
| Aortic knuckle | Left upper |
| Right upper mediastinum | Right upper |

[Std]

| Pattern | Suggests |
| --- | --- |
| Lobar | Pneumococcus, *Klebsiella* (bulging fissure) {R 832} |
| Patchy | Many bacteria, *Mycoplasma*, viruses {R 832} |
| Interstitial | Virus, *Mycoplasma*, *Pneumocystis* {R 832} |
| Perihilar, bilateral | *Pneumocystis* {R 832} |
| Cavity | Anaerobes, Gram-negatives, *S. aureus*, tuberculosis {R 832, 833} |
| Many, peripheral | Blood-borne *S. aureus* {R 832} |
| Miliary | Tuberculosis, fungi {R 832} |
| Dependent segments | Aspiration {R 832} |
| Apical | Tuberculosis {R 832} |

:::alert Two things examiners want
No pattern is specific for one organism. A normal film does not exclude early pneumonia, or pneumonia in the elderly or immunocompromised. {R 829, 833}
:::

## Q: Lung ultrasound: what are the findings of pneumonia, and where does it sit in BLUE?
sheet: Role of pocus / BLUE findings of pneumonia
say: Consolidated lung looks like liver, with bright dynamic air bronchograms, a ragged deep edge called the shred sign, and focal B-lines. In the BLUE protocol, pneumonia shows as a B-prime, A/B or C profile, or as an A profile with a posterior PLAPS.

| Sign | Looks like |
| --- | --- |
| **Hepatisation** | Lung solid, like liver |
| **Dynamic air bronchogram** | Bright spots moving with breath. Air reaches the area, so it is **not** collapse |
| **Shred sign** | Irregular border between solid and aerated lung |
| **Focal B-lines** | Vertical bright rays in one area |
| **Effusion** | Dark fluid above the diaphragm; strands suggest exudate {R 846} |

[Std] Rosen describes B-lines and calls ultrasound highly sensitive and specific against CT. {R 833}

### BLUE protocol: acute breathlessness [Std]

| Profile | Finding | Diagnosis |
| --- | --- | --- |
| **A** + clot in a vein | Sliding, A-lines | PE |
| **A**, veins clear, **PLAPS** present | Posterior consolidation or effusion | **Pneumonia** |
| **A**, veins clear, no PLAPS | | Asthma or COPD |
| **A′** | A-lines, no sliding, lung point | Pneumothorax |
| **B** | Bilateral B-lines with sliding | Pulmonary oedema |
| **B′** | B-lines, **no sliding** | **Pneumonia** |
| **A/B** | B-lines on one side only | **Pneumonia** |
| **C** | Anterior consolidation | **Pneumonia** |

PLAPS means posterolateral alveolar or pleural syndrome. BLUE is not in Rosen.

*Why is sliding lost in B′?* Inflammatory exudate sticks the pleural layers together. In oedema the fluid is thin and the pleura still slides. [Std]

:::update Accepted alternative to X-ray
The 2025 ATS guideline accepts lung ultrasound in place of X-ray for CAP where there is expertise. [U: ATS CAP guideline, 2025]
:::

## Q: CT findings of viral pneumonia, COVID-19 and influenza
sheet: Ct scan findings of viral pneumonia /covid / influenza
say: Viral pneumonia gives bilateral ground-glass opacities. In COVID-19 they are peripheral, subpleural and basal. In influenza they are more central and patchy, along the bronchi.

| | COVID-19 | Influenza | Bacterial |
| --- | --- | --- | --- |
| Main finding | Ground glass, then crazy paving, then consolidation | Ground glass with consolidation | Dense consolidation |
| Site | **Bilateral, peripheral, subpleural, lower** | Patchy, along bronchi, central or mixed | One lobe or segment |
| Extras | Thick vessels, reversed halo | Bronchial wall thickening, tree-in-bud | Air bronchograms, cavity |
| Effusion, nodes | Uncommon | More common | Effusion common |

COVID-19 distribution: {R 1637, 1639}. Other rows: [Std]

- **Stages in COVID-19:** ground glass in the first days, peak at about day 10, then absorption with bands. [Std]
- **CORADS** grades suspicion 1 to 5, and the CT severity score gives each of 5 lobes 0–5, total 25. [Std]
- **Sudden worsening:** think PE, bacterial superinfection, pneumothorax. [Std]
- **CT does not replace PCR.** Patterns overlap. [Std]

## Q: What is the role of procalcitonin?
sheet: Role of procalcitonin
say: It rises in bacterial infection and falls as it resolves. It must not decide whether to start antibiotics. Its best use is to help stop them.

- **What:** the precursor of calcitonin. Released by many tissues in bacterial infection. Interferon in viral infection suppresses it. [Std]
- **Timing:** rises in 3–6 h, peaks at 12–24 h, half-life about 24 h. [Std]
- **Rough guide:** under 0.1 ng/mL, bacterial unlikely; over 0.25, likely; over 0.5, strongly likely. [Std]

| Question | Answer |
| --- | --- |
| Start antibiotics? | **Do not use it.** No threshold separated viral from bacterial CAP. Treat on clinical suspicion {R 834} |
| Stop antibiotics? | **Yes, helpful** once the patient improves. A fall of 80%, or under 0.5 [Std] [U: SSC adult sepsis guideline, 2026] |
| Prognosis? | A rising value is a bad sign {R 834} [Std] |

**False high:** surgery, trauma, burns, shock, renal failure. **False low:** early, localised infection, *Mycoplasma*. [Std]

## Q: State Light’s criteria and their use in pneumonia
sheet: Lights criteria pneumonia
say: An effusion is an exudate if any one is met: pleural to serum protein over 0.5, pleural to serum LDH over 0.6, or pleural LDH over two-thirds of the upper limit of normal serum LDH.

| Criterion | Exudate if |
| --- | --- |
| Pleural ÷ serum **protein** | Over **0.5** |
| Pleural ÷ serum **LDH** | Over **0.6** |
| Pleural **LDH** | Over **two-thirds** of the upper normal serum value |

{R 847}

**In pneumonia** the effusion is an **exudate**: inflamed pleura leaks protein. The next question is whether to drain it. {R 845}

| | Simple | Complicated | Empyema |
| --- | --- | --- | --- |
| Fluid | Clear | Clear or cloudy | **Pus** |
| pH | Over 7.2 | **Under 7.2** | Under 7.2 |
| Glucose | Over 60 mg/dL | Under 40–60 | Low |
| Gram stain | Negative | May be positive | Positive |
| Treat | Antibiotics | Antibiotics **+ drain** | Antibiotics **+ drain** |

pH 7.2 predicts the need for a drain {R 835}. A 14 Fr pigtail is acceptable first-line. {R 847} Other rows: [Std]

- **pH under 7.0:** empyema or oesophageal rupture. {R 847}
- **Transudates:** heart failure, cirrhosis, nephrotic syndrome. {R 845}
- **False exudate:** heart failure on diuretics. Check the serum–pleural albumin gradient; over 1.2 g/dL means transudate. [Std]
- **Remove no more than 1.5 L at once**, to avoid re-expansion oedema. {R 847}

# Treatment

## Q: Which antibiotics for CAP, HAP and VAP, and against which organisms?
sheet: Antibiotics of choice for CAP /HAP /VAP based of causative microbes
say: CAP at home: amoxicillin or doxycycline. CAP on the ward: ceftriaxone with azithromycin. HAP and VAP: an anti-pseudomonal beta-lactam with MRSA cover, guided by local resistance.

### CAP {R 836, 837}

| Setting | Regimen | Covers |
| --- | --- | --- |
| Home, healthy | ==Amoxicillin 1 g three times daily== **or** doxycycline 100 mg twice daily, 7 days | Pneumococcus; doxycycline adds atypicals |
| Home, with chronic disease or recent antibiotics | Co-amoxiclav **or** cefpodoxime 200 mg twice daily, **plus** azithromycin 500 mg then 250 mg. Or levofloxacin 750 mg daily, 5 days | Resistant pneumococcus, *H. influenzae*, atypicals |
| Ward | ==Ceftriaxone 1 g daily + azithromycin 500 mg daily== | Same |
| ICU | ==Ceftriaxone + levofloxacin 750 mg== (or azithromycin), **plus** vancomycin 15 mg/kg 12-hourly if MRSA risk | Adds *Legionella*, MRSA |
| *Pseudomonas* risk | Cefepime 2 g 12-hourly **or** piperacillin–tazobactam, + levofloxacin + vancomycin | |

:::check Co-amoxiclav frequency
Rosen’s table prints 875/125 mg **three** times a day {R 836}. The usual dose of this tablet is **twice** a day; the 500/125 mg tablet is three times. [Std]
:::

### HAP and VAP

One anti-pseudomonal beta-lactam, plus MRSA cover; add a second Gram-negative drug if the patient is in shock or has recent IV antibiotics. {R 837} [Std]

| Target | Drug |
| --- | --- |
| *Pseudomonas*, Gram-negatives | Piperacillin–tazobactam 4.5 g 6-hourly, **or** cefepime 2 g 8-hourly, **or** meropenem 1 g 8-hourly {T 445} |
| MRSA | Vancomycin 15 mg/kg 12-hourly, **or** linezolid 600 mg 12-hourly {T 445} |
| Second Gram-negative drug | Ciprofloxacin 400 mg 8-hourly or an aminoglycoside {T 445} |
| Carbapenem-resistant *Acinetobacter* | Colistin-based or sulbactam-based, by local policy [Std] |

**Duration:** 7 days for HAP and VAP. [Std]

### Special organisms

| Organism | Drug |
| --- | --- |
| *Legionella* | Levofloxacin or azithromycin {R 836} |
| *Pneumocystis* | Co-trimoxazole 15–20 mg/kg/day of trimethoprim for 21 days; **add prednisolone 40 mg twice daily** if PaO₂ is under 70 {R 837} |
| Abscess, empyema | Add anaerobic cover: clindamycin, metronidazole or ampicillin–sulbactam {R 836, 837} |
| Aspiration without abscess | No routine anaerobic cover {R 836} |

- **Why not a macrolide alone?** Pneumococcal resistance. Only if local resistance is under 25%. {R 836}
- **Why avoid a quinolone if tuberculosis is possible?** It partly treats it, hides it and breeds resistance. {R 836}
- **First dose in the ED** for every admitted patient. {R 835}

:::update Steroids and duration
The 2025 ATS guideline suggests steroids in **severe** CAP but not in influenza, and advises against them in non-severe CAP. Antibiotics can stop after as few as 3 days in non-severe disease once stable. [U: ATS CAP guideline, 2025]
:::

## Q: How do you manage viral pneumonia?
sheet: Viral pneumonia management
say: Isolate, support oxygenation, give the specific antiviral early, and treat bacterial superinfection if suspected. Steroids help in hypoxic COVID-19 and harm in influenza.

| | Influenza | COVID-19 |
| --- | --- | --- |
| Antiviral | ==Oseltamivir 75 mg twice daily for 5 days==, best within 48 h, but give to every admitted patient {R 837, 1621} | Remdesivir 200 mg, then 100 mg daily for 4 more days, best within 10 days and on low-flow oxygen {R 1639} |
| Steroids | **Avoid.** Higher mortality, unless refractory shock {R 837} | ==Dexamethasone 6 mg daily, up to 10 days==, **only if on oxygen** or SpO₂ under 94% {R 1640} |
| Thrombosis | Usual prophylaxis [Std] | LMWH prophylaxis; treatment dose only with a clot or other indication {R 1640} |
| Superinfection | *S. aureus*, pneumococcus: add MRSA cover if severe {R 830, 836} | Uncommon at presentation [Std] |

**Common steps**
1. Mask, droplet precautions; airborne for aerosol procedures. {R 835, 1638}
2. SpO₂ 92–96%: nasal prongs, then Venturi, then high-flow. {R 1638}
3. Awake proning may improve oxygenation. {R 1638}
4. Early, planned intubation by the best operator with video laryngoscopy. {R 1638}
5. Lung-protective ventilation: 4–6 mL/kg, plateau under 30. {R 1638}

**Others:** varicella or herpes: aciclovir. CMV in the immunocompromised: ganciclovir. RSV: supportive. [Std]

## Q: When do you intubate a patient with pneumonia?
sheet: Indication of intubation in pneumonia patient
say: For refractory hypoxaemia, exhaustion with rising CO2, a threatened airway, or shock. I do not prolong a failing trial of non-invasive support, because delay raises mortality.

- **Oxygenation:** SpO₂ under 90% or PaO₂/FiO₂ under 150 despite high-flow oxygen [Std]
- **Ventilation:** rate over 35–40, accessory muscles, rising PaCO₂, pH under 7.25 [Std] {R 27}
- **Airway:** falling consciousness, cannot clear secretions, massive haemoptysis {R 27} [Std]
- **Circulation:** shock not settling, or arrest {R 27}

### What to try first

- **High-flow nasal oxygen** is preferred in hypoxaemic failure. Start 40 L/min, FiO₂ 50%. {R 27, 28}
- **ROX index** = (SpO₂ ÷ FiO₂) ÷ respiratory rate. **4.88 or more** at 2, 6 or 12 h: likely to succeed. **Under 3.85:** likely to fail, so prepare to intubate. {R 28}
- **NIV:** pneumonia is an independent predictor of NIV failure. Try it mainly with COPD or heart failure, and review within 1–2 h. {R 27} [Std]

**After intubation:** 6 mL/kg predicted weight, plateau under 30, higher PEEP, prone if PaO₂/FiO₂ stays under 150. [Std]
