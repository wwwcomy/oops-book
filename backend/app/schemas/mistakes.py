from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    model_validator,
)


def nonempty(value: str) -> str:
    if not value.strip():
        raise ValueError("Must not be empty")
    return value


NonemptyText = Annotated[str, AfterValidator(nonempty)]
QuestionType = Literal[
    "single-choice", "multiple-choice", "true-false", "fill-blank",
    "short-answer", "translation", "correction",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChoiceOption(StrictModel):
    id: NonemptyText
    text: NonemptyText


class ChoiceContent(StrictModel):
    type: Literal["single-choice", "multiple-choice"]
    options: list[ChoiceOption] = Field(min_length=2)
    correct_option_ids: list[NonemptyText] = Field(min_length=1)
    original_answer: str | None = None

    @model_validator(mode="after")
    def validate_choices(self) -> "ChoiceContent":
        ids = [option.id for option in self.options]
        selected = self.correct_option_ids
        if len(set(ids)) != len(ids):
            raise ValueError("Option identifiers must be unique")
        if len(set(selected)) != len(selected) or not set(selected).issubset(ids):
            raise ValueError("Correct selections must be unique existing options")
        if self.type == "single-choice" and len(selected) != 1:
            raise ValueError("Single choice requires exactly one correct option")
        return self


class TrueFalseContent(StrictModel):
    type: Literal["true-false"]
    answer: StrictBool
    original_answer: str | None = None


class BlankAnswer(StrictModel):
    answer: NonemptyText
    original_answer: str | None = None


class FillBlankContent(StrictModel):
    type: Literal["fill-blank"]
    blanks: list[BlankAnswer] = Field(min_length=1)


class TextContent(StrictModel):
    type: Literal["short-answer", "translation", "correction"]
    answer: NonemptyText
    original_answer: str | None = None


QuestionContent = Annotated[
    ChoiceContent | TrueFalseContent | FillBlankContent | TextContent,
    Field(discriminator="type"),
]


class MistakeInput(StrictModel):
    grade_number: int = Field(strict=True, ge=1, le=12)
    subject_code: NonemptyText
    question: NonemptyText
    content: QuestionContent
    explanation: str | None = None
    source: str | None = None


class Mistake(MistakeInput):
    id: int


class MistakeSummary(StrictModel):
    id: int
    grade_number: int
    subject_code: str
    question: str
    question_type: QuestionType
    deleted_at: float | None = None
