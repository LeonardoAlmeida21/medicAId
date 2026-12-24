import pytest

from src import texts


@pytest.mark.parametrize("group", [*texts._MESSAGES.values(), *texts.PROBLEMS.values()])
def test_every_message_exists_in_both_languages(group):
    assert group["pt"] and group["en"]


def test_the_interface_is_complete_in_both_languages():
    assert texts.interface("pt-PT").keys() == texts.interface("en-GB").keys()


@pytest.mark.parametrize("locale, code", [("pt-PT", "pt"), ("pt", "pt"), ("en-GB", "en"), ("fr-FR", "en"), (None, "en"), ("", "en")])
def test_the_language_of_the_browser(locale, code):
    assert texts.interface(locale)["code"] == code
