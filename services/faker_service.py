from faker import Faker


class FakerService:
    def __init__(self, enabled: bool = False, locale: str = "fr_FR"):
        self.enabled = enabled
        self.fake = Faker(locale)

    def replacement_for(self, entity_type: str) -> str:
        if not self.enabled:
            return f"<{entity_type}>"

        if entity_type == "PERSON_FR":
            return self.fake.name()

        if entity_type == "EMAIL_ADDRESS":
            return self.fake.email()

        if entity_type == "PHONE_FR":
            return self.fake.phone_number()

        if entity_type == "IBAN_FR":
            return self.fake.iban()

        if entity_type == "BIRTH_DATE_FR":
            return "Date de naissance : 01/01/1970"

        if entity_type == "ADDRESS_FR":
            return self.fake.address().replace("\n", " ")

        if entity_type == "POSTAL_CODE_CITY":
            return f"{self.fake.postcode()} {self.fake.city().upper()}"

        if entity_type in ["CONTRACT_NUMBER", "DOSSIER_NUMBER", "FACTURE_NUMBER"]:
            return f"{entity_type}_000000"

        return f"<{entity_type}>"
