from deidentifier import ClinicalDeidentifier

deidentifier = ClinicalDeidentifier(use_stanza=True)

text = """
SYNTHETIC CLINICAL CASENOTE (TEST DATA – NOT A REAL PATIENT)
 
Patient identifiers (intentionally included for anonymiser testing)
Patient name: Liam O'Connor
DOB: 14/02/1972
Sex: Male
Address: 18 Wattle Street, Norwood SA 5067
Phone: 0412 678 905
Email: liam.oconnor72@example.com
Medicare number: 2956 11234 1
IHI: 8003 6001 2345 6789
MRN / URN: RAH-00123987
Next of kin: Aoife O'Connor (wife) 0423 991 204
 
Encounter details
Facility: Royal Adelaide Hospital Emergency Department
Presentation date/time: 19/01/2026 21:45
Usual GP: Dr Priya Nair, Norwood Family Practice, Ph: (08) 8123 4455
Documenting clinician: Dr Sarah McKenzie (ED Registrar), Provider No. 456789A
 
Clinical note
Allergies: Penicillin (urticaria)
Past history: Hypertension; Hyperlipidaemia; GERD
Regular meds: Perindopril 5 mg daily; Atorvastatin 20 mg nocte; Omeprazole 20 mg daily
History of presenting complaint
Sudden central chest tightness while walking to car after dinner. Pain 7/10, radiated to left arm,
associated diaphoresis and nausea. Lasted ~25 minutes, improved with rest. Similar but milder episode 2
weeks ago not assessed.
Examination
BP 168/94, HR 92 sinus, RR 18, SpO2 98% RA, Temp 36.7. Looks uncomfortable. CVS: normal heart sounds, no
murmur. Chest clear. No calf tenderness or swelling.
Investigations
ECG 21:52: 1 mm ST depression V4–V6, T-wave inversion aVL. Troponin I 0h: 41 ng/L (ref <14). Repeat 3h:
96 ng/L. CXR: no acute abnormality. UEC: Cr 92, K 4.1. FBC unremarkable.
Assessment
NSTEMI (high risk features).
Plan / Management
Aspirin 300 mg chewed + ticagrelor 180 mg load. Heparin infusion commenced. GTN spray PRN. Admit under
Cardiology. Arrange urgent coronary angiography. Discussed risks/benefits and consented for angiogram.
Documented discussion with patient and wife (Aoife) at bedside.
 
NOTE: This document is entirely synthetic. All identifiers are fabricated for testing.
"""

result = deidentifier.deidentify(text)

print("=== ENTITIES FOUND ===")
for e in sorted(result.entities_found, key=lambda x: x['start']):
    print(f"{e['entity_type']:25} | {e['text'][:40]:40} | score: {e['score']:.2f}")

print("\n=== ANONYMIZED ===")
print(result.anonymized_text)
