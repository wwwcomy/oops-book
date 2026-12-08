from email_validator import validate_email


def normalize_email(email: str) -> str:
    return validate_email(email, check_deliverability=False).normalized.casefold()
