# Clinical De-identifier for Australian Healthcare

A robust clinical document de-identification tool built on Microsoft Presidio with custom recognizers for Australian healthcare identifiers.

## Features

- **Presidio core**: Battle-tested PII detection framework
- **Stanza NLP**: Enhanced named entity recognition (better than spaCy for names in clinical text)
- **Australian healthcare recognizers**:
  - Medicare numbers
  - IHI/HPI-I/HPI-O (Australian Healthcare Identifiers)
  - DVA numbers
  - Australian phone formats (mobile, landline, international)
  - Australian addresses and postcodes
  - Medical record numbers (MRN/UR)
  - Insurance member numbers
- **Multiple replacement strategies**: tags, redaction, masking, hashing
- **Batch processing** with progress bars
- **CLI tool** for file processing

## Installation

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download Stanza models (happens automatically on first run, or manually):
python -c "import stanza; stanza.download('en', processors='tokenize,ner')"

# Optional: Download spaCy model as fallback
python -m spacy download en_core_web_lg
```

## Quick Start

### Python API

```python
from deidentifier import ClinicalDeidentifier, deidentify_text

# Quick one-liner
anonymized = deidentify_text("Patient John Smith, DOB 15/03/1980")
print(anonymized)
# Output: Patient [PERSON], DOB [DATE_TIME]

# Full control
deidentifier = ClinicalDeidentifier(use_stanza=True)
result = deidentifier.deidentify(clinical_note, replacement_strategy="type_tag")

print(result.anonymized_text)
print(result.entities_found)  # List of detected entities with positions
```

### DataFrame Processing

```python
from deidentifier import deidentify_dataframe
import pandas as pd

df = pd.read_csv("casenotes.csv")
deidentify_dataframe(df, text_column="notes", output_column="anonymized_notes")
df.to_csv("casenotes_anonymized.csv", index=False)
```

### Command Line

```bash
# De-identify a text file
python deidentifier.py casenote.txt -o casenote_anonymized.txt

# De-identify a CSV file
python deidentifier.py casenotes.csv -c notes_column -s redact

# Use spaCy instead of Stanza (faster but less accurate)
python deidentifier.py casenotes.csv --no-stanza
```

## Replacement Strategies

| Strategy | Example Output | Use Case |
|----------|---------------|----------|
| `type_tag` | `[PERSON]`, `[DATE_TIME]` | Research, debugging |
| `redact` | `[REDACTED]` | Simple anonymization |
| `mask` | `************` | Preserves length |
| `hash` | `a1b2c3d4...` | Pseudonymization |

## Supported Entity Types

### Built-in (Presidio)
- `PERSON` - Names
- `EMAIL_ADDRESS`
- `PHONE_NUMBER`
- `DATE_TIME`
- `LOCATION`
- `CREDIT_CARD`
- `URL`
- `IP_ADDRESS`

### Australian Healthcare (Custom)
- `AU_MEDICARE` - Medicare card numbers
- `AU_HEALTH_IDENTIFIER` - IHI, HPI-I, HPI-O
- `AU_DVA_NUMBER` - Veterans Affairs numbers
- `AU_ADDRESS` - Australian street addresses
- `AU_POSTCODE` - 4-digit postcodes (context-aware)
- `MEDICAL_RECORD_NUMBER` - MRN/UR numbers
- `INSURANCE_NUMBER` - Private health insurance IDs

## Customization

### Add Custom Recognizers

```python
from presidio_analyzer import PatternRecognizer, Pattern

class MyRecognizer(PatternRecognizer):
    def __init__(self):
        patterns = [
            Pattern(name="my_pattern", regex=r"\bMY\d{6}\b", score=0.9)
        ]
        super().__init__(
            supported_entity="MY_ENTITY",
            patterns=patterns,
            context=["my keyword"],  # Boosts score when these words are nearby
        )

# Add to existing deidentifier
deidentifier = ClinicalDeidentifier()
deidentifier.analyzer.registry.add_recognizer(MyRecognizer())
```

### Adjust Confidence Threshold

```python
# Lower threshold = more aggressive detection (more false positives)
deidentifier = ClinicalDeidentifier(score_threshold=0.3)

# Higher threshold = more conservative (may miss some PII)
deidentifier = ClinicalDeidentifier(score_threshold=0.7)
```

## Performance Notes

- **Stanza**: Better for names in clinical text, ~2-3x slower than spaCy
- **spaCy**: Good fallback, faster, may miss some names
- **First run**: Downloads ~500MB of language models
- **Batch processing**: Initializes once, processes many documents efficiently

## Testing

```bash
python test_deidentifier.py
```

## Architecture

```
Clinical Text
     │
     ▼
┌─────────────────────────────────────┐
│     Presidio AnalyzerEngine         │
│  ┌────────────────────────────────┐ │
│  │   Stanza NLP Engine            │ │
│  │   (Named Entity Recognition)   │ │
│  └────────────────────────────────┘ │
│  ┌────────────────────────────────┐ │
│  │   Built-in Recognizers         │ │
│  │   (Email, Phone, Date, etc.)   │ │
│  └────────────────────────────────┘ │
│  ┌────────────────────────────────┐ │
│  │   Custom AU Healthcare         │ │
│  │   Recognizers (Medicare, etc.) │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────┐
│     Presidio AnonymizerEngine       │
│   (Applies replacement strategy)    │
└─────────────────────────────────────┘
     │
     ▼
De-identified Text
```

## License

For use in SA Health / CALHN clinical AI applications.
