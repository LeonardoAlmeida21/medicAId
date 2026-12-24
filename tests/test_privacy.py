import tomllib

import pytest

from src.config import ROOT
from src.privacy import hide_personal


@pytest.mark.parametrize(
    "text, hidden",
    [
        ("Escrevam para ana.silva+x@mail.example.pt, por favor", "Escrevam para [email], por favor"),
        ("O meu número é 912345678.", "O meu número é [number]."),
        ("Ligue-me: 912 345 678", "Ligue-me: [number]"),
        ("Ligue-me: 912-345-678", "Ligue-me: [number]"),
        ("Casa: 21 345 67 89", "Casa: [number]"),
        ("Casa: 213 456 789", "Casa: [number]"),
        ("Do estrangeiro: +351 912 345 678", "Do estrangeiro: [number]"),
        ("Call me on +44 20 7946 0958", "Call me on [number]"),
        ("Call me on 00351912345678", "Call me on [number]"),
        ("Utente 123456789", "Utente [number]"),
        ("O meu número de utente é 123 456 789", "O meu número de utente é [number]"),
        ("nº de utente: 123 456 789", "nº de utente: [number]"),
        ("NIF 501 442 600 e dor no joelho", "NIF [number] e dor no joelho"),
        ("912345678, 213456789", "[number], [number]"),
    ],
)
def test_contacts_and_identity_numbers_are_hidden(text, hidden):
    assert hide_personal(text) == hidden


@pytest.mark.parametrize(
    "text",
    [
        "Tenho 38,5 de febre há 3 dias",
        "A tensão foi 120/80, 130/85 e 125/80",
        "As glicemias foram 110 120 130",
        "Tomei 2 comprimidos de 1000 mg às 08:30 de 24-12-2026",
        "Tenho dores desde 24/12/2026",
        "Ligue para o SNS 24: 808 24 24 24, 808242424, ou 800 250 250, 800250250, 1411 ou 112",
        "Tenho dores às 3 @ noite",
    ],
)
def test_health_details_and_help_lines_are_kept(text):
    assert hide_personal(text) == text


def test_the_app_only_opens_on_this_computer_and_reports_nothing():
    settings = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text())
    assert settings["server"]["address"] == "localhost"
    assert settings["browser"]["gatherUsageStats"] is False
    # Hides the "Deploy" button, which would put the app online.
    assert settings["client"]["toolbarMode"] == "minimal"
