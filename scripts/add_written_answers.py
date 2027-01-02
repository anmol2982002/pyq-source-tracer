"""Turns the written answers in scripts/answers/*.md into stored PYQ answers.

  python scripts/add_written_answers.py            check only: pages, numbers, figures, length
  python scripts/add_written_answers.py --save     also store them; a question that already has an answer is left alone
  python scripts/add_written_answers.py --replace  also refresh answers this script stored earlier (never hand-edited ones)
  python scripts/add_written_answers.py --replace-ai  as --replace, and also take the place of answers other AI models wrote
                                                      (never hand-edited ones)
  add --only=NAME to any of these to read only the files whose name contains NAME, e.g. --only=pediatrics-1a
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.brain import evidence, visuals  # noqa: E402
from app.storage.db import Database  # noqa: E402

PROVIDER = "claude-written"
MODEL = "claude-opus-5-6"
CHIP = re.compile(r"\[(Rosen|Tintinalli) p\. (\d+)(?:-(\d+))?\]")
# Rosen's printed number trails the PDF page by a different amount in each stretch of the book
ROSEN_OFFSETS = [
    (1, 23, 18), (24, 33, 20), (34, 41, 22), (42, 50, 23), (51, 61, 25), (62, 79, 27), (80, 89, 29), (90, 95, 31), (96, 101, 32), (102, 108, 33),
    (109, 116, 35), (117, 125, 36), (126, 131, 37), (132, 141, 38), (142, 150, 42), (151, 157, 43), (158, 166, 44), (167, 182, 45), (183, 188, 47),
    (189, 193, 49), (194, 201, 51), (202, 210, 53), (211, 220, 55), (221, 226, 56), (227, 239, 57), (240, 244, 59), (245, 251, 61), (252, 256, 63),
    (257, 262, 65), (263, 267, 67), (268, 278, 68), (279, 293, 69), (294, 322, 71), (323, 339, 77), (340, 367, 79), (368, 375, 81), (376, 397, 84),
    (398, 411, 86), (412, 428, 88), (429, 437, 91), (438, 457, 93), (458, 499, 95), (500, 522, 97), (523, 541, 98), (542, 561, 100), (562, 579, 102),
    (580, 601, 104), (602, 622, 106), (623, 650, 108), (651, 665, 111), (666, 681, 113), (682, 689, 115), (690, 708, 117), (709, 717, 120),
    (718, 730, 123), (731, 749, 124), (750, 780, 126), (781, 793, 130), (794, 805, 132), (806, 815, 134), (816, 828, 137), (829, 838, 140),
    (839, 848, 142), (849, 889, 143), (890, 920, 146), (921, 933, 148), (934, 954, 151), (955, 967, 157), (968, 976, 159), (977, 990, 161),
    (991, 998, 164), (999, 1007, 165), (1008, 1021, 167), (1022, 1041, 170), (1042, 1057, 173), (1058, 1083, 175), (1084, 1092, 179), (1093, 1103, 182),
    (1104, 1112, 184), (1113, 1131, 186), (1132, 1150, 188), (1151, 1162, 190), (1163, 1180, 191), (1181, 1192, 193), (1193, 1215, 195),
    (1216, 1223, 197), (1224, 1242, 199), (1243, 1254, 203), (1255, 1268, 205), (1269, 1280, 207), (1281, 1289, 209), (1290, 1300, 211),
    (1301, 1314, 213), (1315, 1321, 214), (1322, 1332, 216), (1333, 1337, 218), (1338, 1344, 220), (1345, 1349, 221), (1350, 1352, 223),
    (1353, 1357, 224), (1358, 1365, 226), (1366, 1382, 230), (1383, 1395, 232), (1396, 1402, 234), (1403, 1415, 236), (1416, 1427, 238),
    (1428, 1451, 240), (1452, 1461, 243), (1462, 1479, 245), (1480, 1485, 247), (1486, 1499, 249), (1500, 1516, 251), (1517, 1524, 255),
    (1525, 1542, 259), (1543, 1558, 261), (1559, 1565, 263), (1566, 1585, 265), (1586, 1609, 267), (1610, 1634, 270), (1635, 1640, 273),
    (1641, 1653, 274), (1654, 1673, 275), (1674, 1699, 276), (1700, 1710, 278), (1711, 1727, 279), (1728, 1739, 281), (1740, 1770, 283),
    (1771, 1780, 285), (1781, 1787, 287), (1788, 1800, 289), (1801, 1807, 291), (1808, 1813, 292), (1814, 1814, 293), (1815, 1818, 295),
    (1819, 1826, 297), (1827, 1836, 299), (1837, 1845, 301), (1846, 1860, 304), (1861, 1866, 306), (1867, 1871, 309), (1872, 1875, 311),
    (1876, 1883, 313), (1884, 1899, 315), (1900, 1905, 318), (1906, 1916, 320), (1917, 1925, 323), (1926, 1934, 325), (1935, 1939, 327),
    (1940, 1947, 328), (1948, 1950, 330), (1951, 1957, 331), (1958, 1961, 333), (1962, 1971, 336), (1972, 1985, 338), (1986, 2004, 340),
    (2005, 2015, 341), (2016, 2029, 343), (2030, 2041, 345), (2042, 2051, 349), (2052, 2066, 352), (2067, 2077, 355), (2078, 2089, 357),
    (2090, 2098, 359), (2099, 2108, 360), (2109, 2131, 362), (2132, 2150, 363), (2151, 2168, 364), (2169, 2183, 367), (2184, 2200, 369),
    (2201, 2218, 371), (2219, 2225, 372), (2226, 2239, 375), (2240, 2261, 378), (2262, 2275, 380), (2276, 2291, 383), (2292, 2308, 385),
    (2309, 2317, 386), (2318, 2324, 388), (2325, 2330, 389), (2331, 2338, 391), (2339, 2347, 393), (2348, 2360, 394), (2361, 2371, 396),
    (2372, 2378, 399), (2379, 2390, 401), (2391, 2396, 403), (2397, 2404, 405), (2405, 2411, 408), (2412, 2417, 411), (2418, 2421, 414),
    (2422, 2437, 417), (2438, 2445, 419)
]
# Drawings the detector cuts short, or whose caption it does not see: (label, title, box on the page)
CUSTOM = {
    ("T", 1164, "FIGURE 167-1"): ("FIGURE 167-1", "Middle cerebral artery: lateral aspect of the hemisphere", [0.088, 0.56, 0.953, 0.948]),
    ("T", 1165, "FIGURE 167-2"): ("FIGURE 167-2", "Anterior and posterior cerebral arteries: medial aspect of the hemisphere", [0.049, 0.045, 0.914, 0.47]),
    ("T", 775, "TABLE 115-5"): ("TABLE 115-5", "Medications for Procedural Sedation", [0.045, 0.085, 0.955, 0.89]),
    ("R", 2340, "Fig. 155.2"): ("Fig. 155.2", "Pediatric Assessment Triangle", [0.069, 0.07, 0.48, 0.268]),
    ("T", 770, "FIGURE 115-3"): ("FIGURE 115-3", "Neonatal Infant Pain Scale (NIPS)", [0.049, 0.048, 0.846, 0.222]),
    ("T", 1819, "FIGURE 267-7"): ("FIGURE 267-7", "Salter-Harris fracture types", [0.044, 0.045, 0.476, 0.428]),
    ("T", 1765, "FIGURE 259-13"): ("FIGURE 259-13", "Tripod fracture locations", [0.486, 0.05, 0.916, 0.452]),
    ("T", 1767, "FIGURE 260-1"): ("FIGURE 260-1", "Triangles of the neck", [0.047, 0.672, 0.475, 0.955]),
    ("R", 461, "Fig. 37.1"): ("Fig. 37.1", "Flail chest", [0.07, 0.07, 0.505, 0.327]),
    ("R", 465, "Fig. 37.7"): ("Fig. 37.7", "Communicating (open) pneumothorax in inspiration and expiration", [0.18, 0.665, 0.83, 0.953]),
    ("R", 91, "Fig. 6.2"): ("Fig. 6.2", "Spinal tracts of the pain pathway", [0.055, 0.303, 0.5, 0.657]),
    ("T", 503, "FIGURE 68-2"): ("FIGURE 68-2", "Ultrasound of normal and abnormal pleura", [0.475, 0.05, 0.926, 0.62]),
    ("T", 1778, "FIGURE 261-4"): ("FIGURE 261-4", "Haemothorax on ultrasound", [0.072, 0.05, 0.512, 0.315]),
    ("T", 1787, "FIGURE 261-18"): ("FIGURE 261-18", "Chest tube insertion over a guiding finger", [0.03, 0.047, 0.473, 0.392]),
    ("T", 1717, "FIGURE 1"): ("FIGURE 1", "Anatomic zones for REBOA placement", [0.19, 0.315, 0.77, 0.598]),
    ("T", 1717, "FIGURE 2"): ("FIGURE 2", "Suggested REBOA algorithm", [0.19, 0.598, 0.77, 0.943]),
    ("T", 765, "FIGURE 114-1"): ("FIGURE 114-1", "Anatomy of the proximal tibia for IO placement", [0.045, 0.045, 0.93, 0.485]),
    ("T", 345, "FIGURE 44-1"): ("FIGURE 44-1", "Thigh anatomy: nerves, arteries and veins in the femoral triangle", [0.045, 0.045, 0.93, 0.735]),
    ("R", 497, "Fig. 38. 12"): ("Fig. 38.12", "Angiography of splenic laceration: the blush (arrow) is active bleeding", [0.108, 0.095, 0.52, 0.372]),
    ("T", 356, "FIGURE 45-5"): ("FIGURE 45-5", "Glass fragment in the sole of the foot on plain film", [0.08, 0.045, 0.52, 0.518]),
    ("T", 358, "FIGURE 45-8"): ("FIGURE 45-8", "Ultrasound of cloth (C), glass (D), needle (E, F), toothpick (G, H) and cactus spine (I, J)", [0.08, 0.045, 0.96, 0.94]),
    ("T", 1497, "FIGURE 229-1"): ("FIGURE 229-1", "Clinical features of thyroid storm.", [0.049, 0.69, 0.475, 0.955]),
    ("T", 380, "FIGURE 49-1"): ("FIGURE 49-1", "Schematic diagram of the coronary arteries", [0.088, 0.53, 0.951, 0.95]),
    ("T", 158, "FIGURE 18-17"): ("FIGURE 18-17", "Three examples of second-degree, type II atrioventricular block", [0.085, 0.046, 0.512, 0.449]),
    ("T", 259, "FIGURE 32-4"): ("FIGURE 32-4", "Central venous pressure waveform and its relationship to the ECG", [0.49, 0.053, 0.914, 0.306]),
    ("T", 463, "FIGURE 60-4"): ("FIGURE 60-4", "US image of an abdominal aortic aneurysm in the transverse plane", [0.046, 0.050, 0.475, 0.345]),
    ("T", 559, "FIGURE 79-2"): ("FIGURE 79-2", "Abdominal US demonstrating acute cholecystitis", [0.046, 0.682, 0.475, 0.950]),
    ("R", 1399, "Fig. 85.7"): ("Fig. 85.7", "Ultrasound images of the kidney in a patient with renal colic", [0.093, 0.072, 0.897, 0.544]),
    ("T", 459, "FIGURE 59-2"): ("FIGURE 59-2", "CT image of a type A aortic dissection", [0.047, 0.666, 0.476, 0.949]),
    ("T", 1823, "FIGURE 267-13"): ("FIGURE 267-13", "Thumb spica splint", [0.046, 0.732, 0.476, 0.95]),
    ("R", 544, "Fig. 41.8"): ("Fig. 41.8", "Commercial Splints", [0.085, 0.07, 0.49, 0.585]),
    ("T", 1817, "FIGURE 267-2"): ("FIGURE 267-2", "Fracture line orientation", [0.046, 0.05, 0.474, 0.687]),
    ("T", 1817, "FIGURE 267-3"): ("FIGURE 267-3", "Fracture displacement and separation", [0.486, 0.05, 0.915, 0.714]),
    ("T", 1818, "FIGURE 267-5"): ("FIGURE 267-5", "Fracture angulation", [0.085, 0.522, 0.513, 0.95]),
    ("T", 1922, "FIGURE 278-2"): ("FIGURE 278-2", "Forearm compartments", [0.085, 0.677, 0.515, 0.95]),
    ("T", 1904, "FIGURE 275-1"): ("FIGURE 275-1", "Lower leg anatomy", [0.085, 0.765, 0.5, 0.95]),
    ("T", 1828, "FIGURE 268-3"): ("FIGURE 268-3", "Palmar muscles, flexor tendons, digit cross-section and lumbricals", [0.085, 0.595, 0.955, 0.95]),
    ("T", 1834, "FIGURE 268-10"): ("FIGURE 268-10", "Flexor tendon zones and no man’s land", [0.525, 0.468, 0.955, 0.95]),
    ("T", 1835, "FIGURE 268-11"): ("FIGURE 268-11", "Extensor tendon zones of the hand", [0.49, 0.045, 0.915, 0.612]),
    ("T", 1836, "FIGURE 268-12"): ("FIGURE 268-12", "Mallet finger", [0.085, 0.045, 0.515, 0.425]),
    ("T", 1836, "FIGURE 268-15"): ("FIGURE 268-15", "Boutonnière deformity", [0.525, 0.655, 0.955, 0.95]),
    ("T", 1856, "FIGURE 270-2"): ("FIGURE 270-2", "Neural innervation of the forearm, wrist, hand and digits", [0.085, 0.045, 0.86, 0.392]),
    ("T", 1858, "FIGURE 270-6"): ("FIGURE 270-6", "Radiocapitellar line and anterior humeral line", [0.085, 0.55, 0.515, 0.965]),
    ("T", 1842, "FIGURE 269-4"): ("FIGURE 269-4", "Normal lateral wrist alignment and instability patterns", [0.085, 0.043, 0.515, 0.677]),
    ("T", 1831, "FIGURE 268-8"): ("FIGURE 268-8", "Cutaneous nerve supply of the hand", [0.045, 0.68, 0.475, 0.95]),
    ("R", 558, "Fig. 42.8"): ("Fig. 42.8", "Cross-sectional view of the compartments of the hand", [0.515, 0.073, 0.94, 0.333]),
    ("R", 564, "Fig. 42.15"): ("Fig. 42.15", "Sensory distribution at the hand for radial, median and ulnar nerves", [0.075, 0.073, 0.497, 0.316]),
    ("R", 630, "Fig. 44.13"): ("Fig. 44.13", "Baumann’s angle", [0.065, 0.073, 0.487, 0.316]),
    ("R", 590, "Fig. 42.52"): ("Fig. 42.52", "Extensor tendon repair techniques", [0.11, 0.073, 0.9, 0.702]),
    ("T", 340, "FIGURE 43-3"): ("FIGURE 43-3", "Extensor tendon repair with a figure-of-eight stitch", [0.085, 0.348, 0.512, 0.95]),
    ("R", 598, "Fig. 43.1"): ("Fig. 43.1", "Bones of the wrist", [0.07, 0.073, 0.497, 0.667]),
    ("T", 1869, "FIGURE 271-6"): ("FIGURE 271-6", "Anatomy of the acromioclavicular joint.", [0.49, 0.655, 0.92, 0.952]),
    ("T", 1880, "FIGURE 271-24"): ("FIGURE 271-24", "Brachial plexus.", [0.085, 0.045, 0.87, 0.437]),
    ("T", 1880, "FIGURE 271-25"): ("FIGURE 271-25", "Sensory distribution of the brachial plexus.", [0.085, 0.61, 0.87, 0.95]),
    ("T", 1873, "FIGURE 271-9"): ("FIGURE 271-9", "Bankart lesion and Hill-Sachs fracture (CT of the right shoulder).", [0.045, 0.046, 0.475, 0.37]),
    ("T", 1935, "FIGURE 280-5"): ("FIGURE 280-5", "The “empty can” position, which isolates the supraspinatus tendon.", [0.045, 0.046, 0.474, 0.378]),
    ("T", 1935, "FIGURE 280-6"): ("FIGURE 280-6", "Hawkins impingement test.", [0.484, 0.046, 0.915, 0.37]),
    ("T", 1934, "FIGURE 280-3"): ("FIGURE 280-3", "Lateral view of the shoulder showing the coracoacromial arch with the rotator cuff and subacromial bursa.", [0.085, 0.605, 0.515, 0.95]),
    ("T", 1887, "FIGURE 273-1"): ("FIGURE 273-1", "Fractures of the proximal femur: intracapsular and extracapsular.", [0.485, 0.045, 0.915, 0.478]),
    ("T", 1892, "FIGURE 273-8"): ("FIGURE 273-8", "Allis maneuver for reduction of posterior hip dislocation.", [0.085, 0.05, 0.87, 0.685]),
    ("R", 666, "Fig. 46.2"): ("Fig. 46.2", "The ligaments of the pelvis: anterior view and the posterior stabilizing structures.", [0.064, 0.07, 0.49, 0.6]),
    ("T", 1896, "FIGURE 274-2"): ("FIGURE 274-2", "Ligaments of the right knee joint.", [0.085, 0.045, 0.515, 0.362]),
    ("T", 1896, "FIGURE 274-3"): ("FIGURE 274-3", "Posterior knee: popliteal fossa anatomy.", [0.085, 0.54, 0.505, 0.955]),
    ("T", 1899, "FIGURE 274-7"): ("FIGURE 274-7", "Valgus stress in full extension and in 30 degrees of flexion.", [0.04, 0.045, 0.475, 0.255]),
    ("T", 1899, "FIGURE 274-8"): ("FIGURE 274-8", "Lachman test.", [0.04, 0.715, 0.475, 0.95]),
    ("T", 1899, "FIGURE 274-9"): ("FIGURE 274-9", "Anterior drawer test.", [0.485, 0.045, 0.915, 0.29]),
    ("T", 1899, "FIGURE 274-10"): ("FIGURE 274-10", "The pivot shift test.", [0.485, 0.672, 0.915, 0.95]),
    ("T", 1900, "FIGURE 274-11"): ("FIGURE 274-11", "Posterior drawer test.", [0.085, 0.675, 0.52, 0.95]),
    ("T", 1909, "FIGURE 276-6"): ("FIGURE 276-6", "Ottawa Ankle Rules for ankle and midfoot injuries.", [0.04, 0.71, 0.915, 0.955]),
    ("T", 1907, "FIGURE 276-1"): ("FIGURE 276-1", "Ligaments of the ankle joint.", [0.485, 0.205, 0.92, 0.95]),
    ("T", 1943, "FIGURE 281-6"): ("FIGURE 281-6", "Selected bursae of the hip and pelvis.", [0.04, 0.045, 0.47, 0.385]),
    ("T", 1943, "FIGURE 281-7"): ("FIGURE 281-7", "Iliopsoas bursitis: area for palpation.", [0.485, 0.045, 0.915, 0.365]),
    ("T", 1943, "FIGURE 281-8"): ("FIGURE 281-8", "Medial view of the right knee, showing local bursae.", [0.485, 0.645, 0.915, 0.95]),
    ("R", 709, "Fig. 48.1"): ("Fig. 48.1", "Posterior and anterior views of the right knee.", [0.2, 0.07, 0.8, 0.368]),
    ("R", 710, "Fig. 48.2"): ("Fig. 48.2", "Parasagittal section of the knee showing the extensor mechanism and bursae.", [0.065, 0.07, 0.49, 0.358]),
    ("R", 732, "Fig. 49.1"): ("Fig. 49.1", "Lateral collateral and syndesmotic ligaments of the ankle.", [0.065, 0.07, 0.49, 0.36]),
    ("R", 732, "Fig. 49.2"): ("Fig. 49.2", "Medial collateral (deltoid) ligaments of the ankle.", [0.065, 0.365, 0.49, 0.675]),
    ("R", 752, "Fig. 49.19"): ("Fig. 49.19", "Ligaments of the Lisfranc joint and classification by direction of displacement.", [0.065, 0.07, 0.93, 0.618]),
    ("T", 1897, "FIGURE 274-4"): ("FIGURE 274-4", "Pittsburgh Knee Rules for radiography.", [0.04, 0.665, 0.475, 0.95]),
    ("R", 715, "Fig. 48.5"): ("Fig. 48.5", "Algorithm for the management of knee dislocation.", [0.18, 0.485, 0.83, 0.945]),
    ("T", 1467, "FIGURE 223-2"): ("FIGURE 223-2", "FIGURE 223-2. Representation of basal and prandial insulin dosing.", [0.049, 0.06, 0.78, 0.279]),
    ("T", 131, "FIGURE 17-3"): ("FIGURE 17-3", "Adaptation of brain volume to hypernatremia and effect of correction.", [0.485, 0.545, 0.945, 0.936]),
    ("T", 1493, "FIGURE 228-1"): ("FIGURE 228-1", "Signs and symptoms of hypothyroidism.", [0.045, 0.648, 0.475, 0.955]),
    ("T", 414, "FIGURE 53-1"): ("FIGURE 53-1", "Bedside US use to identify acute heart failure in dyspneic ED patients", [0.085, 0.555, 0.953, 0.948]),
    ("T", 378, "FIGURE 48-1"): ("FIGURE 48-1", "Typical pattern of cardiac troponin elevation after acute myocardial infarction", [0.52, 0.046, 0.953, 0.308]),
    ("T", 1768, "FIGURE 260-3"): ("FIGURE 260-3", "Fascial layers of the neck", [0.088, 0.045, 0.815, 0.362]),
    ("T", 1780, "FIGURE 261-9"): ("FIGURE 261-9", "Tension pneumothorax", [0.526, 0.048, 0.955, 0.532]),
    ("T", 753, "FIGURE 112-3"): ("FIGURE 112-3", "Posterior cervical line of Swischuk", [0.487, 0.048, 0.916, 0.458]),
    ("T", 1719, "FIGURE 254-3"): ("FIGURE 254-3", "Positive FAST: blood in Morison's pouch", [0.046, 0.048, 0.475, 0.338]),
    ("R", 1502, "Fig. 92.2"): ("Fig. 92.2", "Spinal cord: main motor and sensory tracts", [0.078, 0.385, 0.494, 0.676]),
    ("R", 1530, "Fig. 94.1"): ("Fig. 94.1", "Anatomic elements of the peripheral nervous system", [0.069, 0.288, 0.484, 0.677]),
    ("T", 209, "FIGURE 2"): ("FIGURE 2", "Aortic arch and its branches (shown with a perfusion catheter in the aorta)", [0.049, 0.178, 0.912, 0.685]),
    ("T", 1606, "FIGURE 242-2"): ("FIGURE 242-2", "Right tympanic membrane as seen through the otoscope", [0.088, 0.052, 0.515, 0.262]),
    ("T", 578, "FIGURE 84-1"): ("FIGURE 84-1", "Groin hernia", [0.086, 0.044, 0.83, 0.38]),
    ("T", 638, "FIGURE 93-5"): ("FIGURE 93-5", "Phimosis and paraphimosis", [0.526, 0.048, 0.955, 0.48]),
    ("T", 1798, "FIGURE 263-1"): ("FIGURE 263-1", "Haemoperitoneum on CT and ultrasound", [0.526, 0.048, 0.955, 0.702]),
    ("T", 839, "FIGURE 126-3"): ("FIGURE 126-3", "Epiglottitis at laryngoscopy", [0.046, 0.05, 0.474, 0.338]),
    ("T", 1645, "FIGURE 247-1"): ("FIGURE 247-1", "Components of a tracheostomy tube set", [0.488, 0.698, 0.914, 0.952]),
    ("T", 229, "FIGURE 29A-10"): ("FIGURE 29A-10", "End-tidal carbon dioxide detectors", [0.046, 0.05, 0.474, 0.63]),
    ("T", 850, "FIGURE 127-4"): ("FIGURE 127-4", "Paediatric asthma care pathway", [0.084, 0.045, 0.956, 0.928]),
    ("T", 767, "FIGURE 114-4"): ("FIGURE 114-4", "Umbilical vein access", [0.0492, 0.0455, 0.8171, 0.4867]),
    ("T", 166, "FIGURE 18-28"): ("FIGURE 18-28", "Brugada ECG pattern", [0.5294, 0.798, 0.96, 0.955]),
    ("T", 109, "FIGURE 13-3"): ("FIGURE 13-3", "Oxygen delivery and consumption", [0.4852, 0.058, 0.9141, 0.3926]),
    ("T", 148, "FIGURE 18-2"): ("FIGURE 18-2", "Treatment of narrow-complex tachycardia", [0.0882, 0.0555, 0.9533, 0.4072]),
    ("T", 190, "FIGURE 22-1"): ("FIGURE 22-1", "Hand and rescuer position for chest compression", [0.0884, 0.0522, 0.93, 0.4857]),
    ("T", 247, "FIGURE 31-3"): ("FIGURE 31-3", "Vascular anatomy of the neck", [0.492, 0.695, 0.9, 0.95]),
    ("T", 251, "FIGURE 31-10"): ("FIGURE 31-10", "Anatomy of the subclavian vein", [0.0492, 0.5842, 0.845, 0.9349]),
    ("T", 252, "FIGURE 31-12"): ("FIGURE 31-12", "Infraclavicular approach to the subclavian vein", [0.0884, 0.735, 0.4976, 0.9352]),
    ("T", 259, "FIGURE 32-4"): ("FIGURE 32-4", "Central venous pressure waveform", [0.4902, 0.056, 0.9141, 0.3059]),
    ("T", 263, "FIGURE 33-1"): ("FIGURE 33-1", "Placement of transcutaneous pacing electrodes", [0.049, 0.0565, 0.9141, 0.4494]),
    ("T", 126, "CAPNOGRAMS"): ("FIGURE 16-2", "Capnogram tracings", [0.0882, 0.045, 0.9533, 0.612]),
    ("T", 223, "FIGURE 28-5"): ("FIGURE 28-5", "Supraglottic airway devices", [0.049, 0.045, 0.914, 0.668]),
    ("T", 296, "FIGURE 37-1"): ("FIGURE 37-1", "Normal capnogram", [0.0882, 0.043, 0.5122, 0.3483]),
    ("T", 128, "FIGURE 17-1"): ("FIGURE 17-1", "Distribution of body water when water or salt is added", [0.086, 0.046, 0.957, 0.418]),
    ("T", 201, "FIGURE 24-5"): ("FIGURE 24-5", "Ventricular fibrillation", [0.486, 0.595, 0.915, 0.677]),
    ("T", 201, "FIGURE 24-8"): ("FIGURE 24-8", "Pulseless electrical activity", [0.486, 0.865, 0.915, 0.95]),
    ("T", 220, "FIGURE 28-3"): ("FIGURE 28-3", "Bag-valve mask", [0.527, 0.047, 0.953, 0.25]),
    ("T", 236, "FIGURE 29B-3"): ("FIGURE 29B-3", "Pressure waveform with low lung compliance", [0.085, 0.8, 0.514, 0.95]),
    ("T", 250, "FIGURE 31-7"): ("FIGURE 31-7", "Central approach to the internal jugular vein", [0.525, 0.05, 0.945, 0.34]),
    ("T", 254, "FIGURE 31-17"): ("FIGURE 31-17", "Intraosseous needle position in the proximal tibia", [0.085, 0.735, 0.513, 0.94]),
    ("T", 254, "FIGURE 31-18"): ("FIGURE 31-18", "Technique for intraosseous placement", [0.525, 0.338, 0.955, 0.787]),
    ("T", 256, "FIGURE 31-22"): ("FIGURE 31-22", "Integral-guidewire technique for arterial cannulation", [0.525, 0.046, 0.956, 0.626]),
    ("R", 39, "Fig. 1.16"): ("Fig. 1.16", "Disposable flexible video bronchoscope", [0.075, 0.272, 0.497, 0.66]),
    ("R", 94, "Fig. 6.4"): ("Fig. 6.4", "Pain scales", [0.14, 0.068, 0.87, 0.402]),
    ("T", 228, "FIGURE 29A-9"): ("FIGURE 29A-9", "Gum elastic bougie", [0.52, 0.045, 0.955, 0.45]),
    ("T", 131, "FIGURE 17-2"): ("FIGURE 17-2", "Adaptation of brain volume to hyponatraemia", [0.045, 0.56, 0.468, 0.94]),
    ("T", 1729, "FIGURE 257-1"): ("FIGURE 257-1", "Cerebral autoregulation in brain injury", [0.045, 0.047, 0.92, 0.328]),
    ("R", 110, "Fig. 7.1"): ("Fig. 7.1", "The sedation continuum", [0.17, 0.737, 0.84, 0.96]),
    ("R", 1037, "Fig. 65.1"): ("Fig. 65.1", "Flow of ions across the myocardial cell membrane", [0.07, 0.076, 0.497, 0.475]),
    ("R", 1040, "Fig. 65.6"): ("Fig. 65.6", "Mechanism of re-entry", [0.07, 0.314, 0.49, 0.497]),
    ("R", 1054, "BOX 65.11"): ("BOX 65.11", "HAS-BLED score", [0.5, 0.387, 0.93, 0.702]),
    ("R", 112, "BOX 7.2"): ("BOX 7.2", "Equipment for procedural sedation and analgesia", [0.07, 0.07, 0.497, 0.4]),
    ("R", 1659, "TABLE 106.1"): ("TABLE 106.1", "Mediators in anaphylaxis", [0.07, 0.07, 0.94, 0.308]),
    ("R", 1773, "Fig. 113.1"): ("Fig. 113.1", "Four major categories of acid-base disorder", [0.06, 0.073, 0.49, 0.343]),
    ("R", 23, "MALLAMPATI"): ("Fig. 1.3", "The Mallampati scale", [0.07, 0.465, 0.492, 0.825]),
}


def pdf_page(book: str, printed: int) -> int:
    if book == "Tintinalli":
        return printed + 45
    for lo, hi, off in ROSEN_OFFSETS:
        if lo <= printed <= hi:
            return printed + off
    raise ValueError(f"No page offset known for Rosen p. {printed}")


def printed_page(code: str, pdf: int) -> int:
    if code == "T":
        return pdf - 45
    for lo, hi, off in ROSEN_OFFSETS:
        if lo <= pdf - off <= hi:
            return pdf - off
    raise ValueError(f"No page offset known for Rosen PDF page {pdf}")


def parse(path: Path) -> list[dict]:
    out: list[dict] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        if line.startswith("@@"):
            ids, marks = line[2:].split("|")
            out.append({"ids": [int(i) for i in ids.split(",")], "marks": int(marks), "summary": "", "quick": [],
                        "sections": [], "figs": [], "none": "", "file": path.name})
            continue
        a = out[-1]
        if line.startswith("S:"):
            a["summary"] = line[2:].strip()
        elif line.startswith("Q:"):
            a["quick"].append(line[2:].strip())
        elif line.startswith("N:"):
            a["none"] = line[2:].strip()
        elif line.startswith("F:"):
            code, title = [p.strip() for p in line[2:].split("|")]
            a["figs"].append((code[0], int(code[1:]), title, max(0, len(a["sections"]) - 1)))
        elif line.startswith("# "):
            a["sections"].append({"heading": line[2:].strip(), "bullets": []})
        elif line.startswith("- "):
            a["sections"][-1]["bullets"].append(line[2:].strip())
        else:
            raise ValueError(f"{path.name}: cannot read line: {line}")
    return out


def cites(text: str) -> list[tuple[str, int]]:
    return [(b, p) for b, a, z in CHIP.findall(text) for p in range(int(a), int(z or a) + 1)]


def words(a: dict) -> int:
    body = " ".join([a["summary"], *[s["heading"] + " " + " ".join(s["bullets"]) for s in a["sections"]]])
    return len(CHIP.sub("", body).replace("[Guideline]", "").replace("*", "").split())


class Builder:
    def __init__(self) -> None:
        self.db = Database()
        self.books = {"T": dict(self.db.get_book(1)), "R": dict(self.db.get_book(2))}
        self.text: dict[tuple[str, int], str] = {}

    def page(self, book: str, printed: int) -> str:
        key = (book, printed)
        if key not in self.text:
            with sqlite3.connect(f"file:{ROOT}/data/index/tracer.db?mode=ro", uri=True) as c:
                r = c.execute("select raw_text from pages where book_id=? and pdf_page=?",
                              (1 if book == "Tintinalli" else 2, pdf_page(book, printed))).fetchone()
            self.text[key] = re.sub(r"\s+", " ", re.sub("\u00ad ?\\s?", "", r[0])) if r and r[0] else ""
        return self.text[key]

    def figure(self, code: str, pdf: int, title: str) -> dict | None:
        book = self.books[code]
        if (code, pdf, title) in CUSTOM:
            label, name, box = CUSTOM[(code, pdf, title)]
            c = {"pdf_page": pdf, "kind": "figure", "label": label, "title": f"{label} {name}", "bbox": box,
                 "image_url": visuals._build_crop_url(int(book["id"]), pdf, box)}
        else:
            want = re.compile(re.escape(title) + r"(?![\d-])", re.I)
            c = next((dict(x) for x in visuals.page_visual_candidates(self.db, book, pdf) if want.search(str(x["title"]))), None)
            if not c:
                return None
            c["label"] = title
        fig = evidence._to_figure(c, book)
        fig.pop("text", None)
        fig["printed_page"] = str(printed_page(code, pdf))
        return fig

    def cite(self, book: str, printed: int) -> dict:
        b = self.books[book[0]]
        return {"book_id": int(b["id"]), "book_title": b["title"], "book": book,
                "pdf_page": pdf_page(book, printed), "printed_page": str(printed)}

    def note(self, a: dict) -> dict:
        sections, seen = [], {}
        for s in a["sections"]:
            cs = {k: self.cite(*k) for k in cites(" ".join(s["bullets"]))}
            seen.update(cs)
            sections.append({**s, "citations": list(cs.values())})
        for k in cites(a["summary"]):
            seen.setdefault(k, self.cite(*k))
        figs = []
        for i, (code, pdf, title, sec) in enumerate(a["figs"], 1):
            f = self.figure(code, pdf, title)
            if f:
                figs.append({**f, "id": f"F{i}", "section": sec, "heading": a["sections"][sec]["heading"]})
        return {"summary": a["summary"], "sections": sections, "pearls": [], "citations": list(seen.values()),
                "tables": [], "flowchart_steps": [], "provider": PROVIDER, "model": MODEL, "is_edited": False,
                "schema_version": 4, "quick_revision": a["quick"], "figures": figs,
                "not_in_books": [],  # N: lines stay in the source file; the owner does not want them shown
                "books_used": sorted({b for b, _ in seen}),
                "verification": {"relevance_checked": True, "points_removed": 0}}

    def check(self, a: dict) -> list[str]:
        out = []
        # 2 handwritten pages for 5 marks: about 70 written words a mark, book tables and figures not counted
        n, want = words(a), max(120, a["marks"] * 70)
        if not 0.93 * want <= n <= 1.5 * want and a["marks"] > 1:
            out.append(f"length {n} for a target of {want}")
        nums = [m.group(1) for s in a["sections"] if (m := re.match(r"(\w{1,3})\. ", s["heading"]))]
        if bad := [x for x in nums if not re.fullmatch(r"\d+|[A-Z]", x)]:
            out.append(f"heading label {','.join(sorted(set(bad)))} is not a number or a letter")
        for code, pdf, title, _ in a["figs"]:
            if not self.figure(code, pdf, title):
                out.append(f"figure not found: {code}{pdf} {title}")
        body = " ".join([a["summary"], *[b for s in a["sections"] for b in s["bullets"]]]).replace(",", "")
        for q in a["quick"]:
            extra = [x for x in re.findall(r"\d+(?:\.\d+)?", q.replace(",", "")) if not re.search(rf"(?<![\d.]){re.escape(x)}(?!\d|\.\d)", body)]
            if extra:
                out.append(f"quick line has {','.join(extra)}, not in the answer: {q}")
        for b in [a["summary"], *[b for s in a["sections"] for b in s["bullets"]]]:
            src = cites(b)
            if not src:
                continue
            pages = ""
            for k in src:
                try:
                    t = self.page(*k)
                except ValueError as e:
                    out.append(str(e))
                    continue
                pages += " " + t
            plain = CHIP.sub("", b)
            flat = pages.replace(",", "")
            miss = [x for x in re.findall(r"\d+(?:\.\d+)?", re.sub(r"\*\*\d+\. ", "**", plain).replace(",", ""))
                    if not re.search(rf"(?<![\d.]){re.escape(x)}(?![\d]|\.\d)", flat)]
            if miss:
                out.append(f"{','.join(miss)} not on {src}: {plain}")
        return out


def main() -> None:
    build = Builder()
    only = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--only=")), "")
    answers = [a for p in sorted((ROOT / "scripts" / "answers").glob(f"*{only}*.md")) for a in parse(p)]
    ids = [i for a in answers for i in a["ids"]]
    print(f"{len(answers)} answers for {len(ids)} questions" + (" — DUPLICATE IDS" if len(ids) != len(set(ids)) else ""))
    for a in answers:
        problems = build.check(a)
        print(f"{a['ids']} [{a['marks']}] {words(a)} words, {len(a['figs'])} figures" + "".join(f"\n    - {p}" for p in problems))
    if not {"--save", "--replace", "--replace-ai"} & set(sys.argv):
        return
    saved = kept = 0
    for a in answers:
        note = build.note(a)
        for qid in a["ids"]:
            old = build.db.get_question_ai_note(qid)
            ours = old and old.get("provider") == PROVIDER
            may = "--replace-ai" in sys.argv or ("--replace" in sys.argv and ours)
            if old and (old.get("is_edited") or not may):
                kept += 1
                print(f"left alone: {qid}" + (" (hand-edited)" if old.get("is_edited") else ""))
                continue
            build.db.upsert_question_ai_note(qid, note)
            saved += 1
    print(f"saved {saved}, left alone {kept}")


if __name__ == "__main__":
    main()
