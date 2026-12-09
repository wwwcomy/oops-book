import pytest
from pydantic import ValidationError

from app.schemas.mistakes import MistakeInput

CHOICES = [{"id": "a", "text": "甲"}, {"id": "b", "text": "乙"}]


def payload(content: dict[str, object]) -> dict[str, object]:
    return {
        "grade_number": 1,
        "subject_code": "math",
        "question": " 中文题目 ",
        "content": content,
    }


@pytest.mark.parametrize(
    "content",
    [
        {"type": "single-choice", "options": CHOICES, "correct_option_ids": ["a"]},
        {"type": "multiple-choice", "options": CHOICES, "correct_option_ids": ["a"]},
        {"type": "true-false", "answer": False},
        {"type": "fill-blank", "blanks": [
            {"answer": "一", "original_answer": "二"}, {"answer": "三"},
        ]},
        {"type": "short-answer", "answer": "答案"},
        {"type": "translation", "answer": "答案"},
        {"type": "correction", "answer": "完整改正文本"},
    ],
)
def test_valid_question_types_preserve_text(content: dict[str, object]) -> None:
    parsed = MistakeInput.model_validate(payload(content))
    assert parsed.question == " 中文题目 "
    assert parsed.content.type == content["type"]
    if parsed.content.type == "fill-blank":
        assert [blank.answer for blank in parsed.content.blanks] == ["一", "三"]
        assert parsed.content.blanks[1].original_answer is None


@pytest.mark.parametrize(
    "content",
    [
        {"type": "single-choice", "options": CHOICES[:1], "correct_option_ids": ["a"]},
        {"type": "single-choice", "options": CHOICES, "correct_option_ids": ["a", "b"]},
        {"type": "multiple-choice", "options": CHOICES, "correct_option_ids": []},
        {"type": "multiple-choice", "options": CHOICES, "correct_option_ids": ["c"]},
        {"type": "multiple-choice", "options": CHOICES, "correct_option_ids": ["a", "a"]},
        {"type": "single-choice", "options": [CHOICES[0], CHOICES[0]], "correct_option_ids": ["a"]},
        {"type": "true-false", "answer": "false"},
        {"type": "true-false"},
        {"type": "fill-blank", "blanks": []},
        {"type": "fill-blank", "blanks": [{"answer": " "}]},
        {"type": "short-answer", "answer": ""},
        {"type": "translation", "answer": ""},
        {"type": "correction", "answer": ""},
    ],
)
def test_invalid_question_types_are_rejected(content: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        MistakeInput.model_validate(payload(content))


def test_required_question_and_untrusted_owner_are_rejected() -> None:
    data = payload({"type": "short-answer", "answer": "Answer"})
    with pytest.raises(ValidationError):
        MistakeInput.model_validate({**data, "question": " "})
    with pytest.raises(ValidationError):
        MistakeInput.model_validate({**data, "owner_id": 2})
