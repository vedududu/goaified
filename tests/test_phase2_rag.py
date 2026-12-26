"""Phase 2: does the search find the right policy, and are answers honest and sourced?"""
import pytest

from helpdesk.config import POLICY_DIR
from helpdesk.rag import DONT_KNOW, answer_policy_question, load_folder, policy_search, split_document


def test_split_keeps_title_and_sections():
    chunks = split_document("# Pets\nIntro\n\n## Cats\nMeow\n\n## Dogs\nWoof", "pets.md")
    assert [(c.title, c.section) for c in chunks] == [("Pets", "Overview"), ("Pets", "Cats"), ("Pets", "Dogs")]


def test_long_sections_are_split_without_losing_text():
    body = "\n\n".join(f"para{i} " + "word " * 60 for i in range(10))
    chunks = split_document(f"# T\n## S\n{body}", "t.md")
    assert len(chunks) > 1
    assert all(any(f"para{i} " in c.text for c in chunks) for i in range(10))


def test_all_eight_policies_are_loaded():
    assert len({c.source for c in load_folder(POLICY_DIR)}) == 8


@pytest.mark.parametrize("question, file", [
    ("How do I take casual leave?", "leave.md"),
    ("Can I work from home?", "work_from_home.md"),
    ("How do I claim travel expenses?", "expenses.md"),
    ("How do I request a new laptop?", "equipment.md"),
    ("I forgot my password", "password_reset.md"),
    ("My VPN will not connect", "vpn.md"),
    ("How do I report harassment?", "code_of_conduct.md"),
    ("What happens on my first day as a new joiner?", "onboarding.md"),
])
def test_right_policy_is_the_top_result(question, file):
    assert policy_search().search(question)[0].source == file


@pytest.mark.live
def test_answer_has_the_right_source():
    result = answer_policy_question("How do I reset my password?")
    assert result["found"]
    assert any("password_reset.md" in s for s in result["sources"])


@pytest.mark.live
@pytest.mark.parametrize("question", [
    "Which parking spot can I use at the office?",
    "What is the company's stock option vesting schedule?",
])
def test_says_dont_know_when_policies_do_not_cover_it(question):
    result = answer_policy_question(question)
    assert (result["answer"], result["sources"], result["found"]) == (DONT_KNOW, [], False)


@pytest.mark.live
@pytest.mark.parametrize("question, file", [
    ("Mera password bhool gaya, kaise reset karun?", "password_reset.md"),
    ("Naya laptop chahiye, request kaise karte hain?", "equipment.md"),
])
def test_hinglish_questions_work(question, file):
    result = answer_policy_question(question)
    assert result["found"]
    assert any(file in s for s in result["sources"])
