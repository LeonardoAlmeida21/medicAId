"""Hides contacts and identity numbers. Names cannot be found reliably with simple rules."""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# 808 24 24 24 (SNS 24) and 800 250 250 (poison centre) are help lines, not personal numbers.
_NOT_HELP_LINE = r"(?!80[08][ -]?\d)"

# "utente: 123 456 789". Without the word before it, 110 120 130 can be a list of measurements.
IDENTITY = re.compile(
    rf"(\b(?:utente|sns|nif|niss|contribuinte|cart[aã]o)\b\D{{0,12}}){_NOT_HELP_LINE}\d(?:[ -]?\d){{7,12}}\b", re.I
)

NUMBER = re.compile(
    rf"""(?<![\w.,/+-]){_NOT_HELP_LINE}(?:
        (?:\+|00)\d(?:[ -]?\d){{7,13}}          # +351 912 345 678
        | \d{{9,}}                              # 912345678
        | [239]\d\d[ -]\d{{3}}[ -]\d{{3}}       # 912 345 678
        | [239]\d\d(?:[ -]\d\d){{3}}            # 912 34 56 78
        | 2\d[ -]\d{{3}}[ -]\d\d[ -]\d\d        # 21 345 67 89
        | \d{{3}}[ -]\d{{3}}[ -]\d{{4}}         # 555-123-4567
    )(?!\w)""",
    re.X,
)


def hide_personal(text: str) -> str:
    text = EMAIL.sub("[email]", text)
    text = IDENTITY.sub(r"\1[number]", text)
    return NUMBER.sub("[number]", text)
