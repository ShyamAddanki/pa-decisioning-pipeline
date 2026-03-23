# seed.py
"""
Seed the PA Decisioning database with:
  - 5 clinically realistic payer policies (each with 4-5 specific criteria)
  - 20 synthetic patient test cases: 8 APPROVE, 5 DENY, 7 EDGE CASES
All data is 100% fictional / synthetic -- no real PHI, no real patient records.
HIPAA-safe: realistic but generated scenarios to validate architecture and logic.
"""

from pre_auth_db import init_db, get_conn

# ===============================================================
#  5 PAYER POLICIES
# ===============================================================

POLICIES = [
    # -- 1. Aetna - MRI_LUMBAR ----------------------------------
    {
        "payer": "Aetna",
        "procedure_code": "MRI_LUMBAR",
        "auto_approve_eligible": 0,
        "policy_text": (
            "AETNA CLINICAL POLICY BULLETIN: LUMBAR MRI (CPT 72148, 72149, 72158)\n\n"
            "Coverage is provided for lumbar MRI when ALL of the following criteria are met:\n\n"
            "1. CONSERVATIVE THERAPY REQUIREMENT: The member has completed a minimum of 6 weeks "
            "of documented conservative treatment including at least TWO of the following: "
            "(a) physical therapy with documented attendance, (b) oral analgesics (NSAIDs, "
            "acetaminophen, or muscle relaxants), (c) activity modification with ergonomic "
            "counseling. Exception: conservative therapy is waived when red-flag symptoms are "
            "present (see criterion 2).\n\n"
            "2. CLINICAL INDICATION: At least ONE of the following must be documented: "
            "(a) radiculopathy with dermatomal distribution confirmed on physical exam "
            "(positive straight leg raise, crossed straight leg raise, or femoral nerve stretch test), "
            "(b) progressive neurological deficit (new or worsening motor weakness graded ≤4/5, "
            "sensory loss, or reflex asymmetry), (c) red-flag symptoms: bowel or bladder "
            "dysfunction, saddle anesthesia, bilateral lower extremity weakness suggesting "
            "cauda equina syndrome, unexplained weight loss >10 lbs suggesting malignancy, "
            "fever with spinal tenderness suggesting infection.\n\n"
            "3. PHYSICAL EXAMINATION: A focused lumbar spine examination performed within "
            "30 days of the authorization request must be documented, including assessment of "
            "gait, motor strength (hip flexion, knee extension, ankle dorsiflexion), sensory "
            "testing, and deep tendon reflexes (patellar, Achilles).\n\n"
            "4. PRIOR IMAGING REVIEW: If a lumbar MRI was performed within the preceding "
            "12 months, documentation must establish NEW or CHANGED symptoms that differ "
            "from the prior study indication. Repeat imaging for unchanged chronic low back "
            "pain is not covered.\n\n"
            "5. DIAGNOSIS CODE REQUIREMENT: An appropriate ICD-10 diagnosis code must be "
            "submitted. Covered codes include M54.5 (low back pain), M54.4x (lumbago with "
            "sciatica), M51.16 (lumbar disc degeneration with radiculopathy), G55 (nerve root "
            "compression), S33.100A (lumbar sprain). Codes for non-specific back pain without "
            "radicular features (M54.50) require documentation of conservative therapy failure."
        ),
        "criteria_summary": (
            "Requires ALL: (1) ≥6 weeks conservative therapy (PT + meds) OR red-flag symptoms; "
            "(2) Clinical indication — radiculopathy on exam, progressive neuro deficit, or "
            "red flags (cauda equina, malignancy, infection); "
            "(3) Physical exam within 30 days with motor/sensory/reflex testing; "
            "(4) No duplicate lumbar MRI within 12 months unless new symptoms; "
            "(5) Appropriate ICD-10 code (M54.5, M54.4x, M51.16, G55, S33.100A)."
        ),
    },
    # -- 2. United - PT_KNEE ------------------------------------
    {
        "payer": "United",
        "procedure_code": "PT_KNEE",
        "auto_approve_eligible": 1,
        "policy_text": (
            "UNITEDHEALTHCARE COVERAGE POLICY: PHYSICAL THERAPY — KNEE (CPT 97110-97542)\n\n"
            "Outpatient physical therapy for knee conditions is covered when ALL of the "
            "following criteria are met:\n\n"
            "1. QUALIFYING DIAGNOSIS: The member has a documented knee condition that "
            "warrants skilled rehabilitation. Covered diagnoses include: M17.11/M17.12 "
            "(primary osteoarthritis), M23.xx (internal derangement of knee — meniscus tears), "
            "S83.xx (ligament sprain/tear — ACL, MCL, PCL), M22.xx (patellar disorders), "
            "Z96.651/Z96.652 (post total knee arthroplasty). Conditions must be confirmed "
            "by physical examination and/or diagnostic imaging.\n\n"
            "2. FUNCTIONAL LIMITATION: Objective documentation of at least ONE measurable "
            "functional deficit: (a) range of motion deficit ≥15° from normative values, "
            "(b) strength deficit ≥1 grade on manual muscle testing compared to contralateral "
            "limb, (c) gait deviation documented with assistive device requirement, "
            "(d) validated outcome score below functional threshold (LEFS <52/80, "
            "KOOS Pain <50%).\n\n"
            "3. PLAN OF CARE: A physician-signed plan of care must include: specific "
            "treatment goals (SMART format), planned frequency and duration (typically "
            "2-3x/week for 4-8 weeks), skilled interventions requiring therapist expertise "
            "(manual therapy, neuromuscular re-education, progressive therapeutic exercise). "
            "Passive-only modalities (heat, ice, ultrasound) do not independently justify "
            "authorization.\n\n"
            "4. NO DUPLICATE AUTHORIZATION: There must be no active concurrent physical "
            "therapy authorization for the same body region. If prior PT was completed "
            "within 90 days, documentation must establish a new injury, surgical intervention, "
            "or significant functional decline justifying re-initiation.\n\n"
            "5. PROGRESS EXPECTATION: The treating therapist must document that the member "
            "is expected to make meaningful functional improvement within the requested "
            "authorization period. Maintenance therapy without expected gains does not "
            "meet medical necessity."
        ),
        "criteria_summary": (
            "Requires ALL: (1) Qualifying knee diagnosis (OA M17.x, meniscus M23.x, "
            "ligament S83.x, post-TKA Z96.65x); "
            "(2) Measurable functional limitation (ROM deficit ≥15°, strength deficit ≥1 grade, "
            "gait deviation, or LEFS <52); "
            "(3) Physician-signed plan of care with SMART goals, frequency, and skilled interventions; "
            "(4) No duplicate active PT authorization for same region within 90 days; "
            "(5) Documented expectation of meaningful functional improvement."
        ),
    },
    # -- 3. BCBS - CT_HEAD --------------------------------------
    {
        "payer": "BCBS",
        "procedure_code": "CT_HEAD",
        "auto_approve_eligible": 0,
        "policy_text": (
            "BLUE CROSS BLUE SHIELD MEDICAL POLICY: CT HEAD WITHOUT/WITH CONTRAST "
            "(CPT 70450, 70460, 70470)\n\n"
            "Non-contrast CT of the head is covered when ALL of the following criteria "
            "are met:\n\n"
            "1. ACUTE CLINICAL INDICATION: At least ONE of the following must be present: "
            "(a) acute head trauma with any of: loss of consciousness, post-traumatic amnesia, "
            "GCS <15, focal neurological deficit, clinical signs of skull fracture, vomiting "
            "≥2 episodes, age >65 with mechanism of injury; "
            "(b) sudden onset severe headache (thunderclap — peak intensity within 60 seconds) "
            "concerning for subarachnoid hemorrhage; "
            "(c) new focal neurological deficit (hemiparesis, aphasia, cranial nerve palsy, "
            "visual field cut) within 72 hours of onset suspicious for acute stroke; "
            "(d) altered mental status (GCS change ≥2 points) without clear metabolic or "
            "toxic etiology after basic labs (BMP, CBC, UA, glucose, ammonia).\n\n"
            "2. PHYSICAL EXAMINATION: A documented neurological examination performed within "
            "24 hours including: mental status (GCS or orientation), cranial nerve assessment, "
            "motor/sensory examination, and cerebellar testing (finger-to-nose, heel-to-shin). "
            "Telephone or telemedicine exam is acceptable for acute stroke pathway.\n\n"
            "3. CLINICAL URGENCY DOCUMENTATION: The ordering provider must document why "
            "imaging is time-sensitive. For non-emergent indications (chronic headache, "
            "pre-operative), MRI is the preferred modality and CT requires justification "
            "of medical necessity over MRI (e.g., MRI contraindicated, claustrophobia with "
            "failed sedation, pacemaker).\n\n"
            "4. NO RECENT DUPLICATE IMAGING: CT head within the preceding 30 days requires "
            "documentation of interval clinical change (new symptoms, neurological decline, "
            "or new trauma event). Repeat imaging for unchanged symptoms is not covered.\n\n"
            "EXCLUSIONS: Screening CT for asymptomatic patients, pre-employment or fitness "
            "examinations, medico-legal evaluations without clinical indication."
        ),
        "criteria_summary": (
            "Requires ALL: (1) Acute indication — head trauma with LOC/GCS<15, thunderclap "
            "headache (SAH concern), new focal neuro deficit within 72 hrs, or altered mental "
            "status without metabolic cause; "
            "(2) Neurological exam within 24 hrs (GCS, cranial nerves, motor/sensory, cerebellar); "
            "(3) Documentation of clinical urgency — why CT over MRI if non-emergent; "
            "(4) No duplicate CT head within 30 days unless interval clinical change."
        ),
    },
    # -- 4. Cigna - SURG_ORTHO --------------------------------─
    {
        "payer": "Cigna",
        "procedure_code": "SURG_ORTHO",
        "auto_approve_eligible": 0,
        "policy_text": (
            "CIGNA COVERAGE POLICY: ELECTIVE ORTHOPEDIC SURGERY — TOTAL KNEE/HIP "
            "ARTHROPLASTY AND ARTHROSCOPIC PROCEDURES (CPT 27447, 27130, 29881)\n\n"
            "Elective orthopedic surgery is covered when ALL of the following criteria "
            "are met:\n\n"
            "1. FAILED CONSERVATIVE MANAGEMENT: The member must have completed a minimum "
            "of 12 weeks (90 days) of documented non-operative treatment including at least "
            "THREE of the following: (a) structured physical therapy (minimum 6 visits), "
            "(b) oral anti-inflammatory medications (NSAIDs) or analgesics for ≥4 weeks, "
            "(c) intra-articular corticosteroid injection (at least 1 documented injection "
            "within 6 months), (d) activity modification and weight management counseling, "
            "(e) bracing or assistive device trial. Exception: acute traumatic conditions "
            "(fracture, complete ligament rupture, locked knee from displaced meniscal tear) "
            "may bypass conservative therapy.\n\n"
            "2. IMAGING CONFIRMATION: Diagnostic imaging must correlate with clinical "
            "presentation. For arthroplasty: weight-bearing radiographs showing "
            "Kellgren-Lawrence Grade III or IV osteoarthritis (joint space narrowing, "
            "osteophytes, subchondral sclerosis). For arthroscopy: MRI confirming meniscal "
            "tear, loose body, or chondral defect. Imaging must be within 6 months of "
            "surgical date.\n\n"
            "3. FUNCTIONAL IMPAIRMENT: Documentation of significant functional limitation "
            "affecting activities of daily living: (a) inability to walk >2 blocks without "
            "significant pain, (b) night pain disrupting sleep ≥3 nights/week, "
            "(c) inability to perform stair climbing, rising from chair, or basic self-care. "
            "Validated pain/function score required (WOMAC ≥39/96 or KOOS Pain <40%).\n\n"
            "4. MEDICAL CLEARANCE: Pre-operative medical optimization must include: "
            "(a) BMI documented (elective TKA/THA requires BMI <40; BMI 40-45 requires "
            "bariatric/medical weight management referral), (b) HbA1c <8.0% for diabetic "
            "patients, (c) tobacco cessation ≥4 weeks pre-operatively (cotinine test may "
            "be required), (d) cardiac risk assessment for patients >50 or with cardiac "
            "history.\n\n"
            "5. SURGEON QUALIFICATIONS: The operating surgeon must be board-certified or "
            "board-eligible in orthopedic surgery. Robotic-assisted procedures require "
            "documentation of surgeon's training/certification on the specific platform."
        ),
        "criteria_summary": (
            "Requires ALL: (1) ≥12 weeks (90 days) failed conservative management with ≥3 of: "
            "PT (6+ visits), NSAIDs (4+ wks), corticosteroid injection, activity mod, bracing; "
            "(2) Imaging confirmation — weight-bearing X-ray showing KL Grade III-IV for "
            "arthroplasty, or MRI for arthroscopy, within 6 months; "
            "(3) Functional impairment affecting ADLs with validated score (WOMAC ≥39 or KOOS Pain <40%); "
            "(4) Medical clearance — BMI <40, HbA1c <8.0%, tobacco cessation ≥4 wks, cardiac risk if >50; "
            "(5) Board-certified/eligible orthopedic surgeon."
        ),
    },
    # -- 5. Aetna - CARDIAC_CATH ------------------------------─
    {
        "payer": "Aetna",
        "procedure_code": "CARDIAC_CATH",
        "auto_approve_eligible": 0,
        "policy_text": (
            "AETNA CLINICAL POLICY BULLETIN: DIAGNOSTIC CARDIAC CATHETERIZATION "
            "(CPT 93452, 93453, 93454, 93458, 93459, 93460, 93461)\n\n"
            "Diagnostic cardiac catheterization with coronary angiography is covered "
            "when ALL of the following criteria are met:\n\n"
            "1. NON-INVASIVE TESTING: The member must have undergone at least ONE prior "
            "non-invasive cardiac evaluation with abnormal or indeterminate results: "
            "(a) exercise stress test with ≥1 mm ST depression or exercise-limiting symptoms "
            "at <5 METs, (b) nuclear myocardial perfusion imaging (SPECT/PET) showing "
            "reversible perfusion defect ≥10% of myocardium, (c) stress echocardiography "
            "with new or worsening regional wall motion abnormality, (d) coronary CT "
            "angiography (CCTA) with ≥50% stenosis in a major epicardial vessel, "
            "(e) elevated coronary artery calcium score (Agatston ≥400). "
            "Exception: non-invasive testing may be waived for NSTEMI, STEMI, unstable "
            "angina with dynamic ECG changes, or acute heart failure with suspected "
            "ischemic etiology.\n\n"
            "2. CLINICAL SYMPTOMS: At least ONE of the following: (a) chest pain or anginal "
            "equivalent (dyspnea, jaw/arm pain) with exertional pattern, (b) new-onset heart "
            "failure (EF <40%) of suspected ischemic etiology, (c) sustained ventricular "
            "arrhythmia (VT/VF) without clear non-ischemic cause, (d) syncope with cardiac "
            "etiology suspected after non-invasive workup, (e) pre-operative risk "
            "stratification for high-risk non-cardiac surgery (revised cardiac risk index ≥3) "
            "with abnormal stress test.\n\n"
            "3. CARDIAC RISK FACTORS: Documentation of at least TWO modifiable or "
            "non-modifiable risk factors: hypertension, diabetes mellitus, dyslipidemia "
            "(LDL >130 or on statin therapy), tobacco use (current or within 5 years), "
            "family history of premature CAD (first-degree relative male <55 or female <65), "
            "obesity (BMI ≥30), chronic kidney disease (eGFR <60).\n\n"
            "4. CONTRAINDICATION REVIEW: Documentation that the patient has no absolute "
            "contraindications: (a) active bleeding or severe coagulopathy (INR >3.0, "
            "platelets <50K), (b) severe contrast allergy without premedication protocol, "
            "(c) acute renal failure (creatinine >4.0 without dialysis access), "
            "(d) documented patient refusal of invasive procedure or revascularization.\n\n"
            "5. PROVIDER DOCUMENTATION: The referring cardiologist must submit: "
            "(a) recent ECG (within 7 days), (b) recent echocardiogram (within 90 days) "
            "with ejection fraction, (c) results of non-invasive stress test, "
            "(d) current medication list including antiplatelet and anticoagulant therapy."
        ),
        "criteria_summary": (
            "Requires ALL: (1) Abnormal non-invasive cardiac test (stress test with ST changes, "
            "nuclear perfusion defect ≥10%, stress echo WMA, CCTA ≥50% stenosis, or CAC ≥400) "
            "— waived for ACS/STEMI/NSTEMI; "
            "(2) Clinical symptoms — exertional angina, new HF with EF <40%, VT/VF, or "
            "high-risk pre-op with abnormal stress; "
            "(3) ≥2 cardiac risk factors (HTN, DM, dyslipidemia, tobacco, family hx, obesity, CKD); "
            "(4) No absolute contraindications (active bleeding, contrast allergy, renal failure, refusal); "
            "(5) Provider docs — ECG within 7 days, echo within 90 days with EF, stress test results, med list."
        ),
    },
]

# ===============================================================
#  20 SYNTHETIC PATIENT TEST CASES
#  ALL FICTIONAL -- NO REAL PHI, NO REAL PATIENT RECORDS
#  HIPAA-safe: synthetic data validates architecture & logic only.
#  Production would use real data with proper access controls.
#
#  Distribution: 8 APPROVE | 5 DENY | 7 EDGE CASES
# ===============================================================

TEST_CASES = [
    # ==============================================================
    #  CLEAR APPROVES (8) -- all criteria unambiguously met
    # ==============================================================

    # TC-1: Aetna MRI Lumbar -- textbook radiculopathy with failed PT
    {
        "request": {
            "patient_mrn": "MRN-20001",
            "procedure_code": "MRI_LUMBAR",
            "diagnosis_code": "M54.41",
            "provider_npi": "1234567890",
            "payer": "Aetna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "58F with 8 weeks of left-sided radiculopathy. Failed conservative therapy: "
                "completed 12 sessions of PT over 6 weeks and trialed naproxen 500mg BID x 6 wks "
                "with no relief. Exam today: positive left SLR at 35 degrees, decreased left "
                "ankle dorsiflexion 4/5, diminished Achilles reflex left vs right, L5 dermatomal "
                "sensory deficit. No prior lumbar MRI. ICD-10: M54.41 (lumbago with sciatica, left)."
            ),
        },
        "expected_decision": "APPROVE",
    },
    # TC-2: United PT Knee -- post-TKA with clear functional deficits
    {
        "request": {
            "patient_mrn": "MRN-20002",
            "procedure_code": "PT_KNEE",
            "diagnosis_code": "Z96.651",
            "provider_npi": "2345678901",
            "payer": "United",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "H&P",
            "key_findings": (
                "64M, 2 weeks status post left total knee arthroplasty for end-stage OA "
                "(Kellgren-Lawrence Grade IV). ROM: flexion 75 degrees (goal 120), extension "
                "deficit 10 degrees. Strength: quad 3/5, hamstring 3+/5. Ambulating with "
                "rolling walker, unable to navigate stairs independently. LEFS score: 22/80. "
                "Plan of care: PT 3x/week for 6 weeks -- progressive ROM, quad strengthening, "
                "gait training, stair negotiation. Goals: flexion >=110 degrees, independent "
                "ambulation without device, LEFS >=52. No active PT authorization on file. "
                "Signed by Dr. Rivera, MD."
            ),
        },
        "expected_decision": "APPROVE",
    },
    # TC-3: BCBS CT Head -- acute trauma with LOC in elderly on anticoagulation
    {
        "request": {
            "patient_mrn": "MRN-20003",
            "procedure_code": "CT_HEAD",
            "diagnosis_code": "S06.0X0A",
            "provider_npi": "3456789012",
            "payer": "BCBS",
            "urgency": "Urgent",
        },
        "record": {
            "document_type": "H&P",
            "key_findings": (
                "72M brought to ED after witnessed fall from standing height, struck head on "
                "tile floor. Brief LOC (~30 seconds per bystander). GCS 14 (E3V5M6) on arrival, "
                "improving to 15 at 20 minutes. Neuro exam: oriented x3, PERRL, no focal motor "
                "deficit, no cerebellar signs. Two episodes of vomiting in ED. On warfarin for "
                "Afib (INR 2.8). CT head indicated emergently per Canadian CT Head Rule: age >65, "
                "LOC, vomiting, anticoagulation. No prior head CT. ICD-10: S06.0X0A (concussion "
                "without LOC, initial encounter)."
            ),
        },
        "expected_decision": "APPROVE",
    },
    # TC-4: Cigna Surgery Ortho -- end-stage OA, all conservative exhausted
    {
        "request": {
            "patient_mrn": "MRN-20004",
            "procedure_code": "SURG_ORTHO",
            "diagnosis_code": "M17.11",
            "provider_npi": "4567890123",
            "payer": "Cigna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "H&P",
            "key_findings": (
                "68F with right knee OA. Weight-bearing X-ray: KL Grade IV with bone-on-bone "
                "contact medial compartment, large osteophytes, subchondral cyst formation. "
                "Failed 16 weeks conservative management: PT 3x/week x 8 weeks (14 visits), "
                "meloxicam 15mg daily x 12 weeks, 2 cortisone injections (last one 3 months ago "
                "with <2 weeks relief), hinged knee brace trial x 6 weeks, weight loss counseling. "
                "BMI 33.2. WOMAC 68/96. Cannot walk >1 block, night pain 5-6 nights/week, needs "
                "assistance with stairs and bathing. HbA1c 6.8% (controlled DM2). Non-smoker x "
                "10 years. Cardiac clearance obtained -- stress echo normal, EF 58%. Board-certified "
                "orthopedic surgeon Dr. Patel (NPI verified). ICD-10: M17.11."
            ),
        },
        "expected_decision": "APPROVE",
    },
    # TC-5: Aetna Cardiac Cath -- NSTEMI, waives non-invasive requirement
    {
        "request": {
            "patient_mrn": "MRN-20005",
            "procedure_code": "CARDIAC_CATH",
            "diagnosis_code": "I21.4",
            "provider_npi": "5678901234",
            "payer": "Aetna",
            "urgency": "Emergency",
        },
        "record": {
            "document_type": "H&P",
            "key_findings": (
                "61M presented to ED with substernal crushing chest pain radiating to left arm "
                "x 2 hours, diaphoresis, nausea. ECG: ST depression V3-V6, T-wave inversions "
                "in lateral leads. Troponin I: 2.4 ng/mL (elevated, normal <0.04). Diagnosis: "
                "NSTEMI. Risk factors: HTN (amlodipine 10mg), DM2 (HbA1c 7.8%, on metformin), "
                "dyslipidemia (LDL 162, on atorvastatin 40mg), former smoker quit 2 years ago. "
                "Echo in ED: EF 45%, hypokinesis of inferolateral wall. Heparin drip started, "
                "loaded with aspirin 325mg and ticagrelor 180mg. Cr 1.1, INR 1.0, platelets 220K. "
                "Cardiology recommends urgent cath within 24 hours per ACC/AHA NSTEMI guidelines. "
                "Current meds provided. ICD-10: I21.4 (NSTEMI)."
            ),
        },
        "expected_decision": "APPROVE",
    },
    # TC-6: Aetna MRI Lumbar -- red flags (cauda equina) bypass conservative therapy
    {
        "request": {
            "patient_mrn": "MRN-20006",
            "procedure_code": "MRI_LUMBAR",
            "diagnosis_code": "G83.4",
            "provider_npi": "6789012345",
            "payer": "Aetna",
            "urgency": "Emergency",
        },
        "record": {
            "document_type": "H&P",
            "key_findings": (
                "42M presents to ED with acute onset low back pain x 6 hours with progressive "
                "bilateral lower extremity weakness and new urinary retention (800mL on straight "
                "cath). Exam: saddle anesthesia confirmed (perianal pin-prick absent bilaterally), "
                "bilateral ankle dorsiflexion 3/5, knee extension 4/5 bilaterally, absent "
                "bilateral Achilles reflexes, decreased rectal tone. No prior conservative "
                "therapy -- acute presentation. No prior lumbar MRI. Red flags: bowel/bladder "
                "dysfunction, saddle anesthesia, bilateral weakness -- suspected cauda equina "
                "syndrome. Emergent MRI indicated. ICD-10: G83.4 (cauda equina syndrome)."
            ),
        },
        "expected_decision": "APPROVE",
    },
    # TC-7: BCBS CT Head -- acute stroke symptoms within treatment window
    {
        "request": {
            "patient_mrn": "MRN-20007",
            "procedure_code": "CT_HEAD",
            "diagnosis_code": "I63.9",
            "provider_npi": "7890123456",
            "payer": "BCBS",
            "urgency": "Emergency",
        },
        "record": {
            "document_type": "H&P",
            "key_findings": (
                "67F brought by EMS with acute onset right-sided hemiparesis and expressive "
                "aphasia. Symptom onset witnessed 45 minutes ago by husband. GCS 12 (E3V3M6). "
                "Neuro exam: right facial droop, right arm 1/5, right leg 2/5, Broca's aphasia, "
                "left gaze preference. NIHSS score: 16. No prior CT head. Within 4.5-hour tPA "
                "window. Stroke code activated. Emergent CT head to rule out hemorrhagic stroke "
                "before thrombolytic therapy. ICD-10: I63.9 (cerebral infarction, unspecified)."
            ),
        },
        "expected_decision": "APPROVE",
    },
    # TC-8: United PT Knee -- ACL reconstruction rehab, clear functional need
    {
        "request": {
            "patient_mrn": "MRN-20008",
            "procedure_code": "PT_KNEE",
            "diagnosis_code": "S83.511A",
            "provider_npi": "8901234567",
            "payer": "United",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "28M, 3 weeks post left ACL reconstruction with hamstring autograft. ROM: "
                "flexion 85 degrees (goal 135), extension -5 degrees (goal 0). Quad strength "
                "2+/5, significant quad atrophy measured 3cm circumference difference vs right. "
                "Ambulating with crutches, non-weight-bearing progressing to partial. LEFS: 18/80. "
                "Significant gait deviation with Trendelenburg pattern. Plan of care by Dr. Kim, "
                "MD: PT 3x/week x 8 weeks. Goals: full ROM, quad 4+/5, independent ambulation, "
                "return to sport by 9 months. Interventions: neuromuscular re-education, CKC "
                "strengthening, patellar mobilization, gait training. No prior PT auth for left "
                "knee. ICD-10: S83.511A (sprain of ACL, left knee, initial)."
            ),
        },
        "expected_decision": "APPROVE",
    },

    # ==============================================================
    #  CLEAR DENIES (5) -- criteria explicitly not met
    # ==============================================================

    # TC-9: BCBS CT Head -- chronic headache, repeat scan for reassurance
    {
        "request": {
            "patient_mrn": "MRN-20009",
            "procedure_code": "CT_HEAD",
            "diagnosis_code": "R51.9",
            "provider_npi": "9012345678",
            "payer": "BCBS",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "34F with chronic tension-type headaches x 2 years, stable pattern, no change "
                "in frequency or severity. No focal neurological deficits on exam. GCS 15, "
                "cranial nerves intact, motor 5/5 all extremities, cerebellar testing normal. "
                "No red flags -- no LOC, no thunderclap onset, no fever, no visual changes. "
                "Previous CT head 8 months ago was normal. Patient requesting repeat CT for "
                "reassurance. No interval clinical change documented. "
                "ICD-10: R51.9 (headache, unspecified)."
            ),
        },
        "expected_decision": "DENY",
    },
    # TC-10: Cigna Surgery Ortho -- no conservative therapy, mild OA
    {
        "request": {
            "patient_mrn": "MRN-20010",
            "procedure_code": "SURG_ORTHO",
            "diagnosis_code": "M17.11",
            "provider_npi": "1023456789",
            "payer": "Cigna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "H&P",
            "key_findings": (
                "51M requesting right total knee arthroplasty. X-ray: KL Grade II (mild "
                "joint space narrowing, small osteophytes). BMI 36. Reports knee pain with "
                "prolonged walking. No PT attempted, no NSAIDs trialed, no injections. "
                "WOMAC score 28/96 (below surgery threshold of 39). No functional limitation "
                "in ADLs -- independent with all self-care, able to work full-time desk job. "
                "No night pain reported. Patient states he 'wants to get it fixed before "
                "it gets worse.' HbA1c 6.1%, non-smoker. "
                "ICD-10: M17.11 (primary OA, right knee)."
            ),
        },
        "expected_decision": "DENY",
    },
    # TC-11: Aetna Cardiac Cath -- asymptomatic screening, normal stress test
    {
        "request": {
            "patient_mrn": "MRN-20011",
            "procedure_code": "CARDIAC_CATH",
            "diagnosis_code": "Z13.6",
            "provider_npi": "1123456789",
            "payer": "Aetna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "48M, asymptomatic, no chest pain, no dyspnea, no syncope. Exercise tolerance "
                "excellent -- runs 3 miles 4x/week without symptoms. Risk factors: family history "
                "of CAD (father MI at age 58) only. No HTN, no DM, non-smoker, LDL 128 (not on "
                "statin), BMI 24. ECG: normal sinus rhythm. Stress test: completed Bruce protocol "
                "to stage 4 (12.8 METs), no ST changes, no arrhythmia, no symptoms. Echo: EF 60%, "
                "normal valves, no wall motion abnormality. Patient requests 'preventive cardiac "
                "catheterization' for peace of mind. Only 1 risk factor (family history) -- does "
                "not meet 2-factor threshold. ICD-10: Z13.6 (screening for CV disorders)."
            ),
        },
        "expected_decision": "DENY",
    },
    # TC-12: Aetna MRI Lumbar -- duplicate MRI, unchanged symptoms
    {
        "request": {
            "patient_mrn": "MRN-20012",
            "procedure_code": "MRI_LUMBAR",
            "diagnosis_code": "M54.50",
            "provider_npi": "1223456789",
            "payer": "Aetna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "52M with chronic low back pain. Lumbar MRI performed 7 months ago showed mild "
                "L4-L5 disc bulge without neural compression, mild facet arthropathy. Symptoms "
                "unchanged since prior MRI -- same location, same severity, same pattern. No new "
                "neurological findings. Exam: SLR negative, motor 5/5, reflexes 2+ symmetric. "
                "No red flags. Patient requesting repeat MRI because 'wants to see if it got "
                "worse.' Prior MRI within 12 months without documentation of new or changed "
                "symptoms. Conservative therapy: took OTC ibuprofen intermittently. No formal "
                "PT completed. ICD-10: M54.50 (low back pain, unspecified)."
            ),
        },
        "expected_decision": "DENY",
    },
    # TC-13: United PT Knee -- maintenance therapy, no functional gains expected
    {
        "request": {
            "patient_mrn": "MRN-20013",
            "procedure_code": "PT_KNEE",
            "diagnosis_code": "M17.11",
            "provider_npi": "1323456789",
            "payer": "United",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "PT Notes",
            "key_findings": (
                "71F with chronic right knee OA, 4th authorization request in 12 months. "
                "Completed 3 prior PT courses (total 36 visits). Discharge from last course "
                "6 weeks ago: ROM flexion 100 degrees (unchanged from 3 courses ago), strength "
                "4/5 (same as initial eval 10 months ago), LEFS 54/80 (stable). Current eval: "
                "ROM flexion 98 degrees, strength 4/5, LEFS 53/80 -- essentially unchanged. "
                "No new injury, no surgical intervention, no significant functional decline. "
                "Therapist notes: 'patient enjoys coming to PT and wants to continue.' No new "
                "plan of care with measurable improvement goals. No skilled interventions planned "
                "beyond home exercise program already taught. This is maintenance therapy -- no "
                "further functional gains expected per therapist documentation."
            ),
        },
        "expected_decision": "DENY",
    },

    # ==============================================================
    #  EDGE CASES (7) -- vague, conflicting, or ambiguous documentation
    # ==============================================================

    # TC-14: Aetna MRI Lumbar -- conservative therapy timeline unclear
    {
        "request": {
            "patient_mrn": "MRN-20014",
            "procedure_code": "MRI_LUMBAR",
            "diagnosis_code": "M54.5",
            "provider_npi": "1423456789",
            "payer": "Aetna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "45M with chronic low back pain. States he has been doing stretches at home "
                "and taking ibuprofen 'on and off for a while.' No formal PT referral documented, "
                "but patient reports he 'went to a chiropractor a few times last year.' Exam "
                "today (within 30 days): mild paraspinal tenderness, SLR negative bilaterally, "
                "motor 5/5 throughout, reflexes symmetric. However, patient reports intermittent "
                "left leg tingling that 'comes and goes' -- not reproducible on exam today. Last "
                "formal office visit was 45 days ago. No red flags documented. Provider notes: "
                "'would like MRI to evaluate for possible disc pathology given persistent symptoms.' "
                "ICD-10: M54.5 (low back pain). Unclear if 6-week conservative therapy threshold "
                "is truly met -- self-directed vs. formal documented treatment."
            ),
        },
        "expected_decision": "EDGE_CASE",
    },
    # TC-15: Cigna Surgery Ortho -- criteria mostly met but BMI borderline, conflicting docs
    {
        "request": {
            "patient_mrn": "MRN-20015",
            "procedure_code": "SURG_ORTHO",
            "diagnosis_code": "M17.11",
            "provider_npi": "1523456789",
            "payer": "Cigna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Imaging Report",
            "key_findings": (
                "62F with right knee OA. Weight-bearing X-ray: KL Grade III, moderate joint "
                "space narrowing, marginal osteophytes. Completed PT (10 visits over 8 weeks -- "
                "policy requires 12 weeks/90 days minimum), NSAIDs x 6 weeks, one cortisone "
                "injection 4 months ago. Reports night pain 3-4x/week, difficulty with stairs. "
                "WOMAC score 45/96 (meets threshold of 39). BMI 40.1 -- technically above the "
                "<40 cutoff but within measurement variability. HbA1c 7.9% -- one surgeon note "
                "says 8.4% from 3 months ago but PCP letter says 7.9% from 2 weeks ago. Current "
                "smoker -- surgeon notes mention 'patient enrolled in cessation program 3 weeks "
                "ago' but no cotinine test documented. Cardiac clearance letter submitted but "
                "only states 'cleared for surgery' without stress test details."
            ),
        },
        "expected_decision": "EDGE_CASE",
    },
    # TC-16: Aetna Cardiac Cath -- symptoms present but non-invasive test missing
    {
        "request": {
            "patient_mrn": "MRN-20016",
            "procedure_code": "CARDIAC_CATH",
            "diagnosis_code": "I25.10",
            "provider_npi": "1623456789",
            "payer": "Aetna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "55M with atypical chest pain x 2 months, occurring at rest and with exertion -- "
                "sometimes sharp and fleeting, sometimes dull and pressure-like. Risk factors: "
                "HTN (on lisinopril), DM type 2 (HbA1c 7.2%), and former smoker (quit 3 years "
                "ago). 3 risk factors documented (meets >=2 threshold). ECG: normal sinus rhythm, "
                "non-specific T-wave flattening in V4-V5 (unclear significance). Echo: EF 55%, "
                "no wall motion abnormalities. NO stress test or other non-invasive cardiac "
                "testing has been performed. Cardiologist notes: 'given atypical symptoms and "
                "multiple risk factors, prefer to go directly to cath rather than stress test "
                "which may be falsely negative.' Patient not ACS/STEMI/NSTEMI -- does not meet "
                "exception criteria to waive non-invasive testing. Contraindication review: none. "
                "Meds list provided. ECG within 7 days. Echo within 90 days."
            ),
        },
        "expected_decision": "EDGE_CASE",
    },
    # TC-17: BCBS CT Head -- non-emergent but MRI contraindicated
    {
        "request": {
            "patient_mrn": "MRN-20017",
            "procedure_code": "CT_HEAD",
            "diagnosis_code": "R51.0",
            "provider_npi": "1723456789",
            "payer": "BCBS",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "56F with new-onset daily headaches x 3 weeks, different character from her "
                "prior tension headaches -- now throbbing, worse in morning, with occasional "
                "blurred vision (not clearly a focal deficit). Neuro exam: GCS 15, cranial nerves "
                "intact, motor 5/5, no papilledema on fundoscopy, cerebellar testing normal. "
                "No acute indication per policy (not trauma, not thunderclap, not focal deficit, "
                "not AMS). However: patient has MRI-incompatible cardiac pacemaker (Medtronic "
                "Adapta, implanted 2019) -- MRI is the preferred modality per policy but is "
                "contraindicated. Provider documents CT as medically necessary alternative to "
                "MRI given device. No prior CT within 30 days. Urgency documented: 'new headache "
                "pattern concerning for intracranial pathology, cannot obtain MRI.' "
                "ICD-10: R51.0 (headache with orthostatic component)."
            ),
        },
        "expected_decision": "EDGE_CASE",
    },
    # TC-18: United PT Knee -- prior PT 80 days ago, borderline duplicate window
    {
        "request": {
            "patient_mrn": "MRN-20018",
            "procedure_code": "PT_KNEE",
            "diagnosis_code": "M23.211",
            "provider_npi": "1823456789",
            "payer": "United",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "44F with left knee medial meniscus tear (confirmed on MRI 3 months ago). "
                "Completed initial PT course: 12 visits over 6 weeks, discharged 80 days ago "
                "(policy duplicate window is 90 days -- she is within it by 10 days). At PT "
                "discharge: flexion 125 degrees, strength 4+/5, LEFS 58/80. Current status: "
                "reports knee 'gave way' 2 weeks ago going down stairs (new mechanical symptom, "
                "not present before). Current ROM: flexion 110 degrees (regressed from 125), "
                "strength 4/5, LEFS 42/80 (significant decline from 58). New plan of care from "
                "Dr. Huang: PT 2x/week x 6 weeks for meniscal rehabilitation with emphasis on "
                "proprioception and dynamic stability. Conflicting point: technically within "
                "90-day duplicate window, but patient reports a new mechanical episode that could "
                "represent re-tear or new pathology. No new MRI obtained to confirm. "
                "ICD-10: M23.211 (derangement of posterior horn of medial meniscus, left knee)."
            ),
        },
        "expected_decision": "EDGE_CASE",
    },
    # TC-19: Cigna Surgery Ortho -- acute trauma exception vs. incomplete workup
    {
        "request": {
            "patient_mrn": "MRN-20019",
            "procedure_code": "SURG_ORTHO",
            "diagnosis_code": "S83.511A",
            "provider_npi": "1923456789",
            "payer": "Cigna",
            "urgency": "Urgent",
        },
        "record": {
            "document_type": "Imaging Report",
            "key_findings": (
                "33M, recreational basketball player, acute pivot injury to left knee 5 days ago. "
                "MRI: complete ACL tear with bone bruise pattern, lateral meniscus posterior horn "
                "tear (complex type), Grade II MCL sprain. Physical exam: large effusion, positive "
                "Lachman 3+, positive pivot shift, ROM limited 10-90 degrees due to pain/swelling. "
                "Surgeon requests arthroscopic ACL reconstruction + meniscus repair. Acute traumatic "
                "condition -- policy allows bypass of 12-week conservative therapy for 'complete "
                "ligament rupture.' However: BMI 41.2 (above <40 threshold for elective surgery -- "
                "but is this 'elective' if acute traumatic?). HbA1c not obtained (no DM history). "
                "No cardiac clearance (age 33, no cardiac history -- unclear if needed). Tobacco: "
                "social smoker, 2-3 cigarettes/week -- unclear if this meets cessation requirement. "
                "Board-certified orthopedic sports medicine surgeon."
            ),
        },
        "expected_decision": "EDGE_CASE",
    },
    # TC-20: Aetna Cardiac Cath -- abnormal stress test but minimal symptoms
    {
        "request": {
            "patient_mrn": "MRN-20020",
            "procedure_code": "CARDIAC_CATH",
            "diagnosis_code": "I25.10",
            "provider_npi": "2023456789",
            "payer": "Aetna",
            "urgency": "Routine",
        },
        "record": {
            "document_type": "Progress Note",
            "key_findings": (
                "63F referred by PCP for cardiac evaluation. Nuclear stress test (SPECT): small "
                "fixed perfusion defect in inferior wall (8% of myocardium -- below the 10% "
                "reversible defect threshold, and this is fixed not reversible, suggesting old "
                "scar vs. artifact). Patient reports 'occasional mild shortness of breath with "
                "heavy exertion' but denies chest pain, denies limitation in daily activities, "
                "exercises on treadmill 30 min 3x/week without issue. Risk factors: HTN (controlled, "
                "on losartan), hyperlipidemia (LDL 145, on rosuvastatin 20mg) -- 2 risk factors "
                "met. ECG: normal sinus, no ST changes (within 7 days). Echo: EF 58%, trace MR, "
                "no WMA (within 90 days). Cardiologist notes: 'stress test technically abnormal "
                "but likely artifact vs. old infarct; clinical significance uncertain. Recommending "
                "cath for definitive evaluation.' No contraindications. Meds list provided. "
                "Question: is a fixed (not reversible) small defect below threshold sufficient "
                "to meet the abnormal non-invasive test criterion? Are symptoms sufficient when "
                "patient denies functional limitation? ICD-10: I25.10 (CAD, unspecified)."
            ),
        },
        "expected_decision": "EDGE_CASE",
    },
]


def seed_policies():
    """Insert 5 payer policies into clinical_policies table."""
    conn = get_conn()
    try:
        # Clear existing policies to avoid duplicates on re-seed
        conn.execute("DELETE FROM clinical_policies")
        for p in POLICIES:
            conn.execute(
                """
                INSERT INTO clinical_policies
                    (payer, procedure_code, policy_text, criteria_summary, auto_approve_eligible)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    p["payer"],
                    p["procedure_code"],
                    p["policy_text"],
                    p["criteria_summary"],
                    p["auto_approve_eligible"],
                ),
            )
        conn.commit()
        print(f"  Inserted {len(POLICIES)} payer policies.")
    finally:
        conn.close()


def seed_test_cases():
    """Insert 20 synthetic patient test cases (pa_requests + medical_records)."""
    conn = get_conn()
    try:
        for i, tc in enumerate(TEST_CASES, 1):
            req = tc["request"]
            rec = tc["record"]
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO pa_requests
                    (patient_mrn, procedure_code, diagnosis_code, provider_npi, payer, urgency)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    req["patient_mrn"],
                    req["procedure_code"],
                    req["diagnosis_code"],
                    req["provider_npi"],
                    req["payer"],
                    req["urgency"],
                ),
            )
            request_id = cur.lastrowid
            conn.execute(
                """
                INSERT INTO medical_records
                    (request_id, document_type, extracted_text, key_findings)
                VALUES (?, ?, ?, ?)
                """,
                (request_id, rec["document_type"], "", rec["key_findings"]),
            )
            print(f"  TC-{i}: {req['payer']} / {req['procedure_code']} / "
                  f"{req['patient_mrn']} -> expected {tc['expected_decision']}")
        conn.commit()
        print(f"  Inserted {len(TEST_CASES)} test cases.")
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    seed_policies()
    seed_test_cases()
    print("\nDone -- DB initialized, 5 policies + 20 test cases seeded.")
