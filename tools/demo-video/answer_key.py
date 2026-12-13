"""Print the correct answer to a question, for the demo video recorder.

    python tools/demo-video/answer_key.py <institution.db> <question_id>

Fixed questions come from the ``questions`` table. A question from a template
(``<template>@<fingerprint>.<seed>``) is generated again from its seed, the
same way the API made it. Used by record.mjs only; learners never see this.
"""

import json
import sqlite3
import sys
from contextlib import closing

from tinsel_edu.question_templates import QuestionTemplate
from tinsel_edu.question_templates.template import parse_instance_id


def correct_answer(database: str, question_id: str) -> str:
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as db:
        instance = parse_instance_id(question_id)

        if instance is None:
            row = db.execute(
                "SELECT correct_answer FROM questions WHERE question_id = ?",
                (question_id,),
            ).fetchone()
        else:
            row = db.execute(
                "SELECT spec FROM question_templates WHERE template_id = ?",
                (instance.template_id,),
            ).fetchone()

        if row is None:
            raise SystemExit(f"Unknown question: {question_id}")

        if instance is None:
            return row[0]

        template = QuestionTemplate.from_spec(json.loads(row[0]))
        return template.generate(instance.seed).correct_answer


if __name__ == "__main__":
    print(correct_answer(sys.argv[1], sys.argv[2]))
