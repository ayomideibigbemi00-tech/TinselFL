"""A simulated demo school, and admin scripts to give people roles.

Everything this creates is simulated: the school, its students, their
answers, and two staff members. It exists so the teacher, school admin and
Tinsel admin screens show real-looking data in a demo. Answers go through
``AssessmentService.submit_answer``, so mastery comes from the real estimator.

Run from the repository root (the API's working directory)::

    python -m tinsel_edu.demo_school seed
    python -m tinsel_edu.demo_school grant --email you@example.com --role school_admin
    python -m tinsel_edu.demo_school grant --email you+teacher@example.com \\
        --role teacher --classes jss1,jss2
    python -m tinsel_edu.demo_school grant --email you@example.com --role platform_admin
    python -m tinsel_edu.demo_school accounts      # who has signed in, and their roles

``seed`` is safe to run again: it only adds what is missing. ``grant`` needs the
person to have signed in to Tinsel once, so their account exists.
"""

import argparse
import random
import sqlite3
import time
import uuid
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .assessment_service import AssessmentService
from .class_levels import CLASS_LEVELS
from .directory import (
    ACTIVE,
    INDEPENDENT_INSTITUTION_ID,
    SCHOOL_ADMIN,
    STUDENT,
    TEACHER,
    Directory,
    DirectoryError,
)
from .questions import Question
from .repositories import (
    ConceptRepository,
    InteractionRepository,
    QuestionRepository,
    ResponseRepository,
    SubjectRepository,
)

DEMO_SCHOOL_ID = "demo_school"
DEMO_SCHOOL_NAME = "Tinsel Demo Secondary School"
DEMO_PROVIDER = "demo"
DEFAULT_CURRICULUM = Path("curricula/nerdc/sss3-mathematics")

# Simulated people. Names are invented; none is a real person.
STUDENT_NAMES = {
    "jss1": [
        "Adaeze Okonkwo",
        "Tunde Bakare",
        "Halima Musa",
        "Chinedu Eze",
        "Folake Adeyemi",
        "Ibrahim Sani",
    ],
    "jss2": [
        "Zainab Lawal",
        "Emeka Nwosu",
        "Temitope Ogunleye",
        "Yusuf Abubakar",
        "Ngozi Obi",
    ],
    "jss3": [
        "Kelechi Uche",
        "Aisha Bello",
        "Damilola Afolabi",
        "Obinna Okafor",
        "Fatima Danjuma",
    ],
    "ss1": [
        "Chiamaka Nnadi",
        "Segun Adebayo",
        "Hauwa Garba",
        "Ifeanyi Ike",
        "Bisola Ojo",
    ],
    "ss2": [
        "Uchenna Agu",
        "Maryam Yusuf",
        "Kunle Fashola",
        "Amarachi Onu",
    ],
    "ss3": [
        "Babatunde Alabi",
        "Nkechi Ibe",
        "Musa Aliyu",
        "Oluwaseun Oni",
    ],
}
JOIN_REQUESTS = [("Precious Etim", "jss1"), ("Sodiq Ayinde", "ss1")]
CLASS_CHANGES = [("Ibrahim Sani", "jss2"), ("Bisola Ojo", "ss2")]
DEMO_ADMIN = "Mrs Grace Adeyemi"
DEMO_TEACHERS = [("Mr Daniel Okafor", ("jss1", "jss2")), ("Mrs Kemi Bello", ("ss1",))]

# How far into each class's concepts the simulated term has gone.
TERM_PROGRESS = 0.5


@dataclass(frozen=True)
class SeedReport:
    school_created: bool
    curriculum_seeded: bool
    students_created: int
    answers_written: int
    student_code: str
    teacher_code: str


def _subject(name: str) -> str:
    return "demo-" + "-".join(name.lower().split())


def _demo_account(directory: Directory, name: str) -> str:
    """A simulated person's account, only in the demo school.

    Signing in puts every new account in Tinsel Independent; simulated people
    are taken out again so they never count as real independent learners.
    """

    account_id = directory.sign_in(
        DEMO_PROVIDER, _subject(name), display_name=name
    ).account_id

    with closing(directory.connect()) as connection, connection:
        connection.execute(
            "DELETE FROM memberships WHERE account_id = ? AND institution_id = ?",
            (account_id, INDEPENDENT_INSTITUTION_ID),
        )

    return account_id


def _add_member(
    directory: Directory,
    account_id: str,
    role: str,
    status: str = ACTIVE,
) -> str:
    for membership in directory.memberships(account_id):
        if membership.institution_id == DEMO_SCHOOL_ID and membership.role == role:
            return membership.membership_id

    return directory.add_member(account_id, DEMO_SCHOOL_ID, role, status).membership_id


def _wrong_answer(question: Question) -> str:
    if question.question_type == "true_false":
        return "False" if question.correct_answer == "True" else "True"

    if question.question_type == "multiple_choice":
        return next(
            option for option in question.options if option != question.correct_answer
        )

    return "not sure"


def _simulate_answers(
    assessment: AssessmentService,
    questions: QuestionRepository,
    learner_id: str,
    concept_ids: list[str],
    ability: float,
    rng: random.Random,
    start: int,
    end: int,
    hard: set[str],
) -> int:
    """Answer 3 to 5 questions on each concept, easiest first."""

    written = 0
    times = sorted(rng.randint(start, end) for _ in range(len(concept_ids) * 5))

    for concept_id in concept_ids:
        pool = sorted(questions.get_by_concept(concept_id), key=lambda q: q.difficulty)

        for question in pool[: rng.randint(3, 5)]:
            chance = ability + 0.25 - 0.5 * question.difficulty
            chance -= 0.3 if concept_id in hard else 0.0
            correct = rng.random() < max(0.05, min(0.97, chance))
            assessment.submit_answer(
                question_id=question.question_id,
                response_id=uuid.uuid4().hex,
                learner_id=learner_id,
                submitted_answer=(
                    question.correct_answer if correct else _wrong_answer(question)
                ),
                timestamp=times[min(written, len(times) - 1)],
            )
            written += 1

    return written


def seed_demo_school(
    directory: Directory,
    curriculum: Path = DEFAULT_CURRICULUM,
    now: int | None = None,
    seed: int = 2026,
) -> SeedReport:
    """Create (or complete) the simulated demo school. Safe to run again."""

    now = int(time.time()) if now is None else now
    rng = random.Random(seed)
    directory.initialize()

    try:
        directory.get_institution(DEMO_SCHOOL_ID)
        school_created = False
    except KeyError:
        directory.create_school(DEMO_SCHOOL_ID, DEMO_SCHOOL_NAME, ACTIVE)
        school_created = True

    database = directory.institution_database(DEMO_SCHOOL_ID)
    database.initialize()
    curriculum_seeded = False

    with closing(database.connect()) as connection:
        empty = not connection.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]

    if empty:
        from .curriculum_files import load_curricula
        from .seed import seed_institution

        seed_institution(database, load_curricula([curriculum]).curriculum)
        curriculum_seeded = True

    # Staff: one admin, two teachers linked to their classes.
    admin_id = _demo_account(directory, DEMO_ADMIN)
    _add_member(directory, admin_id, SCHOOL_ADMIN)

    for name, classes in DEMO_TEACHERS:
        membership_id = _add_member(directory, _demo_account(directory, name), TEACHER)
        directory.set_teacher_classes(membership_id, classes, set_by=admin_id)

    questions = QuestionRepository(database)
    responses = ResponseRepository(database)
    assessment = AssessmentService(
        questions=questions,
        responses=responses,
        school_id=DEMO_SCHOOL_ID,
        interactions=InteractionRepository(database),
    )
    levels = {
        s.subject_id: s.class_level for s in SubjectRepository(database).get_all()
    }
    by_class: dict[str, list[str]] = {level: [] for level in CLASS_LEVELS}

    for concept in ConceptRepository(database).get_all():
        if levels.get(concept.subject_id) in by_class:
            by_class[levels[concept.subject_id]].append(concept.concept_id)

    students_created = 0
    answers = 0

    for class_level, names in STUDENT_NAMES.items():
        reached = by_class[class_level][
            : max(1, int(len(by_class[class_level]) * TERM_PROGRESS))
        ]
        # Two concepts per class that most students find hard, so the class
        # view has a visible pattern.
        hard = set(rng.sample(reached, k=min(2, len(reached))))
        earlier = [
            concept_id
            for level in CLASS_LEVELS[: CLASS_LEVELS.index(class_level)]
            for concept_id in by_class[level]
        ]

        for index, name in enumerate(names):
            account_id = _demo_account(directory, name)
            membership_id = _add_member(directory, account_id, STUDENT)
            membership = directory.get_membership(membership_id)

            if not membership.class_level and not membership.requested_class_level:
                directory.assign_class(membership_id, class_level, assigned_by=admin_id)
                students_created += 1

            if responses.get_by_learner(account_id):
                continue

            # Strong, average and struggling students in every class; one
            # student has barely started, one stopped over a week ago.
            ability = (0.9, 0.7, 0.45, 0.6, 0.3, 0.75)[index % 6]
            covered = reached if index != 3 else reached[:3]
            start = now - 14 * 86_400
            end = now - (9 * 86_400 if index == 4 else 3_600)
            answers += _simulate_answers(
                assessment,
                questions,
                account_id,
                covered,
                ability,
                rng,
                start,
                end,
                hard,
            )

            # Struggling students also tried some earlier-class foundations.
            if ability < 0.5 and earlier:
                foundations = rng.sample(earlier, k=min(3, len(earlier)))
                answers += _simulate_answers(
                    assessment,
                    questions,
                    account_id,
                    foundations,
                    ability - 0.1,
                    rng,
                    start,
                    end,
                    set(),
                )

    for name, class_level in JOIN_REQUESTS:
        account_id = _demo_account(directory, name)

        if not any(
            m.institution_id == DEMO_SCHOOL_ID
            for m in directory.memberships(account_id)
        ):
            directory.request_to_join(account_id, DEMO_SCHOOL_ID, class_level)

    for name, class_level in CLASS_CHANGES:
        account_id = _demo_account(directory, name)
        membership = next(
            m
            for m in directory.memberships(account_id)
            if m.institution_id == DEMO_SCHOOL_ID and m.role == STUDENT
        )

        if (
            not membership.requested_class_level
            and membership.class_level != class_level
        ):
            directory.choose_class(account_id, membership.membership_id, class_level)

    codes = {code.role: code.code for code in directory.invite_codes(DEMO_SCHOOL_ID)}

    for role in (STUDENT, TEACHER):
        if role not in codes:
            codes[role] = directory.create_invite_code(
                DEMO_SCHOOL_ID, role, created_by=admin_id, valid_days=60
            ).code

    return SeedReport(
        school_created=school_created,
        curriculum_seeded=curriculum_seeded,
        students_created=students_created,
        answers_written=answers,
        student_code=codes[STUDENT],
        teacher_code=codes[TEACHER],
    )


def grant(
    directory: Directory,
    email: str,
    role: str,
    institution_id: str = DEMO_SCHOOL_ID,
    classes: tuple[str, ...] = (),
) -> str:
    """Give a signed-in person a role. Returns a sentence saying what changed."""

    matches = directory.accounts_by_email(email)

    if not matches:
        raise DirectoryError(
            f"No account with email {email}. Sign in to Tinsel once with it, "
            "then run this again."
        )

    if len(matches) > 1:
        raise DirectoryError(f"More than one account uses {email}")

    account = matches[0]

    if role == "platform_admin":
        directory.make_platform_admin(account.account_id)
        return f"{email} is now a Tinsel admin."

    if role not in (TEACHER, SCHOOL_ADMIN, STUDENT):
        raise DirectoryError(f"Unknown role: {role}")

    membership = next(
        (
            m
            for m in directory.memberships(account.account_id)
            if m.institution_id == institution_id and m.role == role
        ),
        None,
    )

    if membership is None:
        membership = directory.add_member(account.account_id, institution_id, role)
    elif membership.status != ACTIVE:
        with closing(directory.connect()) as connection, connection:
            connection.execute(
                "UPDATE memberships SET status = 'active' WHERE membership_id = ?",
                (membership.membership_id,),
            )

    message = f"{email} is now an active {role} of {institution_id}."

    if role == TEACHER and classes:
        admins = _active_admins(directory, institution_id)
        admin = admins[0].account_id if admins else None

        if admin is None:
            raise DirectoryError("The school needs a school admin to link classes")

        linked = directory.set_teacher_classes(
            membership.membership_id, classes, set_by=admin
        )
        message += " Classes: " + ", ".join(linked) + "."

    return message


def _active_admins(directory: Directory, institution_id: str):
    with closing(directory.connect()) as connection:
        rows = connection.execute(
            "SELECT membership_id FROM memberships WHERE institution_id = ? "
            "AND role = 'school_admin' AND status = 'active'",
            (institution_id,),
        ).fetchall()

    return [directory.get_membership(row[0]) for row in rows]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--directory", type=Path, default=Path("data/directory.db"))
    parser.add_argument("--institutions", type=Path, default=Path("data/institutions"))
    commands = parser.add_subparsers(dest="command", required=True)

    seed_command = commands.add_parser("seed", help="create the demo school")
    seed_command.add_argument("--curriculum", type=Path, default=DEFAULT_CURRICULUM)

    commands.add_parser("accounts", help="list people who have signed in")

    grant_command = commands.add_parser("grant", help="give a person a role")
    grant_command.add_argument("--email", required=True)
    grant_command.add_argument(
        "--role",
        required=True,
        choices=("school_admin", "teacher", "student", "platform_admin"),
    )
    grant_command.add_argument("--institution", default=DEMO_SCHOOL_ID)
    grant_command.add_argument(
        "--classes", default="", help="teachers: comma-separated, e.g. jss1,jss2"
    )

    args = parser.parse_args(argv)
    directory = Directory(args.directory, args.institutions)
    directory.initialize()

    try:
        if args.command == "seed":
            report = seed_demo_school(directory, args.curriculum)
            print(
                f"{DEMO_SCHOOL_NAME} ({DEMO_SCHOOL_ID}): "
                f"{'created' if report.school_created else 'already there'}; "
                f"curriculum {'seeded' if report.curriculum_seeded else 'already seeded'}; "
                f"{report.students_created} students placed; "
                f"{report.answers_written} simulated answers written."
            )
            print(f"Student invite code: {report.student_code}")
            print(f"Teacher invite code: {report.teacher_code}")
        elif args.command == "accounts":
            for account in directory.recent_accounts():
                roles = [
                    f"{m.role} of {m.institution_id} ({m.status})"
                    for m in directory.memberships(account.account_id)
                ]
                admin = ", Tinsel admin" if account.is_platform_admin else ""
                print(
                    f"{account.display_name or '(no name)'} <{account.email or 'no email'}>"
                    f"{admin}: {'; '.join(roles) or 'no memberships'}"
                )
        else:
            classes = tuple(
                level.strip() for level in args.classes.split(",") if level.strip()
            )
            print(grant(directory, args.email, args.role, args.institution, classes))
    except (DirectoryError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"error: {exc}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
