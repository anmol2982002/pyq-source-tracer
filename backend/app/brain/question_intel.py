from __future__ import annotations

import re
from typing import Any

from app.brain.decomposer import extract_anchors, extract_content_tokens

DOMAIN_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("Resuscitation & Cardiology", re.compile(
        r"\b(?:cardiac\s+arrest|vf|vt|ventricular|atrial\s+fibrillation|atrial\s+flutter|pea|pulseless|"
        r"resuscitation|cpr|defibrillator|icd|pacing|cardiogenic|shock|pericarditis|stemi|fibrinolytic|"
        r"amiodarone|anti-?arrhythmic|cha2ds2|psvt|supraventricular|brugada|hypertensive\s+acute\s+heart|"
        r"heart\s+failure|cvp|central\s+venous|aortic\s+arch)\b", re.IGNORECASE)),
    ("Trauma & Orthopedics", re.compile(
        r"\b(?:trauma|fracture|dislocation|pelvic|cervical\s+spine|spinal\s+cord|thoracotomy|laparotomy|"
        r"compartment\s+syndrome|fasciotomy|tourniquet|flail\s+chest|tbi|traumatic\s+brain|le-?fort|"
        r"galeazzi|monteggia|gustilo|supracondylar|femoral\s+traction|laceration|blast\s+injur|"
        r"urethral\s+injury|bladder\s+injur|diaphragmatic\s+injury|globe\s+rupture|zygomatic|neck\s+trauma|"
        r"slipped\s+capital|displaced\s+tooth|tetanus)\b", re.IGNORECASE)),
    ("Airway & Anesthesia", re.compile(
        r"\b(?:airway|intubation|rsi|rapid\s+sequence|cricothyroidotomy|lemon|succinylcholine|ketamine|"
        r"bupivacaine|sedation|analgesia|capnogram|end\s+tidal|ventilatory|ventilator|ards|"
        r"hyperbaric\s+oxygen|transtracheal|oxyhemoglobin)\b", re.IGNORECASE)),
    ("Toxicology & Envenomation", re.compile(
        r"\b(?:poisoning|toxicity|overdose|methanol|paraquat|cyanide|hydroxocobalamin|oleander|oliander|"
        r"kerosene|acid\s+ingestion|organophosphorus|salicylate|snake\s+bite|dog\s+bite|bee\s+sting|"
        r"anaphylaxis|stevens-?johnson|toxic\s+epidermal|serotonin\s+syndrome|neuroleptic\s+malignant|"
        r"chemical\s+disaster|chemicals)\b", re.IGNORECASE)),
    ("Neurology", re.compile(
        r"\b(?:stroke|nihss|alteplase|thrombolytic|subarachnoid|seizure|status\s+epilepticus|"
        r"vertigo|delirium|brain\s+death|locked\s+in|lumbar\s+puncture|csf|cerebrospinal|"
        r"headache|autoregulation|spinal\s+shock)\b", re.IGNORECASE)),
    ("Pediatrics", re.compile(
        r"\b(?:pediatric|child|children|neonatal|newborn|infant|toddler|croup|tracheoesophageal|"
        r"child\s+abuse|haemolytic\s+uremic|nephrotic|testicular\s+torsion|drooling|appendicitis|"
        r"dehydration\s+in\s+a)\b", re.IGNORECASE)),
    ("Renal, Electrolytes & Acid-Base", re.compile(
        r"\b(?:acidosis|hypokalemia|hyperkalemia|hyponatremia|hypercalcemia|hyperuricemia|siadh|"
        r"acute\s+kidney|renal\s+replacement|hemodialysis|tumou?r\s+lysis)\b", re.IGNORECASE)),
    ("Medicine & Endocrine", re.compile(
        r"\b(?:sepsis|adrenal\s+crisis|thyroid\s+storm|burch|diabetic\s+ketoacidosis|hypoglycemia|"
        r"asthma|copd|pneumonia|pulmonary\s+o?edema|pancreatitis|bowel\s+obstruction|intestinal\s+obstruction|"
        r"hepatic\s+encephalopathy|hepatobiliary|gout|hemostasis|bleeding\s+disorder|heat\s+stroke|"
        r"ectopic\s+pregnancy|pre-?eclampsia|pregnancy|fistula)\b", re.IGNORECASE)),
    ("POCUS & Diagnostics", re.compile(
        r"\b(?:ultrasound|ultrasonography|pocus|imaging|radiology|ecg\s+features|ecg\s+findings|waveform)\b",
        re.IGNORECASE)),
    ("Disaster, EMS & Systems", re.compile(
        r"\b(?:disaster|triage|incident\s+command|ppe|personal\s+protective|radiation|prehospital|"
        r"telemedicine|simulation|tactile\s+casualty|combat\s+care)\b", re.IGNORECASE)),
]

SUBTASK_PATTERNS: list[tuple[str, re.Pattern[str], list[str]]] = [
    (
        "Classification / Types",
        re.compile(r"\b(?:classif\w+|types?\s+of|categories|stages|grading)\b", re.I),
        ["classification", "type", "grade", "stage", "category", "subclass", "divide"],
    ),
    (
        "Causes / Etiology",
        re.compile(r"\b(?:causes?|etiology|aetiology|risk\s+factors|precipit\w+)\b", re.I),
        ["cause", "etiology", "aetiology", "precipit", "trigger", "risk factor", "secondary to"],
    ),
    (
        "Pathophysiology / Mechanism",
        re.compile(r"\b(?:pathophysiology|mechanism\s+of\s+action|mechanism|pathogenesis|autoregulation)\b", re.I),
        ["mechanism", "pathophys", "pathogenes", "receptor", "pathway", "mediat", "response"],
    ),
    (
        "Clinical Features",
        re.compile(r"\b(?:clinical\s+features?|clinical\s+manifestations?|signs?\s+and\s+symptoms?|signs?|symptoms?|presentation)\b", re.I),
        [
            "clinical feature", "clinical manifestation", "sign", "symptom", "present",
            "neuroglycopen", "autonomic", "physical exam", "history", "diaphor", "altered mental",
        ],
    ),
    (
        "Diagnosis / Investigations",
        re.compile(r"\b(?:diagnos\w+|evaluation|workup|investigations?|imaging|ecg|criteria|scoring|score|scale|tests?|lab(?:oratory)?)\b", re.I),
        [
            "diagnos", "confirm", "criteria", "bedside", "serum", "plasma", "laboratory",
            "imaging", "ecg", "ct", "ultrasound", "evaluation", "workup", "threshold",
        ],
    ),
    (
        "Differential Diagnosis",
        re.compile(r"\b(?:differential\s+diagnosis|differentials?|versus|differentiate|mimics)\b", re.I),
        ["differential", "distinguish", "versus", "mimic", "mistaken for"],
    ),
    (
        "Management / Treatment",
        re.compile(r"\b(?:management|treatment|treat\w*|therapy|therapeutic|protocol|algorithm|approach\s+to|resuscitation|stabiliz\w+|reversal|prophylaxis|drugs?\s+used)\b", re.I),
        [
            "treatment", "management", "manage", "treat", "therapy", "protocol",
            "administer", "infusion", "bolus", "dextrose", "glucose", "glucagon",
            "octreotide", "dose", "dosage", "regimen", "fluid", "carbohydrate", "iv ",
        ],
    ),
    (
        "Indications",
        re.compile(r"\bindications?\b", re.I),
        ["indicat", "recommended for", "criteria for", "eligible", "use in"],
    ),
    (
        "Contraindications",
        re.compile(r"\bcontraindications?\b", re.I),
        ["contraindicat", "avoid", "should not be", "do not administer", "withhold"],
    ),
    (
        "Complications",
        re.compile(r"\b(?:complications?|adverse\s+effects?|side\s+effects?|limitations?|pitfalls?)\b", re.I),
        ["complicat", "adverse", "side effect", "toxicity", "risk of", "recurren", "morbidity"],
    ),
    (
        "Disposition / Follow-up",
        re.compile(r"\b(?:disposition|admission|discharge|follow[- ]?up|monitoring)\b", re.I),
        ["disposition", "admit", "admission", "discharge", "observation", "monitor", "follow-up"],
    ),
    (
        "Diagram / Anatomy",
        re.compile(r"\b(?:draw\s+and\s+label|diagram|anatomy|waveform|curve|algorithm\s+diagram)\b", re.I),
        ["figure", "curve", "layer", "anatomy", "waveform"],
    ),
]

DIRECTIVE_NOISE_WORDS = {
    "describe", "discuss", "explain", "outline", "enumerate", "mention", "define", "write",
    "short", "note", "notes", "briefly", "about", "clinical", "features", "manifestations",
    "signs", "symptoms", "diagnosis", "diagnostic", "investigations", "evaluation", "workup",
    "treatment", "management", "therapy", "protocol", "approach", "causes", "etiology",
    "pathophysiology", "mechanism", "classification", "types", "indications", "contraindications",
    "complications", "disposition", "emergency", "department", "ed", "patient", "patients",
    "steps", "role", "principles", "diff", "differential", "between", "and", "in", "of", "the",
}


def classify_domains(text: str) -> list[str]:
    found = [name for name, pat in DOMAIN_RULES if pat.search(text)]
    return found[:3] if found else ["General / Core"]


def extract_subject_tokens(stem: str) -> list[str]:
    """Extracts the disease/drug/procedure subject tokens (excluding generic directive verbs/nouns)."""
    toks = extract_content_tokens(stem)
    subj = [t for t in toks if t not in DIRECTIVE_NOISE_WORDS and not t.isdigit()]
    return subj[:8] if subj else toks[:6]


def extract_subtasks(stem: str) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for label, pat, cues in SUBTASK_PATTERNS:
        if pat.search(stem):
            tasks.append({"label": label, "cues": cues, "covered": None})
    if not tasks and stem:
        tasks.append({"label": "Core Concept & Overview", "cues": extract_content_tokens(stem)[:6], "covered": None})
    return tasks


def split_vignette_and_prompt(stem: str) -> tuple[str, str]:
    if " — " in stem:
        left, right = stem.split(" — ", 1)
        return left.strip(), right.strip()
    # Also detect long case preamble ending before question sentence
    m = re.match(
        r"^((?:A|An)\s+\d{1,3}[- ]year[- ]old\b.+?\.)\s+((?:Discuss|Describe|Outline|Enumerate|How|What|Mention|Explain).+)$",
        stem,
        re.IGNORECASE,
    )
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return "", stem


def enrich_question_intel(
    question: dict[str, Any],
    mappings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    stem = str(question.get("stem") or "")
    full_txt = str(question.get("raw_text") or stem)
    domains = classify_domains(full_txt)
    vignette, prompt = split_vignette_and_prompt(stem)
    subtasks = extract_subtasks(prompt or stem)
    anchors = extract_anchors(full_txt)
    keywords = extract_content_tokens(prompt or stem)[:10]

    part_by_label: dict[str, list[dict[str, Any]]] = {}
    if mappings:
        for m in mappings:
            if m.get("match_type") == "not_found":
                continue
            for pb in (m.get("part_breakdown") or []):
                lbl = str(pb.get("part_label") or "")
                if lbl:
                    part_by_label.setdefault(lbl, []).append(pb)

        valid_texts = " ".join(
            f"{m.get('matched_quote', '')} {m.get('chunk_content', '')} {m.get('parent_content', '')}"
            for m in mappings
            if m.get("match_type") != "not_found"
        ).lower()
        for st in subtasks:
            lbl = st["label"]
            hits = part_by_label.get(lbl, [])
            if hits:
                st["covered"] = True
                st["hits"] = [
                    {
                        "book_id": h.get("book_id"),
                        "book_title": h.get("book_title"),
                        "pdf_page": h.get("pdf_page"),
                        "printed_page": h.get("printed_page"),
                        "confidence": h.get("confidence"),
                        "quote": h.get("quote"),
                        "highlight_boxes": h.get("highlight_boxes") or [],
                    }
                    for h in hits
                ]
            elif valid_texts.strip():
                # Only treat as covered if explicit cue match exists AND isn't an incidental single-word mention
                st["covered"] = any(cue in valid_texts for cue in st["cues"])

    clean_subtasks = [
        {
            "label": st["label"],
            "covered": st["covered"],
            "hits": st.get("hits", []),
        }
        for st in subtasks
    ]
    return {
        "domains": domains,
        "vignette": vignette,
        "prompt": prompt,
        "subtasks": clean_subtasks,
        "anchors": anchors,
        "keywords": keywords,
    }
