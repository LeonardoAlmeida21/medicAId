import pytest

from src.agents import router
from tests.conftest import FakeChat


def route_with(monkeypatch, **fake):
    monkeypatch.setattr(router, "get_llm", lambda **kwargs: FakeChat(**fake))
    return router.route_query("Dói-me o joelho")


def test_reads_the_classification(monkeypatch):
    assert route_with(monkeypatch, reply='{"classification": "knee", "language": "PT"}') == {
        "classification": "KNEE",
        "language": "PT",
    }


@pytest.mark.parametrize("reply", ["I think it is the knee", "[]", "{}", '{"classification": null, "language": null}'])
def test_unusable_reply_is_treated_as_unsupported(monkeypatch, reply):
    assert route_with(monkeypatch, reply=reply) == {"classification": "UNSUPPORTED", "language": "EN"}


def test_provider_failure_is_not_disguised_as_an_answer(monkeypatch):
    with pytest.raises(ConnectionError):
        route_with(monkeypatch, error=ConnectionError("down"))
