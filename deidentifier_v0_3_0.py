"""
Clinical De-identification Tool for Australian Healthcare
=========================================================
Uses Microsoft Presidio with custom Australian healthcare recognizers
and Stanza NLP for enhanced entity recognition.

Author: Built for SA Health / CALHN clinical AI applications
"""

__version__ = "0.3.0"

import re
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern, RecognizerResult
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig


# =============================================================================
# CUSTOM AUSTRALIAN HEALTHCARE RECOGNIZERS
# =============================================================================

class AustralianMedicareRecognizer(PatternRecognizer):
    """Recognizes Australian Medicare numbers (10-11 digits with specific format)."""
    
    def __init__(self):
        patterns = [
            Pattern(
                name="medicare_full",
                regex=r"\b\d{4}\s?\d{5}\s?\d{1,2}\b",
                score=0.9
            ),
            Pattern(
                name="medicare_compact",
                regex=r"\b\d{10,11}\b",
                score=0.5  # Lower score, needs context
            ),
        ]
        super().__init__(
            supported_entity="AU_MEDICARE",
            patterns=patterns,
            context=["medicare", "medicare number", "medicare no", "medicare card"],
            name="Australian Medicare Recognizer"
        )


class AustralianPhoneRecognizer(PatternRecognizer):
    """Recognizes Australian phone numbers in various formats."""
    
    def __init__(self):
        patterns = [
            # Mobile: 04XX XXX XXX or 04XXXXXXXX
            Pattern(name="au_mobile_spaced", regex=r"\b04\d{2}\s?\d{3}\s?\d{3}\b", score=0.85),
            Pattern(name="au_mobile_compact", regex=r"\b04\d{8}\b", score=0.85),
            # International mobile: +61 4XX XXX XXX
            Pattern(name="au_mobile_intl", regex=r"\+61\s?4\d{2}\s?\d{3}\s?\d{3}\b", score=0.95),
            Pattern(name="au_mobile_intl2", regex=r"\+61\s?4\s?\d{4}\s?\d{4}\b", score=0.95),
            # Landline: (0X) XXXX XXXX or 0X XXXX XXXX
            Pattern(name="au_landline_brackets", regex=r"\(0[2-9]\)\s?\d{4}\s?\d{4}\b", score=0.85),
            Pattern(name="au_landline_spaced", regex=r"\b0[2-9]\s?\d{4}\s?\d{4}\b", score=0.8),
            # US format (for completeness)
            Pattern(name="us_phone", regex=r"\(\d{3}\)\s?\d{3}[-\s]?\d{4}\b", score=0.85),
        ]
        super().__init__(
            supported_entity="PHONE_NUMBER",
            patterns=patterns,
            name="Australian Phone Recognizer"
        )


class AustralianAddressRecognizer(PatternRecognizer):
    """Recognizes Australian addresses."""
    
    def __init__(self):
        # Australian states/territories
        states = r"(?:NSW|VIC|QLD|SA|WA|TAS|NT|ACT|New South Wales|Victoria|Queensland|South Australia|Western Australia|Tasmania|Northern Territory)"
        
        # Street suffixes - must appear at word boundary, full words preferred
        street_suffix = r"(?:Street|Road|Avenue|Drive|Court|Place|Lane|Crescent|Boulevard|Highway|Parade|Terrace|Way)\b"
        # Short suffixes only with context (more likely to be real addresses)
        street_suffix_short = r"(?:St|Rd|Ave|Dr|Ct|Pl|Ln|Cres|Blvd|Hwy|Pde|Tce)\b"
        
        patterns = [
            # Full address with postcode: 123 Smith Street, Melbourne VIC 3000
            Pattern(
                name="au_address_full",
                regex=rf"\d{{1,4}}\s+[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,3}}\s+{street_suffix}\s*,\s*[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,2}}\s*,?\s*{states}\s+\d{{4}}",
                score=0.95
            ),
            # Full address with short suffix: 18 Wattle St, Norwood SA 5067
            Pattern(
                name="au_address_full_short",
                regex=rf"\d{{1,4}}\s+[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,3}}\s+{street_suffix_short}\s*,\s*[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,2}}\s*,?\s*{states}\s+\d{{4}}",
                score=0.95
            ),
            # Street address with suburb: 123 Smith Street, Melbourne
            Pattern(
                name="au_street_suburb",
                regex=rf"\d{{1,4}}\s+[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,3}}\s+{street_suffix}\s*,\s*[A-Z][a-z]+",
                score=0.85
            ),
            # Simple street address with full suffix: 123 Smith Street
            Pattern(
                name="au_street_simple",
                regex=rf"\d{{1,4}}\s+[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,3}}\s+{street_suffix}",
                score=0.7
            ),
            # Simple street with short suffix (lower confidence): 18 Wattle St
            Pattern(
                name="au_street_short",
                regex=rf"\d{{1,4}}\s+[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,3}}\s+{street_suffix_short}",
                score=0.5
            ),
            # Unit/apartment addresses: Unit 4, 56 Collins Street
            Pattern(
                name="au_unit_address",
                regex=rf"(?:Unit|Apt|Apartment|Suite|Level)\s+\d{{1,4}}\s*[,/]\s*\d{{1,4}}\s+[A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){{0,3}}\s+{street_suffix}",
                score=0.9
            ),
        ]
        super().__init__(
            supported_entity="AU_ADDRESS",
            patterns=patterns,
            context=["address", "residence", "lives at", "residing at", "located at"],
            name="Australian Address Recognizer"
        )


class AustralianPostcodeRecognizer(PatternRecognizer):
    """Recognizes Australian postcodes (4 digits, context-aware)."""
    
    def __init__(self):
        patterns = [
            Pattern(
                name="au_postcode",
                regex=r"\b[0-9]{4}\b",
                score=0.3  # Low base score - needs context
            ),
        ]
        super().__init__(
            supported_entity="AU_POSTCODE",
            patterns=patterns,
            context=["postcode", "post code", "zip", "SA", "NSW", "VIC", "QLD", "WA", "TAS", "NT", "ACT"],
            name="Australian Postcode Recognizer"
        )


class MedicalRecordNumberRecognizer(PatternRecognizer):
    """Recognizes medical record numbers (MRN/UR numbers)."""
    
    def __init__(self):
        patterns = [
            # Alphanumeric MRNs (high confidence)
            Pattern(name="mrn_alphanumeric", regex=r"\b[A-Z]{1,3}\d{6,9}\b", score=0.85),
            # Numeric MRNs - various lengths (need context)
            Pattern(name="mrn_6digit", regex=r"\b\d{6}\b", score=0.3),
            Pattern(name="mrn_7digit", regex=r"\b\d{7}\b", score=0.35),
            Pattern(name="mrn_8digit", regex=r"\b\d{8}\b", score=0.35),
            Pattern(name="mrn_9digit", regex=r"\b\d{9}\b", score=0.35),
        ]
        super().__init__(
            supported_entity="MEDICAL_RECORD_NUMBER",
            patterns=patterns,
            context=["mrn", "ur", "urn", "medical record", "unit record", "patient id", 
                    "patient number", "hospital number", "record number", "chart number",
                    "medical record number", "record no", "patient no"],
            name="Medical Record Number Recognizer"
        )


class AustralianHealthIdentifierRecognizer(PatternRecognizer):
    """Recognizes Australian Healthcare Identifiers (IHI, HPI-I, HPI-O)."""
    
    def __init__(self):
        patterns = [
            # IHI: 16 digits starting with 800360 (with optional spaces)
            Pattern(name="ihi_spaced", regex=r"\b8003\s?60\d{2}\s?\d{4}\s?\d{4}\b", score=0.95),
            Pattern(name="ihi_compact", regex=r"\b800360\d{10}\b", score=0.95),
            # HPI-I: 16 digits starting with 800361 (with optional spaces)
            Pattern(name="hpi_i_spaced", regex=r"\b8003\s?61\d{2}\s?\d{4}\s?\d{4}\b", score=0.95),
            Pattern(name="hpi_i_compact", regex=r"\b800361\d{10}\b", score=0.95),
            # HPI-O: 16 digits starting with 800362 (with optional spaces)
            Pattern(name="hpi_o_spaced", regex=r"\b8003\s?62\d{2}\s?\d{4}\s?\d{4}\b", score=0.95),
            Pattern(name="hpi_o_compact", regex=r"\b800362\d{10}\b", score=0.95),
        ]
        super().__init__(
            supported_entity="AU_HEALTH_IDENTIFIER",
            patterns=patterns,
            context=["ihi", "hpi", "healthcare identifier", "health identifier"],
            name="Australian Health Identifier Recognizer"
        )


class ClinicalDateRecognizer(PatternRecognizer):
    """Recognizes dates in clinical documents (various formats)."""
    
    def __init__(self):
        months = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        
        patterns = [
            # DD/MM/YYYY or DD-MM-YYYY
            Pattern(name="date_dmy_slash", regex=r"\b\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}\b", score=0.85),
            # DD Month YYYY
            Pattern(name="date_dmy_text", regex=rf"\b\d{{1,2}}\s+{months}\s+\d{{2,4}}\b", score=0.9),
            # Month DD, YYYY
            Pattern(name="date_mdy_text", regex=rf"\b{months}\s+\d{{1,2}},?\s+\d{{2,4}}\b", score=0.9),
            # YYYY-MM-DD (ISO format)
            Pattern(name="date_iso", regex=r"\b\d{4}-\d{2}-\d{2}\b", score=0.85),
        ]
        super().__init__(
            supported_entity="DATE_TIME",
            patterns=patterns,
            name="Clinical Date Recognizer"
        )


class DVANumberRecognizer(PatternRecognizer):
    """Recognizes Australian DVA (Department of Veterans Affairs) numbers."""
    
    def __init__(self):
        patterns = [
            # DVA file number format: State letter + up to 8 alphanumeric
            Pattern(name="dva_number", regex=r"\b[NQSTVW][A-Z]?\s?\d{6,8}[A-Z]?\b", score=0.8),
        ]
        super().__init__(
            supported_entity="AU_DVA_NUMBER",
            patterns=patterns,
            context=["dva", "veteran", "veterans affairs", "gold card", "white card"],
            name="DVA Number Recognizer"
        )


class SSNRecognizer(PatternRecognizer):
    """Recognizes US Social Security Numbers."""
    
    def __init__(self):
        patterns = [
            # Standard SSN format: XXX-XX-XXXX
            Pattern(name="ssn_dashes", regex=r"\b\d{3}-\d{2}-\d{4}\b", score=0.85),
            # SSN with spaces: XXX XX XXXX
            Pattern(name="ssn_spaces", regex=r"\b\d{3}\s\d{2}\s\d{4}\b", score=0.85),
            # SSN no separators (needs context)
            Pattern(name="ssn_compact", regex=r"\b\d{9}\b", score=0.3),
        ]
        super().__init__(
            supported_entity="US_SSN",
            patterns=patterns,
            context=["ssn", "social security", "social security number", "ss#", "ss #"],
            name="SSN Recognizer"
        )


class ProviderNumberRecognizer(PatternRecognizer):
    """Recognizes Australian Medicare Provider Numbers."""
    
    def __init__(self):
        patterns = [
            # Provider number format: 6 digits + 1-2 letters (e.g., 456789A, 456789AB)
            Pattern(name="provider_num", regex=r"\b\d{6}[A-Z]{1,2}\b", score=0.7),
        ]
        super().__init__(
            supported_entity="AU_PROVIDER_NUMBER",
            patterns=patterns,
            context=["provider", "provider no", "provider number", "prescriber", "prescriber no"],
            name="Provider Number Recognizer"
        )


class InsuranceNumberRecognizer(PatternRecognizer):
    """Recognizes private health insurance member numbers."""
    
    def __init__(self):
        patterns = [
            Pattern(name="insurance_id", regex=r"\b\d{8,12}\b", score=0.3),
        ]
        super().__init__(
            supported_entity="INSURANCE_NUMBER",
            patterns=patterns,
            context=["member", "membership", "insurance", "policy", "medibank", "bupa", 
                    "hcf", "nib", "ahm", "health fund", "private health"],
            name="Insurance Number Recognizer"
        )


# =============================================================================
# MAIN DE-IDENTIFIER CLASS
# =============================================================================

@dataclass
class DeidentificationResult:
    """Result of de-identification operation."""
    original_text: str
    anonymized_text: str
    entities_found: List[Dict[str, Any]]
    

class ClinicalDeidentifier:
    """
    Clinical document de-identifier for Australian healthcare.
    
    Combines Presidio's built-in recognizers with custom Australian
    healthcare recognizers and uses Stanza for enhanced NER.
    """
    
    def __init__(
        self,
        use_stanza: bool = True,
        language: str = "en",
        score_threshold: float = 0.5
    ):
        """
        Initialize the de-identifier.
        
        Args:
            use_stanza: Whether to use Stanza NLP engine (better NER, slower)
            language: Language code
            score_threshold: Minimum confidence score for entity detection
        """
        self.score_threshold = score_threshold
        self.language = language
        
        # Configure NLP engine
        if use_stanza:
            try:
                self._setup_stanza()
                nlp_config = {
                    "nlp_engine_name": "stanza",
                    "models": [{"lang_code": language, "model_name": language}]
                }
            except Exception as e:
                print(f"Stanza setup failed ({e}), falling back to spaCy")
                use_stanza = False
        
        if not use_stanza:
            nlp_config = {
                "nlp_engine_name": "spacy",
                "models": [{"lang_code": language, "model_name": "en_core_web_lg"}]
            }
        
        # Create NLP engine
        provider = NlpEngineProvider(nlp_configuration=nlp_config)
        nlp_engine = provider.create_engine()
        
        # Initialize analyzer with custom recognizers
        self.analyzer = AnalyzerEngine(nlp_engine=nlp_engine)
        self._add_custom_recognizers()
        
        # Initialize anonymizer
        self.anonymizer = AnonymizerEngine()
        
        # Define entity types to detect
        self.entities_to_detect = [
            # Built-in Presidio entities
            "PERSON",
            "EMAIL_ADDRESS", 
            "PHONE_NUMBER",
            "DATE_TIME",
            "LOCATION",
            "CREDIT_CARD",
            "IBAN_CODE",
            "IP_ADDRESS",
            "URL",
            # US identifiers (keep for completeness)
            "US_SSN",
            # Custom Australian entities
            "AU_MEDICARE",
            "AU_ADDRESS",
            "AU_POSTCODE",
            "AU_HEALTH_IDENTIFIER",
            "AU_DVA_NUMBER",
            "AU_PROVIDER_NUMBER",
            "MEDICAL_RECORD_NUMBER",
            "INSURANCE_NUMBER",
        ]
    
    def _setup_stanza(self):
        """Download and configure Stanza models."""
        import stanza
        stanza.download(self.language, processors='tokenize,ner', verbose=False)
    
    def _add_custom_recognizers(self):
        """Add Australian healthcare recognizers to the analyzer."""
        custom_recognizers = [
            AustralianMedicareRecognizer(),
            AustralianPhoneRecognizer(),
            AustralianAddressRecognizer(),
            AustralianPostcodeRecognizer(),
            MedicalRecordNumberRecognizer(),
            AustralianHealthIdentifierRecognizer(),
            ClinicalDateRecognizer(),
            DVANumberRecognizer(),
            SSNRecognizer(),
            ProviderNumberRecognizer(),
            InsuranceNumberRecognizer(),
        ]
        
        for recognizer in custom_recognizers:
            self.analyzer.registry.add_recognizer(recognizer)
    
    def analyze(self, text: str) -> List[RecognizerResult]:
        """
        Analyze text to find PII entities.
        
        Args:
            text: Clinical text to analyze
            
        Returns:
            List of detected entities with positions and scores
        """
        results = self.analyzer.analyze(
            text=text,
            entities=self.entities_to_detect,
            language=self.language,
            score_threshold=self.score_threshold
        )
        return results
    
    def deidentify(
        self,
        text: str,
        replacement_strategy: str = "type_tag",
        custom_operators: Optional[Dict[str, OperatorConfig]] = None
    ) -> DeidentificationResult:
        """
        De-identify clinical text.
        
        Args:
            text: Clinical text to de-identify
            replacement_strategy: One of:
                - "type_tag": Replace with [ENTITY_TYPE] tags
                - "redact": Replace with [REDACTED]
                - "mask": Replace with asterisks
                - "hash": Replace with hash values
            custom_operators: Custom Presidio operators per entity type
            
        Returns:
            DeidentificationResult with original, anonymized text and entities found
        """
        # Analyze text
        analyzer_results = self.analyze(text)
        
        # Configure replacement operators
        if custom_operators is None:
            custom_operators = self._get_default_operators(replacement_strategy)
        
        # Anonymize
        anonymized_result = self.anonymizer.anonymize(
            text=text,
            analyzer_results=analyzer_results,
            operators=custom_operators
        )
        
        # Build entity list for reporting
        entities_found = [
            {
                "entity_type": result.entity_type,
                "text": text[result.start:result.end],
                "start": result.start,
                "end": result.end,
                "score": result.score
            }
            for result in analyzer_results
        ]
        
        return DeidentificationResult(
            original_text=text,
            anonymized_text=anonymized_result.text,
            entities_found=entities_found
        )
    
    def _get_default_operators(self, strategy: str) -> Dict[str, OperatorConfig]:
        """Get default operators based on replacement strategy."""
        
        if strategy == "type_tag":
            # Use entity type as replacement tag
            return {"DEFAULT": OperatorConfig("replace", {"new_value": "[REDACTED]"})} | {
                entity: OperatorConfig("replace", {"new_value": f"[{entity}]"})
                for entity in self.entities_to_detect
            }
        
        elif strategy == "redact":
            return {"DEFAULT": OperatorConfig("replace", {"new_value": "[REDACTED]"})}
        
        elif strategy == "mask":
            return {"DEFAULT": OperatorConfig("mask", {
                "chars_to_mask": 100,
                "masking_char": "*",
                "from_end": False
            })}
        
        elif strategy == "hash":
            return {"DEFAULT": OperatorConfig("hash", {"hash_type": "sha256"})}
        
        else:
            raise ValueError(f"Unknown replacement strategy: {strategy}")
    
    def deidentify_batch(
        self,
        texts: List[str],
        replacement_strategy: str = "type_tag",
        show_progress: bool = True
    ) -> List[DeidentificationResult]:
        """
        De-identify multiple clinical texts.
        
        Args:
            texts: List of clinical texts
            replacement_strategy: Replacement strategy to use
            show_progress: Whether to show progress bar
            
        Returns:
            List of DeidentificationResult objects
        """
        if show_progress:
            from tqdm import tqdm
            iterator = tqdm(texts, desc="De-identifying")
        else:
            iterator = texts
        
        return [
            self.deidentify(text, replacement_strategy)
            for text in iterator
        ]


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def deidentify_text(
    text: str,
    strategy: str = "type_tag",
    use_stanza: bool = True
) -> str:
    """
    Quick function to de-identify a single text.
    
    Args:
        text: Clinical text to de-identify
        strategy: Replacement strategy
        use_stanza: Whether to use Stanza NLP
        
    Returns:
        De-identified text
    """
    deidentifier = ClinicalDeidentifier(use_stanza=use_stanza)
    result = deidentifier.deidentify(text, strategy)
    return result.anonymized_text


def deidentify_dataframe(
    df,
    text_column: str,
    output_column: str = "anonymized_text",
    strategy: str = "type_tag",
    use_stanza: bool = True
) -> None:
    """
    De-identify a pandas DataFrame column in place.
    
    Args:
        df: pandas DataFrame
        text_column: Name of column containing text to de-identify
        output_column: Name of column to store results
        strategy: Replacement strategy
        use_stanza: Whether to use Stanza NLP
    """
    deidentifier = ClinicalDeidentifier(use_stanza=use_stanza)
    
    from tqdm import tqdm
    tqdm.pandas(desc="De-identifying")
    
    df[output_column] = df[text_column].progress_apply(
        lambda x: deidentifier.deidentify(x, strategy).anonymized_text
    )


# =============================================================================
# CLI INTERFACE
# =============================================================================

if __name__ == "__main__":
    import argparse
    import sys
    
    parser = argparse.ArgumentParser(
        description=f"Clinical De-identifier v{__version__} - De-identify clinical documents"
    )
    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"Clinical De-identifier v{__version__}"
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Input file path (txt or csv)"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file path (default: input_deidentified.ext)"
    )
    parser.add_argument(
        "-s", "--strategy",
        choices=["type_tag", "redact", "mask", "hash"],
        default="type_tag",
        help="Replacement strategy (default: type_tag)"
    )
    parser.add_argument(
        "-c", "--column",
        default="notes",
        help="Column name for CSV files (default: notes)"
    )
    parser.add_argument(
        "--no-stanza",
        action="store_true",
        help="Use spaCy instead of Stanza"
    )
    
    args = parser.parse_args()
    
    # If no input file, just print version and exit
    if args.input is None:
        print(f"Clinical De-identifier v{__version__}")
        print("Use --help for usage information")
        sys.exit(0)
    
    print(f"Clinical De-identifier v{__version__}")
    print("=" * 40)
    
    # Determine output path
    if args.output is None:
        base, ext = args.input.rsplit(".", 1)
        args.output = f"{base}_deidentified.{ext}"
    
    # Process based on file type
    if args.input.endswith(".csv"):
        import pandas as pd
        df = pd.read_csv(args.input)
        deidentify_dataframe(
            df, 
            args.column, 
            strategy=args.strategy,
            use_stanza=not args.no_stanza
        )
        df.to_csv(args.output, index=False)
        print(f"Saved to {args.output}")
    else:
        with open(args.input, "r") as f:
            text = f.read()
        
        result = deidentify_text(
            text, 
            strategy=args.strategy,
            use_stanza=not args.no_stanza
        )
        
        with open(args.output, "w") as f:
            f.write(result)
        print(f"Saved to {args.output}")
