---
title: Sepsis and septic shock
icon: shield
order: 6
sheet: Sepsis
chapters: 127, 3, 111, 2
blurb: Sepsis-3, screening scores, the one-hour bundle, fluids, vasopressors, steroids, DIC and stewardship.
keywords: qSOFA SOFA NEWS MEWS SIRS lactate norepinephrine vasopressin hydrocortisone DIC antibiotic stewardship dysoxia bundle
---

## Algorithm: suspected sepsis and septic shock

:::flow Suspected sepsis in the ED
> Rosen pp. 36–41 and 1743–1748. Treat and look for the source at the same time.
a @1,1-3 start | Suspected infection and looks ill | NEWS2, mental state, capillary refill | Lactate, glucose, cultures
b @2,1-3 ask | Low pressure, lactate over 2, or new organ dysfunction?
c @3,1 danger | Shock, or sepsis likely | **Antibiotics within 1 hour** | Balanced crystalloid 30 mL/kg | Oxygen, monitor, urine output
d @3,3 do | Sepsis possible, no shock | Quick work-up | Antibiotics within 3 hours if concern stays
e @4,1-2 ask | MAP under 65 during or after fluid?
f @5,1 danger | Yes: norepinephrine | Start 3–5 µg/min, a good peripheral line is enough | Target MAP 65
g @5,3 ok | No: reassess often | Lactate at 2 h, urine, capillary refill
h @6,1 danger | Dose still climbing? | Add vasopressin 0.03 units/min | Hydrocortisone 200 mg/day | Poor heart on echo: dobutamine, or change to epinephrine
i @7,1-3 do | Everyone: control the source | Drain, debride, remove the line | Then ICU or ward
a -> b
b -> c : Yes
b -> d : Not clear
c -> e
e -> f : Yes
e -> g : No
d -> g
f -> h
h -> i
g -> i
:::

### Why these steps

- **Why fluid first?** Veins dilate and capillaries leak, so the heart is under-filled. {R 1745}
- **Why norepinephrine?** The main fault is lost vascular tone. It restores tone with fewer arrhythmias than dopamine. {R 1746}
- **Why the source?** Antibiotics do not reach pus or dead tissue. {R 41} [Std]
- **Not every shock with fever is sepsis.** Exclude PE, MI, tamponade, anaphylaxis, adrenal crisis and bleeding. {R 37, 1744}

# Definitions and mechanism

## Q: Define sepsis and septic shock by Sepsis-3
sheet: sepsis-3 defination
say: Sepsis is life-threatening organ dysfunction caused by a dysregulated host response to infection, shown by a rise in SOFA of 2 or more. Septic shock is sepsis that needs a vasopressor to keep MAP at 65 and has a lactate over 2, despite adequate fluid.

| Term | Criteria |
| --- | --- |
| **Sepsis** | Suspected infection **+ SOFA up by 2 or more** from baseline {R 37, 38} |
| **Septic shock** | Sepsis **+ vasopressor** needed for MAP 65 or more **+ lactate over 2 mmol/L** after fluid {R 37, 38} |

- Assume a baseline SOFA of 0 if there is no known organ disease. [Std]
- **Mortality:** sepsis about 10%; septic shock over 40%. [Std] {R 41}
- **qSOFA**, one point each: respiratory rate **22 or more**, altered mentation, systolic **100 or less**. Two or more marks a higher risk of death. {R 1740}
- Treat a patient on a vasopressor as shocked even if the lactate is normal. {R 37}

:::check Misprint in the book
Rosen prints the qSOFA rate as “22 breaths or **less**” {R 1740}. The correct criterion is 22 or **more**. [Std]
:::

## Q: What changed from the earlier definitions to Sepsis-3?
sheet: changes from previous to sepsis - 3 guidelines
say: SIRS was dropped, severe sepsis was dropped, organ dysfunction by SOFA became essential, and septic shock now needs both a vasopressor and a raised lactate.

| | Before (1992, 2001) | Sepsis-3 (2016) |
| --- | --- | --- |
| Idea | Inflammation from infection | **Dysregulated response** with organ dysfunction |
| Sepsis | Infection + 2 SIRS criteria | Infection + SOFA rise of 2 |
| Severe sepsis | Sepsis + organ dysfunction | **Term removed** |
| Septic shock | Low pressure despite fluid | Vasopressor for MAP 65 **and** lactate over 2 |
| Bedside prompt | SIRS | qSOFA |

{R 37, 38, 1740, 1741}

- **Why drop SIRS?** It is too sensitive and not specific. A sore throat or a run can meet it, and it does not predict death. {R 1740} [Std]
- **Weakness of qSOFA:** more specific but **less sensitive**, so it misses early cases. {R 1740}

## Q: What is SIRS? Give examples
sheet: inflammatory response syndrome example
say: Systemic inflammatory response syndrome is two or more of: abnormal temperature, heart rate over 90, respiratory rate over 20 or PaCO2 under 32, and abnormal white cell count. It can occur without infection, as in pancreatitis, burns or trauma.

| Criterion | Value |
| --- | --- |
| Temperature | Over 38 °C, or under 36 °C |
| Heart rate | Over 90 |
| Breathing | Rate over 20, or PaCO₂ under 32 mmHg |
| White cells | Over 12,000 or under 4000 /mm³, or over 10% bands |

{R 1741}

:::check Lower temperature limit
Rosen’s box prints under **35** °C {R 1741}. The original consensus value is under **36** °C. [Std]
:::

| Infective | Non-infective |
| --- | --- |
| Pneumonia, pyelonephritis, peritonitis, viral illness {R 1740} | Pancreatitis, burns, trauma, blood loss, DKA, anaphylaxis, heat stroke, drug reactions {R 1744} |

## Q: Explain the pathophysiology of sepsis
sheet: sepsis pathopysiology
say: A pathogen is recognised by Toll-like receptors on white cells. Cytokines are released, and the unregulated response causes vasodilation, capillary leak, microthrombi, heart depression and mitochondrial failure, ending in organ failure.

:::flow From infection to organ failure
> Rosen pp. 35–36 and 1740–1742.
a @1,1-3 start | Pathogen | Toll-like receptors on white cells
b @2,1-3 do | Cytokine release | TNF-α, IL-1, IL-6, IL-8
c @3,1 danger | Vessels | Nitric oxide rises, vasopressin falls | **Vasodilation**, capillary leak
d @3,2 danger | Clotting | Tissue factor on, protein C down | **Microthrombi, DIC**
e @3,3 danger | Cells and heart | Mitochondria fail | **Heart muscle depressed**
f @4,1-3 danger | Tissue hypoxia, raised lactate | ARDS, kidney injury, encephalopathy, shock, death
a -> b
b -> c
b -> d
b -> e
c -> f
d -> f
e -> f
:::

- **Early (warm):** high output, low resistance, warm skin. **Late (cold):** low output, mottled, cold. {R 1741, 1743}
- **Three things to correct:** low volume, weak heart, inflammation. {R 35}
- **Vasopressin** rises briefly then falls, unlike other shocks. This is why adding it makes sense. {R 1741}
- **Adrenal insufficiency**, absolute or relative, is common. {R 1742}
- **Organs failing and mortality:** none 1%, one 6%, two 13%, three 26%, four or more 53%. {R 1741}

## Q: What is the difference between dysoxia and hypoxia?
sheet: dysoxia versus hypoxia eg of dysoxia
say: Hypoxia is too little oxygen reaching the tissue. Dysoxia is oxygen use that falls short of the cell's need, either because too little arrives or because the cell cannot use it. Cyanide poisoning and sepsis are examples.

| | Hypoxia | Dysoxia |
| --- | --- | --- |
| Problem | **Supply** of oxygen is low | **Use** of oxygen does not meet demand |
| Tissue oxygen | Low | Low, normal or high |
| ScvO₂ | Low (under 70%) | **May be normal or high** in cell poisoning |
| Lactate | Rises late | **Raised** |
| Examples | Altitude, pneumonia, anaemia, low output | **Cyanide**, carbon monoxide, hydrogen sulphide, **septic mitochondrial failure** |
| Treatment | Oxygen, blood, output | Antidote, treat the cause; oxygen alone does not fix it |

[Std]

- Rosen uses *dysoxia* for the switch to anaerobic metabolism with raised lactate when delivery is inadequate. {R 59}
- Cellular poisons are a separate class of shock that needs an antidote. {R 35}
- **Hypoxaemia** is low oxygen in **blood**; hypoxia is low oxygen in **tissue**. [Std]

# Recognition

## Q: Which screening tools do you use for sepsis?
sheet: screening tools
say: NEWS2, MEWS and SIRS to screen, SOFA to define. qSOFA should not be the only screening tool because it is not sensitive. I add lactate for every suspected case.

| Tool | Use | Weakness |
| --- | --- | --- |
| **NEWS2, MEWS** | Bedside screening, repeat to see the trend | Not specific to infection |
| **SIRS** | Sensitive screen | Many false positives {R 1740} |
| **qSOFA** | Marks high risk of death | **Misses early sepsis** {R 1740} |
| **SOFA** | Defines organ dysfunction {R 38} | Needs blood tests |
| **MEDS** | Mortality risk in the ED {R 1743} | Not for screening |
| **Lactate** | Finds shock with normal pressure {R 34, 36, 1744} | Also raised by seizures, metformin, liver failure, epinephrine [Std] |

NEWS and MEWS rows: [Std].

:::update Current advice
Use NEWS, NEWS2, MEWS or SIRS in preference to qSOFA as a single screening tool. [U: SSC adult sepsis guideline, 2026]
:::

## Q: Compare NEWS, MEWS and SOFA
sheet: news versus mews versus sofa
say: NEWS and MEWS are bedside early warning scores from vital signs. SOFA measures organ failure in six systems from blood tests and defines sepsis.

| | MEWS | NEWS2 | SOFA |
| --- | --- | --- | --- |
| Purpose | Spot deterioration | Spot deterioration | **Define** organ failure, predict death |
| Items | 5: systolic, pulse, rate, temperature, AVPU | 7: rate, SpO₂ (two scales), **on oxygen**, systolic, pulse, AVPU or new confusion, temperature | 6: lung, heart, liver, kidney, clotting, brain |
| Blood tests | No | No | **Yes** |
| Range | 0–14 | 0–20 | 0–24 |
| Act at | 5 or more | **5 or more urgent; 7 or more emergency**; any single 3 needs review | Rise of **2 or more** |
| Best place | Ward | ED, ward, ambulance | ICU |

NEWS2 and MEWS: [Std]. SOFA: {R 38}.

### SOFA {R 38}

| System | 0 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- | --- |
| PaO₂/FiO₂ | Over 400 | 301–400 | 201–300 | 101–200 | 100 or less |
| Platelets (×10⁹/L) | Over 150 | 100–149 | 50–99 | 20–49 | Under 20 |
| Bilirubin (mg/dL) | Under 1.2 | 1.2–1.9 | 2.0–5.9 | 6.0–11.9 | Over 12 |
| Circulation | MAP over 70 | MAP under 70 | Dopamine 5 or less, or dobutamine | Norepinephrine 0.1 or less | Norepinephrine over 0.1 |
| GCS | 15 | 13–14 | 10–12 | 6–9 | Under 6 |
| Creatinine (mg/dL) | Under 1.2 | 1.2–1.9 | 2.0–3.4 | 3.5–4.9 | Over 5 |

Vasopressor doses are in µg/kg/min. Scores of 3 and 4 for PaO₂/FiO₂ also need respiratory support. [Std]

## Q: How do you tell septic, cardiogenic and hypovolaemic shock apart?
sheet: septic shock versus cardiogenic versus hypovolemic
say: Warm skin, wide pulse pressure and fever suggest septic shock. Cold skin with raised neck veins and wet lungs is cardiogenic. Cold skin with flat veins and clear lungs is hypovolaemic. Echo and IVC settle it.

| | Septic | Cardiogenic | Hypovolaemic |
| --- | --- | --- | --- |
| Skin | **Warm**, flushed early; cold late | Cold, sweaty | Cold, pale |
| Neck veins | Flat | **Raised** | Flat |
| Lungs | Clear, or focal crackles | **Bilateral crackles** | Clear |
| Pulse pressure | Wide early | Narrow | Narrow |
| Cardiac output | **High** early | **Low** | Low |
| Vascular resistance | **Low** | High | High |
| Filling pressure (wedge) | Low or normal | **High** | **Low** |
| ScvO₂ | High or normal | Low | Low |
| Echo | Vigorous LV | **Poor LV** | Small, vigorous LV |
| IVC | Collapsing | **Full, fixed** | **Flat** |
| First treatment | Fluid, antibiotics, norepinephrine | Norepinephrine or dobutamine, **reperfusion** | **Volume or blood**, stop the loss |

Skin, output and resistance in sepsis: {R 1741, 1743}. Neck veins: {R 36}. Echo: {R 36, 37}. Treatment: {R 35, 38}. Other rows: [Std].

- **They overlap.** Sepsis has low volume and heart depression as well. {R 35}
- **Shock can exist with a normal blood pressure.** Look at lactate over 4 mmol/L or base deficit worse than −4. {R 34}
- **Do not forget obstructive shock:** PE, tamponade, tension pneumothorax. {R 35}

# Treatment

## Q: What is the sepsis one-hour bundle?
sheet: imp - sepsis one hour bundle
star: 1
say: Five steps started within one hour: measure lactate, take blood cultures, give broad-spectrum antibiotics, give 30 mL/kg crystalloid if hypotensive or lactate 4 or more, and start a vasopressor to keep MAP at 65.

| Step | Detail | Why |
| --- | --- | --- |
| 1. **Lactate** | Repeat in 2–4 h if over 2 | Finds hidden shock, tracks response |
| 2. **Blood cultures** | Two sets, **before** antibiotics | Yield falls after the first dose |
| 3. **Antibiotics** | Broad spectrum, IV | Every hour of delay in shock costs lives |
| 4. **Fluid** | ==30 mL/kg crystalloid== for low pressure or lactate 4 or more | Corrects leak and dilation |
| 5. **Vasopressor** | During or after fluid if MAP is under 65 | Protects organ flow |

This is the Surviving Sepsis Campaign 2018 bundle. [Std] Rosen supports each step but not one fixed deadline: it says the exact timing of antibiotics is undefined. {R 40, 1745, 1746, 1747}

- **Never let cultures delay antibiotics.** {R 1744}
- **Cultures are positive in only 30–40%** of clinical sepsis. {R 1744}

:::update Timing now
Within **1 hour** for shock, or for definite or probable sepsis. Within **3 hours** if sepsis is only possible and there is no shock. Fluid: at least 30 mL/kg **within 3 hours**. [U: SSC adult sepsis guideline, 2026]
:::

## Q: What is the fluid of choice in septic shock?
sheet: fluid of choice in septic shock
say: A balanced crystalloid such as Ringer's lactate, 30 mL/kg, given as boluses with reassessment after each one.

- **Dose:** ==30 mL/kg==, about 2 L in a 70 kg adult, in 500 mL boluses. {R 38, 1745} [Std]
- **Why balanced, not saline?** Large volumes of saline cause hyperchloraemic acidosis and more kidney injury. {R 39, 1746} {T 1001}
- **After that:** give more only if the patient is fluid responsive. Use passive leg raise, stroke volume or a small bolus. {R 39, 40}
- **Albumin:** add after more than 4 L of crystalloid. {R 40}
- **Never starch:** kidney injury. {R 40} {T 1001}
- **Blood** only if haemoglobin is under 7 g/dL. {R 38, 40}
- **Heart or kidney failure** is not a reason to withhold fluid. Give smaller boluses and check each time. {R 1746} [Std]
- **Stop when** crackles, rising oxygen need, a full IVC or no response. [Std]

## Q: Which fluid do you use in sepsis with raised intracranial pressure?
sheet: fluid of choice - sepsis plus ic raised
say: Isotonic 0.9% saline. I avoid Ringer's lactate and dextrose because they are hypotonic and worsen brain swelling, and I avoid albumin.

- **Choice:** ==0.9% saline==, 308 mOsm/L. Boluses to keep MAP up, because CPP = MAP − ICP. [Std]
- **Why not Ringer’s lactate?** Its effective osmolality is about 255–273 mOsm/L, so water moves into the brain. [Std]
- **Why not 5% dextrose?** The glucose is used up and leaves free water. [Std]
- **Why not albumin?** Higher mortality in traumatic brain injury. [Std]
- **Pressure target:** MAP 80 or more, for a CPP of 60–70. Start norepinephrine early instead of overloading. [Std]
- **If the brain is herniating:** 3% saline 250 mL. It lowers ICP **and** fills the circulation. Mannitol causes diuresis, so avoid it in shock. [Std]
- **Also:** head up 30 degrees once pressure allows, PaCO₂ 35–40, normal sodium and glucose. [Std]

:::update Guideline support
For sepsis with traumatic brain injury the guideline suggests saline over balanced fluid, and avoiding albumin. [U: SSC adult sepsis guideline, 2026] For other causes of raised ICP this is by extension.
:::

## Q: Norepinephrine: dose, and when do you add a second vasopressor?
sheet: norepinephrine dose and at which dose there is need to add another vasopressor
say: I start at 0.05 microgram/kg/min, about 3 to 5 microgram/min, and titrate to MAP 65. If I need 0.25 to 0.5 microgram/kg/min, I add vasopressin 0.03 units/min, not a higher dose alone.

| Step | Drug | Dose |
| --- | --- | --- |
| 1 | **Norepinephrine** | ==0.05 µg/kg/min, or 3–5 µg/min==, adjust every 3–5 min {R 40}. Usual range 3–30 µg/min {R 1746} |
| 2 | **Vasopressin** | ==0.03 units/min, fixed== {R 40}. Add at norepinephrine **0.25–0.5 µg/kg/min** [Std] |
| 3 | **Epinephrine** | 5–20 µg/min {R 1746} |
| Poor heart function | **Dobutamine** | Start 2 µg/kg/min, up to 20 {R 40} |
| Fast arrhythmia | Phenylephrine or vasopressin | {R 40, 1746} |

- **The threshold is not in Rosen**, which gives no maximum dose. {R 40} The 0.25–0.5 range is from the 2021 Surviving Sepsis guideline. [Std]
- **Why add, not increase?** Beta stimulation at high dose brings arrhythmia and ischaemia. Vasopressin uses a different receptor and replaces a hormone that is low. {R 1741} [Std]
- **Do not titrate vasopressin** higher: gut, heart and finger ischaemia. {T 1002}
- **Not dopamine:** more arrhythmias and higher mortality. {R 1746}
- **Peripheral start is safe** through a large, proximal vein. Do not wait for a central line. {R 39} {T 1001, 1002}

**Worked example:** 60 kg at 0.1 µg/kg/min = 6 µg/min. With 4 mg in 50 mL (80 µg/mL) that is 4.5 mL/h.

:::update MAP target
MAP 65 for most. In patients aged 65 or over, 60–65 is acceptable. [U: SSC adult sepsis guideline, 2026]
:::

## Q: What are the signs of adequate resuscitation?
sheet: signs of adequate resuscitation in septic shock patient
say: Clear mind, warm skin with capillary refill under 3 seconds, MAP 65 or more, urine output at least 0.5 mL/kg/h, and lactate falling by 10 to 20% in 2 hours.

| Sign | Target |
| --- | --- |
| Mental state | Clear {R 1746} |
| Skin, capillary refill | Warm, 3 seconds or less {R 1746} [Std] |
| MAP | **65 or more** {R 40, 1746} |
| Heart rate | Falling {R 1745} |
| Urine | **0.5–1 mL/kg/h** {R 1746} |
| Lactate | Down **10–20% in 2 h** {R 39}, then under 2 {T 1001} |
| Base deficit | Improving {R 36} |
| ScvO₂, if a central line is in | 70% or more {T 1002} |

- **One sign is not enough.** MAP can be normal on a vasopressor while tissue is starved. {R 1746}
- **CVP is not a target.** It does not predict fluid response. {R 39, 1745}
- **Lactate not falling?** Look for an undrained source, poor heart function, ischaemic gut, or epinephrine effect. {R 40, 1746} [Std]

## Q: What is the role of corticosteroids in sepsis?
sheet: role of cortocosteroids in sepsis
say: Hydrocortisone 200 mg a day for septic shock that needs a rising vasopressor dose despite adequate fluid. It shortens shock. It is not for sepsis without shock.

- **Dose:** ==hydrocortisone 50 mg IV 6-hourly== or 200 mg/day infusion. [Std]
- **When:** refractory shock despite fluid and vasopressor. {R 41, 1747} In practice norepinephrine 0.25 µg/kg/min or more for 4 h. [Std]
- **Also:** patients on long-term steroids, or with adrenal crisis. {R 41}
- **Why it works:** treats relative adrenal insufficiency, restores vessel response to catecholamines, reduces nitric oxide. {R 1742} [Std]
- **Benefit:** shock reverses faster; at most a small effect on mortality. {R 41, 1747}
- **Harm:** high glucose, high sodium, infection, GI bleeding, weakness. {R 41} [Std]
- **Do not do an ACTH stimulation test.** {R 41}
- **Fludrocortisone 50 µg** by tube may be added. {T 1002} [Std]
- **Stop** once vasopressors are off. [Std]

**Give for the infection itself in:** severe CAP, bacterial meningitis (dexamethasone), hypoxic COVID-19, *Pneumocystis* with hypoxia. {R 837, 1640} [Std]

## Q: What is antibiotic stewardship in sepsis?
sheet: Antibiotic stewrdship in sepsis
say: The right drug, dose, route and duration. Start early and broad in shock, then narrow or stop as soon as cultures and the clinical course allow.

:::mnemonic 5 D | of stewardship
D | Diagnosis | Is it infection? Cultures first, without delay
D | Drug | Cover the likely source, local resistance, past cultures
D | Dose | **Full first dose even in renal failure**; adjust later
D | De-escalate | Review at 48–72 h: narrow, switch to oral, or stop
D | Duration | About 7 days for most, if the source is controlled
:::

[Std] Rosen: modify therapy as cultures return. {R 1747}

### First dose by source {R 1747}

| Source | Options |
| --- | --- |
| Unknown | ==Piperacillin–tazobactam 4.5 g== or cefepime 2 g, **+ vancomycin** 25–30 mg/kg {R 40} {T 1002} |
| Abdomen | Piperacillin–tazobactam or a carbapenem; or ceftriaxone with metronidazole |
| Urine | Third-generation cephalosporin; carbapenem if ESBL risk |
| Lung | Ceftriaxone + azithromycin |
| Skin, necrotising | Piperacillin–tazobactam or carbapenem **+ clindamycin** + vancomycin, **and surgery** |
| CNS | Ceftriaxone + vancomycin, ampicillin if old or immunocompromised |
| Neutropenia | Antipseudomonal beta-lactam, **within 1 h** {R 41} |

Some options and the ESBL advice are standard practice. [Std]

- **Source control** is part of stewardship. {R 41, 1747}
- **Procalcitonin:** use it to stop, not to start. {R 1744} [U: SSC adult sepsis guideline, 2026]
- **Extended infusion** of beta-lactams after a loading dose. [U: SSC adult sepsis guideline, 2026]
- **Double Gram-negative cover** only for resistant organism risk. {R 40, 41}
- **Why it matters:** resistance, *C. difficile*, kidney injury, cost. [Std]

## Q: DIC in sepsis: what are the lab values, and how do you treat it?
sheet: DIC in sepsis what are the values of clotting factor / fibrinogen / platelets and treatment
say: Platelets under 100,000 and falling, prolonged PT and aPTT, fibrinogen under 100 mg/dL when severe, and high D-dimer. I treat the sepsis first. I give blood products only for bleeding or a procedure.

| Test | In DIC |
| --- | --- |
| **Platelets** | Low, usually under **100,000**; a falling trend is most sensitive {R 1499} {T 1473} |
| **PT, aPTT** | Prolonged {R 1499} |
| **Fibrinogen** | Low; **under 100 mg/dL** means severe. May be normal early, as it is an acute-phase protein {T 1473} |
| **D-dimer, FDP** | High {T 1473} |
| **Factors II, V, VII, X** | Low. VII falls first, as it has the shortest half-life {T 1473} |
| **Factor VIII** | Low, normal or high (acute-phase) {T 1473}. **Low in DIC but normal or high in liver disease** [Std] |
| **Antithrombin, protein C** | Low {R 1498} |
| **Smear** | Schistocytes {R 1499} |

### ISTH score: 5 or more is overt DIC {T 1473}

| Item | 0 | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| Platelets | Over 100,000 | 50–100,000 | Under 50,000 | |
| D-dimer or FDP | Normal | | Mildly raised | Markedly raised |
| PT prolonged by | Under 3 s | 3–6 s | Over 6 s | |
| Fibrinogen | Over 100 mg/dL | Under 100 mg/dL | | |

### Treatment

1. **Treat the cause.** Antibiotics, source control, perfusion. {R 1498}
2. **If bleeding, or before a procedure:** {R 1498} {T 1473, 1474}

| Problem | Give |
| --- | --- |
| Platelets under **50,000** with bleeding (under 20–30,000 at high risk) | Platelets |
| PT or aPTT over **1.5 times** normal with bleeding | FFP ==15 mL/kg== |
| Fibrinogen under **100 mg/dL**, still low after FFP | Cryoprecipitate or fibrinogen concentrate |
| Prolonged PT | Vitamin K |

3. **If clotting is the main problem** (purpura fulminans, limb ischaemia, VTE): heparin. {R 1498}
4. **Not bleeding and platelets over 30,000:** LMWH prophylaxis. {T 1474}
5. **Avoid** tranexamic acid, except in trauma. {T 1474}

**Never treat the numbers alone** in a patient who is not bleeding. {T 1473}

:::check Two FFP thresholds in one chapter
Tintinalli’s text says PT or aPTT over 1.5 times normal {T 1473}; its table says over 2 times {T 1474}. Either way the patient must be bleeding.
:::

## Q: When do you intubate a patient in septic shock?
sheet: indication of intubation in septic shock patient
say: For airway loss, refractory hypoxaemia, rising CO2, or exhaustion with severe acidosis. I resuscitate first, because induction can cause arrest.

- **Airway:** falling consciousness, cannot protect the airway {R 1745}
- **Oxygen:** persistent hypoxaemia, ARDS {R 1745}
- **Ventilation:** high PaCO₂, tiring {R 1745}
- **Acidosis:** profound {R 1745}
- **Work of breathing** in persistent shock. Breathing muscles can raise oxygen use by 50–100% and take blood from the brain. {R 41}
- **Safe transfer** to CT or theatre [Std]

### Do it safely

1. **Resuscitate before intubating:** fluid, norepinephrine running, push-dose vasopressor ready. [Std]
2. **Induction:** ketamine 0.5–1 mg/kg or etomidate 0.15 mg/kg, **reduced dose**. [Std] A single dose of etomidate has not been shown to raise mortality in sepsis. {R 16}
3. **Paralysis, full or higher dose:** rocuronium 1.2–1.6 mg/kg or suxamethonium 1.5–2 mg/kg, because low output slows onset. [Std]
4. **Avoid propofol** and large midazolam doses. [Std]
5. **Match the patient’s high minute ventilation** in severe acidosis, or the pH will crash. [Std]
6. **Then:** 6 mL/kg predicted weight, plateau 30 or less. {R 1745}
