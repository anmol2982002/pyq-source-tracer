<!-- Cardiology group 5c: predictive values, confidence interval, sample size, type II error -->

@@ 1889 | 2
S: Positive predictive value (PPV) is the probability that a person with a positive test really has the disease.
Q: PPV = TP / (TP + FP).
Q: Rises with prevalence and with specificity.
# Formula
- **PPV** = true positives / (true positives + false positives) × 100.
- **In a 2×2 table:** a / (a + b), where a is true positive and b is false positive.
# Example
- **Data:** 200 patients with chest pain have a positive troponin test. Of these, 150 have infarction and 50 do not.
- **PPV** = 150 / 200 = 75%. Three of every four patients with a positive test have infarction.
# What affects it
- **Prevalence:** PPV is high when the disease is common and low when it is rare.
- **Specificity:** a more specific test has fewer false positives, so PPV rises.
# Use
- **Helps to rule in** a disease and to decide whether a positive test is enough to start treatment.
- **Low PPV:** confirm with a second, more specific test.
- **Example in the ED:** D-dimer has a low PPV for pulmonary embolism, so a positive result needs imaging.
# Limitation
- **Not a fixed property of the test.** A PPV from a specialist hospital cannot be applied to a community clinic.
N: standard biostatistics; example uses made-up round numbers

@@ 1890 | 2
S: Negative predictive value (NPV) is the probability that a person with a negative test really does not have the disease.
Q: NPV = TN / (TN + FN).
Q: Rises when prevalence falls and sensitivity is high.
# Formula
- **NPV** = true negatives / (true negatives + false negatives) × 100.
- **In a 2×2 table:** d / (c + d), where d is true negative and c is false negative.
# Example
- **Data:** 500 patients have a negative D-dimer. Of these, 495 have no embolism and 5 have embolism.
- **NPV** = 495 / 500 = 99%. Only 1 in 100 patients with a negative test has the disease.
# What affects it
- **Prevalence:** NPV is high when the disease is rare and low when it is common.
- **Sensitivity:** a more sensitive test has fewer false negatives, so NPV rises.
# Use
- **Helps to rule out** a disease and send the patient home safely.
- **Examples in the ED:** D-dimer for embolism, and serial high-sensitivity troponin for infarction.
# Limitation
- **Not a fixed property of the test.** In a high-risk patient, a negative test may not exclude the disease, so estimate the pretest probability first.
N: standard biostatistics; example uses made-up round numbers

@@ 1914 | 4
S: Predictive values tell the doctor what a test result means for the patient. Positive predictive value (PPV) is the chance of disease after a positive test. Negative predictive value (NPV) is the chance of no disease after a negative test.
Q: PPV = TP / (TP + FP). NPV = TN / (TN + FN).
Q: Higher prevalence: PPV up, NPV down.
# 2×2 table
- **Test positive |** disease present: true positive (a) | disease absent: false positive (b)
- **Test negative |** disease present: false negative (c) | disease absent: true negative (d)
# Positive predictive value
- **Formula:** a / (a + b).
- **Use:** helps to rule in disease.
- **Improves with** higher specificity and higher prevalence.
# Negative predictive value
- **Formula:** d / (c + d).
- **Use:** helps to rule out disease and discharge safely.
- **Improves with** higher sensitivity and lower prevalence.
# Worked example
- **Data:** a test with sensitivity 90% and specificity 80% is used in 1000 patients. The prevalence is 20%, so 200 have the disease and 800 do not.
- **Test positive:** 180 true positive and 160 false positive, total 340.
- **Test negative:** 20 false negative and 640 true negative, total 660.
- **PPV** = 180 / 340 = 53%.
- **NPV** = 640 / 660 = 97%.
# Effect of prevalence on the same test
- **Prevalence 2% |** PPV 8% | NPV 99.7%
- **Prevalence 20% |** PPV 53% | NPV 97%
- **Prevalence 50% |** PPV 82% | NPV 89%
- **Meaning:** the test has not changed, but its result means something different in each group.
# Difference from sensitivity and specificity
- **Sensitivity and specificity** start from the disease and ask how often the test is right. They describe the test.
- **Predictive values** start from the test result and ask how often the disease is present. They describe the patient in a given population.
# Use in the emergency department
- **Estimate pretest probability first,** then choose the test.
- **High NPV tests:** D-dimer for embolism and serial high-sensitivity troponin for infarction, in low-risk patients.
- **Low PPV:** a positive D-dimer does not prove embolism and needs imaging.
- **Screening for a rare disease** gives many false positives, so a second specific test is needed.
# Limitations
- **Results from one hospital** cannot be applied to another with a different prevalence.
- **For a value that does not depend on prevalence,** use likelihood ratios.
N: standard biostatistics; example uses made-up round numbers

@@ 1907 | 4
S: Sample size is the number of subjects a study needs to answer its question reliably. It is calculated before the study starts, from the expected effect, the accepted error and the variation in the data.
Q: Needs: α (0.05), power (80–90%), effect size, variability.
Q: One proportion: n = Z²pq / d².
Q: Two means: n per group = 2(Zα + Zβ)²σ² / d².
Q: Add 10–20% for dropouts.
# Why it is needed
- **Too small:** a real difference is missed (type II error).
- **Too large:** wastes time and money, and exposes patients to risk without need.
- **Required** by the ethics committee and by journals.
# What must be known
- **Type I error (α):** usually 0.05, so Zα = 1.96.
- **Power (1 − β):** usually 80% (Zβ = 0.84) or 90% (Zβ = 1.28).
- **Effect size:** the smallest difference that matters to patients.
- **Variability:** standard deviation, or expected proportion, from a pilot study or earlier papers.
- **Study design:** one or two groups, paired or not, and one-sided or two-sided test.
# Formulas
- **Prevalence (one proportion):** n = Z² × p × q / d². Here p is the expected proportion, q = 1 − p, and d is the allowed error.
- **Two means, per group:** n = 2 × (Zα + Zβ)² × σ² / d². Here σ is the standard deviation and d is the difference.
- **Two proportions, per group:** n = (Zα + Zβ)² × (p1q1 + p2q2) / (p1 − p2)².
# Worked example
- **Question:** what proportion of ED patients with sepsis get antibiotics within 1 hour? Earlier studies suggest 50%, and an error of 10% is allowed.
- **Calculation:** n = 1.96² × 0.5 × 0.5 / 0.1² = 96.04, rounded up to 97.
- **Dropouts of 10%:** 97 / 0.9 = 108 patients.
# Steps
- **1.** State the question and one primary outcome.
- **2.** Choose the design and the statistical test.
- **3.** Fix α, power and effect size.
- **4.** Calculate with a formula or software, such as G*Power or OpenEpi.
- **5.** Add 10% to 20% for dropouts and missing data.
- **6.** Write all the assumptions in the protocol.
# What makes the sample larger
- **Smaller difference,** greater variation, higher power or smaller α.
- **Cluster sampling:** multiply by the design effect.
# Special points in the ED
- **Rare conditions,** shifts without research staff and difficult consent slow recruitment. Check how many suitable patients come each month, and consider a multicentre study.
N: standard research methodology; example uses made-up round numbers

@@ 1891 | 2
S: A confidence interval (CI) is the range of values, calculated from a sample, that is likely to contain the true value in the population. The 95% CI is used most often.
Q: 95% CI = estimate ± 1.96 × standard error.
Q: Ratio: not significant if it includes 1. Difference: not significant if it includes 0.
# Meaning
- **95% CI:** if the study were repeated many times, 95% of such intervals would contain the true value.
# Calculation
- **Formula:** mean ± 1.96 × standard error, where standard error = standard deviation / √n.
- **Example:** mean systolic pressure 120 mm Hg, standard deviation 20, in 100 patients. Standard error = 2, so the 95% CI is 116 to 124 mm Hg.
# Interpretation
- **Narrow interval:** precise result, usually from a large sample.
- **Wide interval:** imprecise result, usually from a small sample.
- **Difference between groups:** not significant if the interval includes 0.
- **Odds ratio or relative risk:** not significant if the interval includes 1.
# Advantage over the P value
- **Shows the size and precision** of the effect, not only whether it is significant.
N: standard biostatistics; example uses made-up round numbers

@@ 1913 | 3
S: A confidence interval (CI) is the range of values, calculated from a sample, that is likely to contain the true value in the population. It shows both the size of an effect and how precise the estimate is.
Q: 95% CI = estimate ± 1.96 × standard error.
Q: Ratio: not significant if it includes 1. Difference: not significant if it includes 0.
Q: Larger sample = narrower interval.
# Meaning
- **95% CI:** if the study were repeated many times, 95% of such intervals would contain the true value.
- **Confidence limits:** the lower and upper ends of the interval.
# Calculation
- **For a mean:** mean ± 1.96 × standard error, where standard error = standard deviation / √n.
- **For a proportion:** p ± 1.96 × √(pq / n).
- **Multiplier:** 1.64 for 90%, 1.96 for 95% and 2.58 for 99% confidence.
- **Example:** mean systolic pressure 120 mm Hg, standard deviation 20, in 100 patients. Standard error = 2, so the 95% CI is 116 to 124 mm Hg.
# What changes the width
- **Narrower:** larger sample and less variation.
- **Wider:** small sample, more variation, or a higher confidence level.
# Interpretation
- **Difference between groups:** not significant if the interval includes 0.
- **Odds ratio or relative risk:** not significant if the interval includes 1.
- **Example:** relative risk of death 0.70 with 95% CI 0.55 to 0.89 is a significant benefit. With 95% CI 0.45 to 1.10 it is not.
- **Clinical importance:** check whether the whole interval lies in a range that matters to patients.
# Advantages over the P value
- **Gives the size, direction and precision** of the effect.
- **Shows whether a negative study was too small:** a wide interval may still include a useful effect.
# Limitation
- **Does not correct bias** or poor study design.
N: standard biostatistics; examples use made-up round numbers

@@ 1903 | 2
S: A type II error (β error) is a false negative conclusion. The study finds no difference between groups although a real difference exists, so a false null hypothesis is accepted.
Q: Type II = β = missed real difference.
Q: Power = 1 − β; usually 80% or more.
# Key facts
- **Power** = 1 − β. It is the chance of finding a real difference.
- **Accepted level:** β of 0.10 to 0.20, which gives a power of 90% to 80%.
- **Type I error (α)** is the opposite: finding a difference that does not exist.
# Causes
- **Small sample size,** which is the commonest.
- **Small true difference** between the groups.
- **Large variation** in the data, or poor measurement.
- **Very strict α level.**
# Example
- **Study:** a new drug truly lowers death in septic shock from 40% to 30%. A trial has only 30 patients in each group.
- **Result:** 12 deaths against 9 deaths, and the P value is above 0.05. The authors conclude that the drug does not work.
- **Error:** this is a type II error. About 353 patients in each group were needed for 80% power.
# Consequence
- **A useful treatment is rejected.**
# Prevention
- **Calculate the sample size** before the study, with power of at least 80%.
- **Use** accurate measurements and a multicentre design, and report confidence intervals.
N: standard biostatistics; example uses made-up numbers; 353 per group from the two-proportion formula with Z 1.96 and 0.84
