---
authors: Calvin A. Brown III, Ron M. Walls
pages: 2-23
blurb: Who needs a tube, how to predict trouble, and how to intubate safely the first time, with a rescue plan ready.
keywords: intubation RSI LEMON ROMAN RODS SMART cricothyrotomy laryngoscopy succinylcholine rocuronium etomidate ketamine propofol sugammadex LMA i-gel bougie failed airway CICO awake intubation preoxygenation capnography malignant hyperthermia
---

:::key
- **Three reasons to intubate:** cannot maintain or protect the airway, cannot ventilate or oxygenate, or expected to deteriorate.
- **Two questions before any paralytic:** is this a *crash* airway, and is it a *difficult* airway? If neither, do rapid sequence intubation (RSI).
- **Resuscitate before you intubate.** Peri-intubation arrest complicates up to 4% of emergency RSIs, and is more likely when the shock index is above 0.8.
- **Video laryngoscopy (VL) is the first choice** for every emergency intubation. **Confirm the tube with exhaled CO₂**: no CO₂ means oesophageal until proven otherwise.
- **Cannot intubate and cannot oxygenate: cricothyrotomy, without delay.**
- The difficult airway is one you *anticipate*. The failed airway is one you *experience*.
:::

## Decide whether to intubate {p 2-3}

| Reason | How to judge it at the bedside | Remember |
| --- | --- | --- |
| Failure to maintain or protect the airway | Level of consciousness, **speaking** on command, **swallowing** and handling secretions (pooling is a bad sign) | The gag reflex is useless: absent in 12–25% of normal adults, and it does not predict airway protection |
| Failure of ventilation or oxygenation | General state, SpO₂ and breathing pattern. Low SpO₂ despite maximal oxygen, or ventilatory failure that will not reverse quickly | A blood gas is not needed and can mislead. A tiring asthmatic with a modest gas needs a tube; an improving patient with a bad gas may not |
| Anticipated clinical course | Likely to deteriorate, or leaving the ED for CT, theatre or transfer | Waiting can turn a manageable airway into a difficult one |

A patient who needs a manoeuvre to keep the airway open, or easily tolerates an oral airway, needs intubation unless the cause is quickly reversible, such as opioid overdose.

**Intubate early for the expected course in:**

- certain overdoses, before the patient is left less closely watched
- septic shock with rising work of breathing
- major trauma, for example hypotension with an open femur fracture and a tender abdomen, even if awake with a clear airway
- penetrating neck injury with vascular or airway damage, because bleeding and swelling will distort the airway.

Non-invasive ventilation can avoid a tube in COPD and heart failure (see [[2]]).

## Predict the difficult airway {p 3-7}

Check four things in **every** patient: laryngoscopy, bag-mask ventilation (BMV), an extraglottic device (EGD) and cricothyrotomy.

:::mnemonic LEMON | Difficult direct laryngoscopy
L | Look externally | Gestalt: facial injury, blood, collar. Specific but not sensitive
E | Evaluate 3-3-2 | 3 fingers between the incisors, 3 along the floor of the mandible from the chin, 2 from the laryngeal prominence to the underside of the chin
M | Mallampati | I–II easy, III moderate, IV severe difficulty. Nearly half of ED patients cannot cooperate: use a blade as a tongue depressor
O | Obstruction or obesity | Epiglottitis, Ludwig angina, haematoma, tumour. Listen to the voice
N | Neck mobility | Extension matters most. Worst in ankylosing spondylitis and rheumatoid arthritis
:::
:::mnemonic ROMAN | Difficult bag-mask ventilation
R | Radiation or resistance | Neck irradiation; asthma, COPD, ARDS
O | Obstruction, obesity, obstructive sleep apnoea
M | Mallampati, male, mask seal | Beard, facial trauma
A | Age | Over 55 years
N | No teeth | “Teeth out to intubate, teeth in to ventilate”, or place the mask inside the lower lip
:::
:::mnemonic RODS | Difficult extraglottic device
R | Restricted mouth opening or resistance
O | Obstruction, obesity, obstructive sleep apnoea
D | Distorted anatomy | Poor seal. The only new item if LEMON and ROMAN are done
S | Short thyromental distance | The tongue sits further back
:::
:::mnemonic SMART | Difficult cricothyrotomy
S | Surgery
M | Mass | Abscess, haematoma
A | Access or anatomy | Obesity, oedema
R | Radiation
T | Tumour
:::

**If SMART is positive,** mark the cricothyroid membrane with ultrasound before you start. Predicted difficulty is never a reason to withhold a rescue cricothyrotomy.

- Predicted difficulty **does not forbid RSI**. The question is whether you will probably succeed, and whether BMV or an EGD will oxygenate the patient if you do not.
- Difficult BMV occurs in up to one third of patients whose intubation fails. It makes difficult intubation 4 times and impossible intubation 12 times more likely.
- These signs were built for direct laryngoscopy and matter less with VL. In one ED that used only VL, 90% of patients given a paralytic despite predicted difficulty were intubated first time. Still assess everyone.
- **LEMONS** adds oxygen saturation and **HEAVEN** mixes physiology with anatomy. Rosen prefers LEMON, with physiology assessed separately.

### What you see: Cormack–Lehane grades

| Grade | View | Meaning |
| --- | --- | --- |
| 1 | All or nearly all of the glottis | Success is virtually 100% |
| 2a | Arytenoids and part of the cords | Fails in fewer than 1 in 20. About 80% of grade 2 views |
| 2b | Arytenoids only | Fails in up to two thirds |
| 3 | Epiglottis only | Highly difficult; under 5% of elective cases |
| 4 | Not even the epiglottis | Extremely difficult; under 1% of elective cases |

## The four airway algorithms {p 8-10}

Decide to intubate first, then start with the main algorithm. It sends you to one of the others when needed.

:::flow Main emergency airway algorithm
> If SpO₂ falls to 92% or less during an attempt, stop and bag, unless the tube is about to pass. If it keeps falling despite the best BMV or EGD, the airway has failed.
need @1,1 start | Needs intubation
crash @2,1 ask | Unresponsive or near death?
crashgo @2,2 danger | Crash airway algorithm | Agonal, arrested or in circulatory collapse
diff @3,1 ask | Difficult airway predicted? | LEMON, ROMAN, RODS, SMART
diffgo @3,2 do | Difficult airway algorithm | May send you back here for RSI with a double setup
rsi @4,1 do | RSI
att @5,1 do | Attempt intubation
ok @6,1 ask | Successful?
post @6,2 ok | Post-intubation care
ox @7,1 ask | Cannot maintain oxygenation?
fail @7,2 danger | Failed airway algorithm
three @8,1 ask | Three attempts by an experienced operator?
need -> crash
crash -> crashgo : Yes
crash -> diff : No
diff -> diffgo : Yes
diff -> rsi : No
diffgo ~> rsi {out=bottom in=right}
rsi -> att
att -> ok
ok -> post : Yes
ok -> ox : No
ox -> fail : Yes
ox -> three : No
three -> fail {out=right in=bottom} : Yes
three -> att {lane=left} : No
:::

:::flow Crash airway algorithm
> The larger succinylcholine dose makes up for poor circulation, which delays and weakens paralysis.
c0 @1,1 start | Crash airway | Maintain oxygenation throughout
c1 @2,1 ask | Immediate attempt, no drugs. Successful?
cp @2,2 ok | Post-intubation care
c2 @3,1 ask | Unable to bag-ventilate?
cf @3,2 danger | Failed airway algorithm
c3 @4,1 do | Succinylcholine 2 mg/kg IV push
c4 @5,1 do | Attempt intubation again
c5 @6,1 ask | Successful?
cp2 @6,2 ok | Post-intubation care
c6 @7,1 ask | Cannot maintain oxygenation?
cf2 @7,2 danger | Failed airway algorithm
c7 @8,1 ask | Three attempts by an experienced operator?
c0 -> c1
c1 -> cp : Yes
c1 -> c2 : No
c2 -> cf : Yes
c2 -> c3 : No
c3 -> c4
c4 -> c5
c5 -> cp2 : Yes
c5 -> c6 : No
c6 -> cf2 : Yes
c6 -> c7 : No
c7 -> cf2 {out=right in=bottom} : Yes
c7 -> c4 {lane=left} : No
:::

:::flow Difficult airway algorithm
> Forced to act: a rapidly deteriorating patient with an obviously difficult airway who still has muscle tone, for example advancing angioedema. Double setup: everything for cricothyrotomy is open and ready before the drugs go in.
d0 @1,1 start | Difficult airway predicted | Call for assistance
d1 @2,1 ask | Forced to act?
d1a @2,2 do | Give RSI drugs
d1b @2,3 ask | One best attempt successful?
pim1 @3,3 ok | Post-intubation care
d2 @3,1 ask | Cannot maintain oxygenation? | SpO₂ under 93%
fail @3,2 danger | Failed airway algorithm
d3 @4,1 ask | BMV or EGD likely to work?
d4 @4,2 ask | Intubation likely to succeed?
d5 @5,2 ask | Physiology safe? | Tolerates apnoea, will not desaturate fast or collapse
d6 @5,1 ask | Awake look or awake intubation successful?
d7 @5,3 do | RSI with double setup
main @6,3 do | Go to main algorithm
d8 @6,2 ok | Post-intubation care, or RSI | RSI if you looked and the glottis was easily seen
d9 @6,1 do | Patient still breathing: choose | Video laryngoscope | Flexible scope | Extraglottic device | Cricothyrotomy
d0 -> d1
d1 -> d1a : Yes
d1a -> d1b
d1b -> pim1 : Yes
d1b -> fail : No
d1 -> d2 : No
d2 -> fail : Yes
d2 -> d3 : No
d3 -> d4 : Yes
d3 -> d6 : No
d4 -> d5 : Yes
d4 -> d6 {out=bottomleft in=topright} : No
d5 -> d7 : Yes
d5 -> d6 : No
d7 -> main
d6 -> d8 {out=bottomright in=topleft} : Yes
d6 -> d9 : No
:::

:::flow Failed airway algorithm
> The aim has changed: any airway that oxygenates and prevents hypoxic brain injury. An EGD is temporary and does not protect against aspiration.
f0 @1,1 start | Airway has failed | Cannot intubate and cannot oxygenate, or | three best attempts by an experienced operator, or | one attempt shows it is impossible and no other device is available
fcall @1,2 do | Call for assistance
f1 @2,1 ask | Cannot maintain oxygenation?
f2 @2,2 danger | Cricothyrotomy now | One EGD attempt is allowed only while you prepare the neck, and must not delay it
f3 @3,1 do | Time available: choose one | Flexible endoscopy | Video laryngoscopy | Extraglottic device | Cricothyrotomy
f4 @4,1 ask | Cuffed tube in the trachea?
f5 @4,2 ok | Post-intubation care
f6 @5,1 do | Arrange definitive airway
f0 ~> fcall
f0 -> f1
f1 -> f2 : Yes
f1 -> f3 : No
f2 ~> f3 {out=bottom in=right} : If contraindicated
f3 -> f4
f4 -> f5 : Yes
f4 -> f6 : No
:::

**Why 93%?** Below this point haemoglobin gives up oxygen more readily and saturation falls faster. A steady reading in the mid-80s may be acceptable in some patients, particularly the chronically hypoxaemic.

**Three attempts by a trainee may not count** as three best attempts if an experienced clinician is available, or if VL has not been tried.

**Prefer an awake technique** when anatomy is difficult and the patient has refractory hypoxaemia, right heart failure or severe metabolic acidosis. Even short apnoea can cause arrest.

## Rapid sequence intubation: the seven Ps {p 10-13}

RSI means a potent sedative and a paralytic given almost together, after preoxygenation and optimisation. It is used in 85% of ED intubations.

:::timeline
−10 min | 1. Preparation | Assess difficulty and physiology. Monitor, two good IV lines, drugs drawn up and labelled, tube, laryngoscope and blade chosen. **State the rescue plan aloud.** | Backup matters: equipment and lines fail.
−5 min | 2. Preoxygenation | 100% oxygen for 3 minutes at **flush rate (40–70 L/min)** by non-rebreather, or 8 vital-capacity breaths. Head up. **If SpO₂ stays at 93% or less, change to BiPAP.** Keep nasal cannula oxygen at 5–15 L/min on throughout. | Fills the functional residual capacity (about 30 mL/kg) with oxygen. A healthy adult gets 6–8 minutes of safe apnoea; children, obese, late-pregnant and sick patients get far less.
−3 min | 3. Preintubation optimisation | Fluid or blood, and a vasopressor (usually norepinephrine), as needed. | Induction drugs and positive pressure can cause collapse even when the tube goes in smoothly.
0 | 4. Paralysis with induction | ==Etomidate 0.3 mg/kg== IV push, then at once ==succinylcholine 1.5 mg/kg== or ==rocuronium 1.2 mg/kg==. | View, first-pass success and adverse events are equal with either paralytic at these doses or higher.
+30 s | 5. Positioning | Sniffing position if using direct laryngoscopy. **No cricoid pressure (Sellick).** | Sellick is often done wrongly, worsens the view and does not reliably prevent aspiration.
+45 s | 6. Placement | Check that the jaw is loose, pass the tube, confirm with CO₂. | Paralysis takes 45–60 seconds.
+2 min | 7. Post-intubation care | Chest X-ray, continuous capnography, **analgesia and sedation**, ventilator (see [[2]]). | Up to 20% are left paralysed without adequate sedation, especially after rocuronium or with head injury.
:::

### Should you bag between the drugs and the tube?

The rule is no, until SpO₂ falls to 92%. For a patient at **high risk of desaturation**, gentle mask ventilation is reasonable if aspiration risk is not high (no active upper GI bleeding or vomiting). In an ICU trial it reduced desaturation without more aspiration.

### Does apnoeic oxygenation work?

One ED trial showed no benefit, but most patients were intubated within 2 minutes. Later meta-analyses mostly favour it, and the benefit is probably greatest when laryngoscopy is prolonged. It is cheap and safe, so Rosen recommends it for every RSI.

:::update Trials since Rosen’s 10th edition
- **Preoxygenate with non-invasive ventilation:** hypoxaemia fell from 18.5% to 9.1% compared with an oxygen mask in critically ill adults. [U: PREOXI, NEJM 2024]
- **Video over direct laryngoscopy:** first-attempt success 85.1% against 70.8% in EDs and ICUs. This settles the doubt left by the older ICU trials that Rosen discusses. [U: DEVICE, NEJM 2023]
:::

## Other ways to intubate {p 13}

| Method | When | How |
| --- | --- | --- |
| Delayed sequence intubation | Too agitated to accept preoxygenation | Ketamine 1–2 mg/kg IV as sedation *for* preoxygenation, then paralyse and intubate. Limited evidence, and ketamine can cause apnoea: stay ready |
| Awake oral intubation | Predicted difficult airway and time allows | Drying agent (glycopyrrolate), atomised or nebulised lidocaine, then ketamine 0.25–0.5 mg/kg IV every 10 min to effect. Look with a flexible or rigid video scope. If you see the glottis, intubate then, or go on to RSI |
| No drugs | Arrested or near death | Immediate attempt. If the view is poor, one dose of succinylcholine alone |

:::alert Avoid
- **Sedation alone without a paralytic** (“non-paralytic RSI”). Conditions and first-pass success are clearly worse.
- **Omitting induction in coma** from stroke, trauma or overdose. These patients need standard RSI. Reduce the dose only when drugs or alcohol are the cause of unconsciousness.
:::

:::check Misprint in Rosen: dexmedetomidine
Pages 13 and 16 print the loading dose as 1 **mg**/kg. The correct unit is micrograms: ==1 µg/kg IV over 10 minutes==. [U: FDA label] It is not used for RSI induction because loading is slow. Watch for bradycardia and hypotension.
:::

## Paralytic drugs {p 13-15}

| | Succinylcholine | Rocuronium |
| --- | --- | --- |
| Type | Depolarising | Non-depolarising (aminosteroid) |
| Dose | ==1.5 mg/kg IV==, total body weight; 2 mg/kg in a crash airway | ==1.2 mg/kg IV==, total body weight, even in morbid obesity |
| Onset | 45 seconds | About 60 seconds; 30 seconds at 1.5 mg/kg |
| Duration | Breathing returns in 6–10 min; full recovery within 15 min | About 45 min |
| Avoid in | High-risk conditions below, known or presumed hyperkalaemia with ECG changes, malignant hyperthermia | No absolute contraindication |
| Other effects | Fasciculation, muscle pain, bradycardia (children, repeat doses), masseter spasm | Longer paralysis hides awareness: sedate promptly |

**Renal failure alone is not a contraindication** to succinylcholine.

Treat bradycardia during intubation as hypoxia until excluded. Routine atropine before succinylcholine in infants is not recommended.

### When succinylcholine can cause fatal hyperkalaemia

New acetylcholine receptors, which are potassium channels, spread over the muscle membrane. This starts at about 3 days and matters after 5 days.

| Condition | Period of concern |
| --- | --- |
| Burns over 10% of body surface | From 5 days after injury until healed |
| Crush injury | From 5 days after injury until healed |
| Denervation: stroke, spinal cord injury | From 5 days to 6 months |
| Neuromuscular disease: ALS, multiple sclerosis, muscular dystrophy | Indefinitely, from onset |
| Intra-abdominal sepsis | From 5 days until infection resolves |

It is still safe in **acute** burns, trauma, stroke and cord injury (before day 5). If timing is unclear, use rocuronium.

### Malignant hyperthermia

Rapid temperature rise with rhabdomyolysis after succinylcholine or volatile anaesthetics, in genetically susceptible people. Severe, persistent masseter spasm should raise suspicion. Stop the trigger, give ==dantrolene 1–2.5 mg/kg IV every 5 min, maximum 10 mg/kg==, and cool the patient.

:::alert Sugammadex is not a rescue plan
It reverses rocuronium, but not fast or reliably enough for a patient you cannot intubate or oxygenate, and the sedative still works. Follow the failed airway algorithm.
:::

## Induction drugs {p 15-16}

Give one to any patient with any response, including to pain. All of them can worsen shock.

| Drug | Dose IV | Best for | Caution |
| --- | --- | --- | --- |
| Etomidate | 0.3 mg/kg | The default, in up to 90% of ED intubations. Stable haemodynamics; lowers intracranial pressure (ICP) | Brief myoclonus. Transient cortisol suppression, but no effect on mortality from a single dose in sepsis |
| Ketamine | 1.5 mg/kg | Severe asthma (bronchodilator), haemodynamic instability (second to etomidate), awake intubation | Can still cause hypotension when catecholamines are depleted. Avoid in head injury with *high* blood pressure; suitable if blood pressure is low. Give a benzodiazepine afterwards for emergence reactions |
| Propofol | 1.5 mg/kg | Raised ICP with good blood pressure | Vasodilation and myocardial depression: reduce or avoid in shock and older people. Pain on injection in up to 60%: use an antecubital vein |
| Midazolam | 0.2–0.3 mg/kg | Inferior choice | Negative inotrope, slow onset. 0.05–0.1 mg/kg if older or unstable |

:::update Etomidate or ketamine?
Among 2,365 critically ill adults, 28-day mortality was similar (28.1% ketamine, 29.1% etomidate), but **cardiovascular collapse was more common with ketamine** (22.1% against 17.0%). Trauma patients were excluded. This supports Rosen’s choice of etomidate as the default. [U: RSI trial, NEJM 2025]
:::

## Adjust RSI to the patient {p 16-18}

| Situation | Before | Drugs | After |
| --- | --- | --- | --- |
| Shock | Fluid or blood first. ==Norepinephrine 5–10 µg/min==, up by 5 µg/min every 3–5 min while MAP is 60 or less | ==Half the induction dose if shock persists:== etomidate 0.1–0.15 or ketamine 0.5–0.75 mg/kg. **Full** paralytic dose (succinylcholine 1.5 mg/kg) | Continue volume and vasopressor |
| Raised ICP | Fentanyl 3 µg/kg over 60 seconds. Keep **MAP at 100 or more** | Etomidate 0.3 or propofol 1.5 mg/kg, with succinylcholine | Propofol infusion allows repeated neurological checks |
| Status asthmaticus | BiPAP and continuous salbutamol (albuterol). IV epinephrine or SC terbutaline | Ketamine 1.5 mg/kg with succinylcholine 1.5 mg/kg | Low rate, low tidal volume, high inspiratory flow; accept a high CO₂ to avoid breath stacking. No IV lidocaine |
| Aortic dissection, intracranial bleed, cardiac ischaemia | Fentanyl 3 µg/kg, or esmolol, to blunt the pressure surge | Standard RSI | Another 3 µg/kg fentanyl if hypertension persists |
| Blunt cervical spine injury | In-line immobilisation | Standard RSI | Use a video laryngoscope, ideally hyperangulated: better view, less force and movement |

- **Never give fentanyl pretreatment to a patient in shock.** It removes the sympathetic tone that is maintaining the pressure.
- **Asthma is an exception:** RSI is usually still the method of choice even when the airway looks difficult.
- **Penetrating head and neck injury** rarely needs spinal immobilisation. It can delay care, make the airway harder and increase mortality.

## Confirm the tube {p 7-8}

| Method | What to know |
| --- | --- |
| Exhaled CO₂ over six breaths | The primary method. Purple means no CO₂, yellow means CO₂. It shows the tube is in the airway, not its depth. Six breaths wash out any CO₂ from the stomach |
| Ultrasound over the upper trachea | Good backup, especially during tube passage |
| Bougie through the tube | Stops at the right main bronchus if tracheal; passes freely if oesophageal. Tracheal rings may be felt |
| Flexible scope | Seeing tracheal rings is also a gold standard |
| Chest X-ray | Checks depth and main bronchus intubation. One frontal film cannot confirm the trachea |
| Auscultation, SpO₂ | Do both, rely on neither. SpO₂ may take minutes to fall after good preoxygenation |

**In cardiac arrest** CPR usually produces enough CO₂ (about 2%) for a colour change. No change can occasionally mean very low flow, but recheck the tube carefully before accepting that.

## After the tube {p 12-15}

- **Analgesia and sedation:** fentanyl 0.5–1 µg/kg with midazolam 0.1 mg/kg, guided by a sedation scale.
- **Propofol 0.05–0.1 mg/kg/min** is an alternative without hypotension or bleeding, and is useful in neurological emergencies because it wears off in under 5 minutes.
- **Paralyse only if** good sedation and analgesia fail to control ventilation: vecuronium 0.1 mg/kg.

## Devices and surgical airway {p 18-23}

| Device | Use and key points |
| --- | --- |
| Standard-shape VL (C-MAC, McGrath) | Can also be used for direct laryngoscopy (C-MAC). In one trial a bougie with C-MAC gave 96% first-pass success against 82% with a stylet |
| Hyperangulated VL (GlideScope, D-blade) | Insert in the midline and **always use a shaped stylet**. Useful for small mouth opening and an immobile neck |
| Flexible scope | Angioedema, obstruction, distorted anatomy, fixed neck. The patient keeps breathing. Needs practice: about 50% first-pass success in the ED |
| LMA, i-gel | Sit above the glottis. The i-gel has no cuff to inflate |
| Intubating LMA | Ventilates almost 100%; blind intubation works in 75–80%. Not for patients under about 30 kg |
| King laryngeal tube | Sits behind the larynx; both balloons inflate together |

All EGDs are temporary, do not protect against aspiration, and are safe for up to 4 hours. If a patient arrives with one in place: decompress the stomach, deflate and remove it, then intubate with VL.

:::proc VL with a hyperangulated blade: Walls’ four steps | Mouth, screen, mouth, screen
1. **Look in the mouth** to insert the blade in the midline.
2. **Look at the screen** to get the best view of the glottis.
3. **Look in the mouth** to insert the styletted tube alongside the blade.
4. **Look at the screen** to steer the tip through the cords.
:::
:::proc Emergency cricothyrotomy: scalpel, bougie, tube | Cannot intubate and cannot oxygenate
1. Find the cricothyroid membrane.
2. **Vertical** skin incision.
3. **Horizontal** incision through the membrane.
4. Pass a **bougie** into the trachea.
5. Railroad a **6.0 mm** tube over it, inflate the cuff and confirm with CO₂.

- Distorted anatomy, infection and coagulopathy are only relative contraindications. The airway comes first.
- Avoid in infants and young children; needle cricothyrotomy has a limited role there (see [[156]]).
- Needle and Seldinger kits are no longer recommended in adults because of paratracheal placement.
- About five practice procedures give basic competence.
:::

## Numbers to remember

:::numbers
3-3-2 | Fingers: mouth, mandible, larynx
93% | SpO₂ below this is inadequate
92% | Stop the attempt and bag
40–70 L/min | Flush-rate preoxygenation
0.3 mg/kg | Etomidate
1.5 mg/kg | Ketamine, propofol, succinylcholine
1.2 mg/kg | Rocuronium
2 mg/kg | Succinylcholine in a crash airway
50% | Induction dose in persistent shock
3 µg/kg | Fentanyl for raised ICP, over 60 seconds
Shock index > 0.8 | Higher risk of peri-intubation arrest
0.3% | ED rescue cricothyrotomy rate
:::

## Test yourself

:::recall
What are the three indications for intubation? | Failure to maintain or protect the airway, failure of ventilation or oxygenation, and anticipated clinical course.
Why is the gag reflex not used to judge airway protection? | It is absent in 12–25% of normal adults and does not predict airway protection. Use speech, swallowing and handling of secretions.
How is a failed airway defined? | Oxygenation cannot be maintained by BMV or EGD; or three best attempts by an experienced operator have failed; or one attempt shows it is impossible and no alternative device is available.
A patient had a spinal cord injury 3 weeks ago. Which paralytic, and why? | Rocuronium. Succinylcholine risks fatal hyperkalaemia from 5 days to 6 months after denervation.
How do you modify RSI in shock? | Volume first, norepinephrine early, half the dose of etomidate or ketamine if shock persists, and the full dose of paralytic.
What does “forced to act” mean? | The airway is clearly difficult but the patient is about to arrest or obstruct. Give RSI drugs, make one best attempt, and go straight to the failed airway algorithm if it fails.
:::
