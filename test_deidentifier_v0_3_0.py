"""
Test the Clinical De-identifier with sample casenotes.
Version: 0.3.0
"""

from deidentifier_v0_3_0 import ClinicalDeidentifier, deidentify_text, __version__
import pandas as pd

# Your synthetic casenote
synthetic_casenote = """
Patient Name: John Doe
Date of Birth: 12/08/1980
Address: 123 Elm Street, Springfield, IL 62704
Phone Number: (555) 123-4567, +61 4 1234 5678
Email: john.doe@example.com
Medical Record Number: 123456789
Insurance ID: 987654321
Date of Admission: 01/05/2023
Date of Discharge: 01/10/2023
Social Security Number: 123-45-6789

Chief Complaint:
Patient presents with severe chest pain radiating to the left arm, onset 2 hours ago.

History of Present Illness:
John Doe is a 42-year-old male with a history of hypertension and diabetes. He reports sudden onset of chest pain while at home. He took two aspirin tablets without relief. Pain is described as crushing and constant, radiating to his left arm and jaw. No recent changes in medication.

Medications:
- Metformin 500mg twice daily
- Lisinopril 20mg once daily
- Aspirin 81mg once daily

Physical Examination:
- Vital Signs: BP 160/100 mmHg, HR 95 bpm, RR 20 breaths/min, Temp 98.6°F
- General: Alert and oriented, in mild distress
- Cardiovascular: S1 S2, no murmurs, gallops, or rubs
- Respiratory: Clear to auscultation bilaterally
- Abdomen: Soft, non-tender, no organomegaly
- Extremities: No edema, pulses 2+ bilaterally

Assessment and Plan:
1. Acute coronary syndrome: Admit to telemetry, start heparin infusion, obtain cardiac enzymes and ECG.
2. Hypertension: Continue current medications, monitor BP closely.
3. Diabetes: Continue current medications, monitor blood glucose levels.

Follow-Up:
Patient to be seen by cardiology for further evaluation and management.
"""

# Australian-specific test case
australian_casenote = """
Patient: Jane Smith
DOB: 15/03/1975
Medicare Number: 2123 45670 1
IHI: 8003601234567890
Address: Unit 4, 56 Collins Street, Melbourne VIC 3000
Phone: 0412 345 678
Email: jane.smith@email.com.au
UR Number: MRN7654321

Presenting Complaint:
Mrs Smith presents to Royal Adelaide Hospital ED with a 3-day history of worsening abdominal pain.

History:
Jane Smith is a 48-year-old female referred by Dr Michael Brown from Adelaide Medical Centre. 
She has private health insurance with Medibank (Member ID: 12345678901).

Social History:
Lives at home with husband at the above address. Works as a teacher at Springfield Primary School.
Emergency contact: John Smith (husband) - 0423 456 789

Plan:
- Admit under Dr Sarah Jones
- CT abdomen
- Surgical review
- DVA card on file: SA123456
"""

def main():
    print("=" * 80)
    print(f"CLINICAL DE-IDENTIFIER TEST - v{__version__}")
    print("=" * 80)
    
    # Initialize de-identifier (will try Stanza first, fall back to spaCy)
    print("\nInitializing de-identifier...")
    deidentifier = ClinicalDeidentifier(use_stanza=True)
    
    # Test 1: Original synthetic casenote
    print("\n" + "=" * 80)
    print("TEST 1: US-style Casenote")
    print("=" * 80)
    
    result = deidentifier.deidentify(synthetic_casenote, replacement_strategy="type_tag")
    
    print("\n--- ENTITIES FOUND ---")
    for entity in result.entities_found:
        print(f"  {entity['entity_type']:25} | {entity['text']:30} | score: {entity['score']:.2f}")
    
    print("\n--- ANONYMIZED TEXT ---")
    print(result.anonymized_text)
    
    # Test 2: Australian casenote
    print("\n" + "=" * 80)
    print("TEST 2: Australian Casenote")
    print("=" * 80)
    
    result_au = deidentifier.deidentify(australian_casenote, replacement_strategy="type_tag")
    
    print("\n--- ENTITIES FOUND ---")
    for entity in result_au.entities_found:
        print(f"  {entity['entity_type']:25} | {entity['text']:30} | score: {entity['score']:.2f}")
    
    print("\n--- ANONYMIZED TEXT ---")
    print(result_au.anonymized_text)
    
    # Test 3: Different replacement strategies
    print("\n" + "=" * 80)
    print("TEST 3: Replacement Strategies Comparison")
    print("=" * 80)
    
    sample = "Patient John Smith (DOB 15/03/1980) called from 0412 345 678."
    
    for strategy in ["type_tag", "redact", "mask", "hash"]:
        result = deidentifier.deidentify(sample, replacement_strategy=strategy)
        print(f"\n{strategy.upper()}:")
        print(f"  {result.anonymized_text}")
    
    # Test 4: DataFrame processing
    print("\n" + "=" * 80)
    print("TEST 4: DataFrame Batch Processing")
    print("=" * 80)
    
    df = pd.DataFrame({
        'notes': [
            "John Smith, DOB 01/01/1990, phone 0412345678",
            "Mary Jones presented with chest pain. Contact: mary@email.com",
            "Mr. Robert Brown, Medicare 1234567890, lives at 123 Main St"
        ]
    })
    
    print("\nOriginal DataFrame:")
    print(df)
    
    # Process without progress bar for cleaner output
    df['anonymized'] = df['notes'].apply(
        lambda x: deidentifier.deidentify(x, "type_tag").anonymized_text
    )
    
    print("\nAnonymized DataFrame:")
    print(df[['notes', 'anonymized']])
    
    print("\n" + "=" * 80)
    print("TESTS COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
