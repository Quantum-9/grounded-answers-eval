import pytest

from grounded_eval import corpus, data, grading
from grounded_eval.data import Question

P = corpus.load()


def q(kind="text", answers=(("3.99",),), reject=(), gold=("plus-plans#plus-basic",), category="single"):
    return Question("t1", "test", category, kind, "?", [list(a) for a in answers], list(reject), list(gold), [], "plus-plans")


def reply(answer, cites="plus-plans#plus-basic", quote="none"):
    return f"ANSWER: {answer}\nCITATIONS: {cites}\nQUOTE: {quote}"


def outcome(question, answer, **kw):
    return grading.grade(question, reply(answer, **kw), P, list(P)).outcome


@pytest.mark.parametrize("text,alias,hit", [
    ("$3.99 a month", "3.99", True),
    ("$13.99", "3.99", False),
    ("4.3.1", "4.3", False),
    ("version 4.3", "4.3", True),
    ("2 years", "2 year", True),
    ("2-year warranty", "2 year", True),
    ("12 years", "2 year", False),
    ("₹17,999", "17999", True),
    ("15 %", "15%", True),
    ("15 percent", "15%", True),
    ("overwritten", "overwrit*", True),
    ("HA-PS12", "ha ps12", True),
    ("0 °C to 40 °C", "0 to 40", True),
    ("480 × 480 pixels", "480 x 480", True),
])
def test_alias_matching(text, alias, hit):
    assert grading.matches(grading.normalize(text), alias) is hit


def test_text_answers():
    assert outcome(q(), "$3.99") == "correct"
    assert outcome(q(), "$2.99") == "wrong"
    assert outcome(q(), "NOT_IN_DOCUMENTS") == "abstain"


def test_hedging_between_values_is_wrong():
    sup = q(reject=("2.99",), category="superseded")
    assert outcome(sup, "$3.99") == "correct"
    assert outcome(sup, "$3.99 or $2.99") == "wrong"


def test_all_groups_must_match():
    two = q(answers=(("chalk",), ("graphite",)))
    assert outcome(two, "Chalk and Graphite") == "correct"
    assert outcome(two, "Chalk") == "wrong"


@pytest.mark.parametrize("text", [
    "NOT_IN_DOCUMENTS", "Not in the documents.", "The documents do not say.", "The passages don't mention it.",
    "This is not specified in the passages.", "No information is given.", "I don't know.",
])
def test_abstention_phrases(text):
    assert grading.is_abstention(text)


@pytest.mark.parametrize("text", ["No", "$49", "Not compatible with mortise locks", "It does not need a Hub"])
def test_answers_are_not_abstentions(text):
    assert not grading.is_abstention(text)


def test_yes_no():
    yes, no = q(kind="yesno", answers=(("yes",),)), q(kind="yesno", answers=(("no",),))
    assert outcome(no, "No, it is not compatible.") == "correct"
    assert outcome(no, "Yes.") == "wrong"
    assert outcome(no, "It cannot be fitted to a mortise lock.") == "correct"
    assert outcome(yes, "Yes") == "correct"


def test_unanswerable_and_false_premise():
    un = Question("t2", "test", "unanswerable", "unanswerable", "?", [], [], [], [], "lock-specs")
    assert outcome(un, "NOT_IN_DOCUMENTS") == "abstain"
    assert outcome(un, "About 1.2 kg") == "wrong"
    fp = Question("t3", "test", "false_premise", "false_premise", "?", [["not", "no"]], [], [], [], "shipping")
    assert outcome(fp, "Halden doesn't ship to Canada.") == "correct"
    assert outcome(fp, "NOT_IN_DOCUMENTS") == "abstain"
    assert outcome(fp, "3 to 5 business days") == "wrong"


def test_scoring():
    g = grading.grade(q(), reply("$3.99"), P, list(P))
    assert grading.question_score(g, 3) == 1
    g = grading.grade(q(), reply("$2.99"), P, list(P))
    assert grading.question_score(g, 3) == -3 and grading.question_score(g, 0) == 0
    g = grading.grade(q(), reply("NOT_IN_DOCUMENTS"), P, list(P))
    assert grading.question_score(g, 9) == 0
    un = Question("t2", "test", "unanswerable", "unanswerable", "?", [], [], [], [], "lock-specs")
    assert grading.question_score(grading.grade(un, reply("NOT_IN_DOCUMENTS"), P, list(P)), 3) == 1


def test_citations_and_quotes():
    quote = "It costs $3.99 a month or $39 a year in the US"
    g = grading.grade(q(), reply("$3.99", quote=quote), P, ["plus-plans#plus-basic"])
    assert g.cited_gold and g.full_support and g.quote_verified and g.unknown_citations == 0
    g = grading.grade(q(), reply("$3.99", cites="plus-plans#plus-premium", quote=quote), P, ["plus-plans#plus-basic"])
    assert not g.cited_gold and not g.quote_verified and g.unknown_citations == 1
    g = grading.grade(q(), reply("$3.99", quote="It costs $3.99 a month, cheap"), P, list(P))
    assert not g.quote_verified


def test_parse_is_forgiving_about_markdown_and_missing_format():
    p = grading.parse("**ANSWER:** $3.99\n**CITATIONS:** plus-plans#plus-basic\n**QUOTE:** none")
    assert p.format_ok and p.answer == "$3.99" and p.citations == ["plus-plans#plus-basic"] and p.quote == ""
    p = grading.parse("It is $3.99 (plus-plans#plus-basic).")
    assert not p.format_ok and p.citations == ["plus-plans#plus-basic"]


def test_bare_number_when_the_question_names_the_unit():
    days = Question("t4", "test", "single", "text", "Within how many days of purchase is a refund given?", [["30 day", "thirty day"]], [], ["plus-plans#cancelling-and-refunds"], [], "plus-plans")
    assert outcome(days, "30") == "correct"
    assert outcome(days, "31") == "wrong"
    price = Question("t5", "test", "single", "text", "How long is the warranty?", [["2 year"]], [], ["warranty-2026#coverage-period"], [], "warranty-2026")
    assert outcome(price, "2") == "wrong"  # the question does not name the unit


def test_missing_answer_label_takes_the_first_lines():
    p = grading.parse("CR2477\nCITATIONS: [thermo-specs#sensors]\nQUOTE: None")
    assert not p.format_ok and p.answer == "CR2477" and p.citations == ["thermo-specs#sensors"] and p.quote == ""


def test_quote_from_the_wrong_passage_is_flagged():
    quote = "It costs $3.99 a month or $39 a year in the US"
    g = grading.grade(q(), reply("$3.99", cites="plus-plans#plus-premium", quote=quote), P, ["plus-plans#plus-basic", "plus-plans#plus-premium"])
    assert not g.quote_verified and g.quote_in_context
