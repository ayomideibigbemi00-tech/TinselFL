"""Question templates: questions with fresh numbers every time.

See ``docs/question-templates.md`` for the format.
"""

from .expressions import EvaluationFailed, TemplateExpressionError
from .formats import FORMATS, format_value
from .template import (
    INSTANCE_SEPARATOR,
    MAX_SEED,
    QuestionTemplate,
    TemplateError,
    TemplateReport,
    check_template,
    parse_instance_id,
    question_key,
    template_fingerprint,
)

__all__ = [
    "FORMATS",
    "INSTANCE_SEPARATOR",
    "MAX_SEED",
    "EvaluationFailed",
    "QuestionTemplate",
    "TemplateError",
    "TemplateExpressionError",
    "TemplateReport",
    "check_template",
    "format_value",
    "parse_instance_id",
    "question_key",
    "template_fingerprint",
]
