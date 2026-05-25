import yaml
from presidio_analyzer import PatternRecognizer, Pattern


def load_regex_recognizers(config_path: str):
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    recognizers = []

    for item in config.get("patterns", []):
        pattern = Pattern(
            name=item["name"],
            regex=item["regex"],
            score=float(item.get("score", 0.8))
        )

        recognizer = PatternRecognizer(
            supported_entity=item["entity"],
            patterns=[pattern],
            supported_language="fr",
            context=item.get("context", [])
        )

        recognizers.append(recognizer)

    return recognizers
