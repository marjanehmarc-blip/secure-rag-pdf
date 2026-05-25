from gliner import GLiNER
from presidio_analyzer import RecognizerResult


class GlinerService:
    def __init__(self, model_name: str, labels: dict, threshold: float):
        self.model = GLiNER.from_pretrained(model_name)
        self.labels = labels
        self.threshold = threshold

    def analyze(self, text: str):
        label_values = list(self.labels.values())
        reverse_labels = {v: k for k, v in self.labels.items()}

        predictions = self.model.predict_entities(
            text,
            label_values,
            threshold=self.threshold
        )

        results = []

        for pred in predictions:
            entity_type = reverse_labels.get(pred["label"], pred["label"])

            results.append(
                RecognizerResult(
                    entity_type=entity_type,
                    start=pred["start"],
                    end=pred["end"],
                    score=float(pred["score"])
                )
            )

        return results
