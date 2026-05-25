from presidio_analyzer import PatternRecognizer, Pattern

patterns = [
    Pattern(
        name="iban_fr",
        regex=r"FR\d{2}\s?\d{4}\s?\d{4}\s?\d{10}\s?\d{2}",
        score=0.95
    )
]

iban_recognizer = PatternRecognizer(
    supported_entity="IBAN_FR",
    patterns=patterns,
    supported_language="fr",
    context=["iban", "rib", "compte"]
)
