from faker import Faker


class FakerService:
    def __init__(self, locale: str = "fr_FR"):
        self.fake = Faker(locale)

    def replacement_for(self, entity_type: str) -> str:
        if entity_type in ["PERSON"]:
            return self.fake.name()
        if entity_type in ["ORGANIZATION"]:
            return self.fake.company()
        if entity_type in ["LOCATION", "ADDRESS"]:
            return self.fake.address().replace("\n", ", ")
        if entity_type in ["EMAIL_ADDRESS"]:
            return self.fake.email()
        if entity_type in ["PHONE_NUMBER", "PHONE_FR"]:
            return self.fake.phone_number()
        if entity_type in ["IBAN_CODE", "IBAN_FR"]:
            return self.fake.iban()

        return f"<{entity_type}>"
