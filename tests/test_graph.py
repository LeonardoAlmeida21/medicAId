import pytest

from src import graph, texts
from src.history import load, new_id
from src.knowledge.index import Excerpt
from src.understand import Understanding

ANA = new_id()

EXCERPT = Excerpt("knee", "knee", "Knee", "Knee", "https://medlineplus.gov/knee.html", "Use ice.", 0.8)


def never(*args):
    raise AssertionError("this step must not run")


@pytest.fixture
def steps(monkeypatch):
    """Replace the AI steps. Any step not given must not run."""

    def use(understand=never, search=never, answer=never):
        for name, step in [("understand", understand), ("search", search), ("answer", answer)]:
            monkeypatch.setattr(graph, name, step)

    use()
    return use


def understood(kind="health", search="My knee hurts", language="Portuguese"):
    return lambda question, history: Understanding(kind, language, search)


def ask(question="Dói-me o joelho", history=()):
    return graph.reply_to(question, ANA, list(history))


def test_an_emergency_is_answered_without_any_ai(steps):
    reply = ask("Dói-me o peito")
    assert (reply.outcome, reply.text) == ("medical", texts.message("medical", "pt"))
    assert load(ANA) == [("Dói-me o peito", "medical", reply.text)]


def test_an_emergency_told_in_two_messages(steps):
    history = [{"role": "user", "content": "Tenho febre"}, {"role": "assistant", "content": "Beba água."}]
    assert ask("E o pescoço rijo", history).outcome == "medical"


def test_what_the_app_wrote_never_raises_the_alarm(steps):
    steps(understood(), lambda query: [])
    history = [{"role": "assistant", "content": "Com dor no peito, ligue 112."}]
    assert ask("Obrigado, e o joelho?", history).outcome == "unknown"


@pytest.mark.parametrize(
    "kind, outcome", [("emergency", "medical"), ("suicide", "suicide"), ("poisoning", "poisoning")]
)
def test_an_emergency_noticed_only_by_the_ai(steps, kind, outcome):
    steps(understood(kind))
    assert ask("Uma frase estranha").text == texts.message(outcome, "pt")


def test_the_english_version_is_checked_too(steps):
    steps(understood("health", "I have chest pain", "French"))
    assert ask("J'ai mal à la poitrine").text == texts.message("medical", "en")


@pytest.mark.parametrize("kind", ["greeting", "not_health", "child_or_pregnancy", "dose"])
def test_messages_that_are_not_for_the_documents_get_a_fixed_text(steps, kind):
    steps(understood(kind))
    assert ask("Uma frase").text == texts.message(kind, "pt")


@pytest.mark.parametrize("question, search", [("Estou grávida e tenho azia", "I have heartburn"), ("X", "I am pregnant")])
def test_pregnancy_missed_by_the_ai_is_still_noticed(steps, question, search):
    steps(understood("health", search))
    assert ask(question).outcome == "child_or_pregnancy"


def test_nothing_found_means_i_dont_know_without_asking_the_ai(steps):
    steps(understood(), lambda query: [])
    reply = ask("Tenho um sinal na pele")
    assert (reply.outcome, reply.text) == ("unknown", texts.message("unknown", "pt"))


def test_found_but_not_useful_means_i_dont_know(steps):
    steps(understood(), lambda query: [EXCERPT], lambda *args: None)
    assert ask().outcome == "unknown"


def test_a_question_is_searched_in_english_and_answered(steps):
    searched = []
    steps(understood(), lambda query: searched.append(query) or [EXCERPT], lambda *args: "Aplique gelo.")
    reply = ask()
    assert (reply.outcome, reply.text) == ("answered", "Aplique gelo.")
    assert searched == ["My knee hurts"]
    assert load(ANA) == [("Dói-me o joelho", "answered", "Aplique gelo.")]


@pytest.mark.parametrize("broken", ["understand", "search", "answer"])
def test_a_failure_reaches_the_interface_and_saves_nothing(steps, broken):
    def fail(*args):
        raise ConnectionError("down")

    working = {"understand": understood(), "search": lambda q: [EXCERPT], "answer": lambda *args: "ok"}
    steps(**{**working, broken: fail})
    with pytest.raises(ConnectionError):
        ask()
    assert load(ANA) == []


def test_personal_details_are_neither_sent_to_the_ai_nor_saved(steps):
    seen = []

    def understand(question, history):
        seen.append((question, history[0]["content"]))
        return Understanding("health", "Portuguese", "My knee hurts")

    steps(understand, lambda query: [])
    history = [{"role": "user", "content": "Sou a ana@mail.pt"}]
    ask("Dói-me o joelho, ligue 912345678", history)
    assert seen == [("Dói-me o joelho, ligue [number]", "Sou a [email]")]
    assert load(ANA)[0][0] == "Dói-me o joelho, ligue [number]"


def test_a_phone_number_does_not_hide_an_emergency(steps):
    assert ask("Liguem 912345678 dói-me o peito").outcome == "medical"
