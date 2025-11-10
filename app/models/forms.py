class ContactForm:
    def __init__(self, name: str, email: str, message: str):
        self.name = name
        self.email = email
        self.message = message

    def validate(self):
        errors = []
        if not self.name:
            errors.append("Името е задължително.")
        if not self.email:
            errors.append("Email е задължителен.")
        if not self.message:
            errors.append("Съобщението е задължително.")
        return errors
