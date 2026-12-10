"""The simulated demo school and the role-granting script."""

from pathlib import Path

import pytest

from tinsel_edu.demo_school import (
    DEMO_SCHOOL_ID,
    STUDENT_NAMES,
    grant,
    main,
    seed_demo_school,
)
from tinsel_edu.directory import (
    INDEPENDENT_INSTITUTION_ID,
    SCHOOL_ADMIN,
    TEACHER,
    Directory,
    DirectoryError,
)
from tinsel_edu.repositories import ResponseRepository

ROOT = Path(__file__).resolve().parent.parent
JSS2 = ROOT / "curricula" / "nerdc" / "jss2-mathematics"


@pytest.fixture
def directory(tmp_path):
    directory = Directory(tmp_path / "directory.db", tmp_path / "institutions")
    directory.initialize()
    return directory


@pytest.fixture
def seeded(directory):
    return seed_demo_school(directory, JSS2, now=2_000_000_000)


def test_seed_creates_an_active_school_with_students_in_classes(directory, seeded):
    assert seeded.school_created and seeded.curriculum_seeded
    assert seeded.answers_written > 0
    assert directory.get_institution(DEMO_SCHOOL_ID).status == "active"

    roster = directory.roster(DEMO_SCHOOL_ID)
    assert len(roster) == sum(len(names) for names in STUDENT_NAMES.values())
    assert {entry.class_level for entry in roster} == set(STUDENT_NAMES)

    pending = [s for s in directory.students(DEMO_SCHOOL_ID) if s.status == "pending"]
    assert len(pending) == 2
    assert any(s.requested_class_level for s in directory.students(DEMO_SCHOOL_ID))


def test_seed_writes_answers_only_to_the_demo_school(directory, seeded):
    roster = directory.roster(DEMO_SCHOOL_ID)
    school = ResponseRepository(directory.institution_database(DEMO_SCHOOL_ID))
    independent = ResponseRepository(
        directory.institution_database(INDEPENDENT_INSTITUTION_ID)
    )

    assert any(school.get_by_learner(entry.account_id) for entry in roster)
    assert not any(independent.get_by_learner(entry.account_id) for entry in roster)


def test_simulated_people_are_not_independent_learners(directory, seeded):
    for entry in directory.roster(DEMO_SCHOOL_ID):
        assert all(
            m.institution_id != INDEPENDENT_INSTITUTION_ID
            for m in directory.memberships(entry.account_id)
        )


def test_seed_links_demo_teachers_and_issues_codes(directory, seeded):
    staff = directory.staff(DEMO_SCHOOL_ID)

    assert [s.role for s in staff].count(SCHOOL_ADMIN) == 1
    assert {s.classes for s in staff if s.role == TEACHER} == {
        ("jss1", "jss2"),
        ("ss1",),
    }
    assert {c.code for c in directory.invite_codes(DEMO_SCHOOL_ID)} == {
        seeded.student_code,
        seeded.teacher_code,
    }


def test_seed_is_safe_to_run_again(directory, seeded):
    again = seed_demo_school(directory, JSS2, now=2_000_000_000)

    assert not again.school_created and not again.curriculum_seeded
    assert again.students_created == 0 and again.answers_written == 0
    assert (again.student_code, again.teacher_code) == (
        seeded.student_code,
        seeded.teacher_code,
    )


def test_grant_needs_an_account_that_has_signed_in(directory, seeded):
    with pytest.raises(DirectoryError, match="Sign in to Tinsel once"):
        grant(directory, "nobody@example.com", SCHOOL_ADMIN)


def test_grant_gives_roles_by_email(directory, seeded):
    account = directory.sign_in("clerk", "user_1", "Ene", "Ene@Example.com")

    grant(directory, "ene@example.com", SCHOOL_ADMIN)
    grant(directory, "ene@example.com", "platform_admin")

    assert directory.is_school_admin(account.account_id, DEMO_SCHOOL_ID)
    assert directory.get_account(account.account_id).is_platform_admin

    teacher = directory.sign_in("clerk", "user_2", "T", "t@example.com")
    message = grant(directory, "t@example.com", TEACHER, classes=("ss1", "jss1"))

    assert "jss1, ss1" in message
    assert directory.visible_classes(teacher.account_id, DEMO_SCHOOL_ID) == (
        "jss1",
        "ss1",
    )


def test_command_line_seeds_and_grants(tmp_path, capsys):
    arguments = ["--directory", str(tmp_path / "d.db")]
    arguments += ["--institutions", str(tmp_path / "i")]

    assert main([*arguments, "seed", "--curriculum", str(JSS2)]) == 0
    assert "Teacher invite code" in capsys.readouterr().out

    with pytest.raises(SystemExit):
        main([*arguments, "grant", "--email", "x@example.com", "--role", "teacher"])


def test_command_line_lists_real_accounts_only(tmp_path, capsys, directory):
    arguments = ["--directory", str(tmp_path / "directory.db")]
    arguments += ["--institutions", str(tmp_path / "institutions")]
    seed_demo_school(directory, JSS2, now=2_000_000_000)
    directory.sign_in("clerk", "user_9", "Ene", "ene@example.com")

    assert main([*arguments, "accounts"]) == 0
    out = capsys.readouterr().out
    assert "Ene <ene@example.com>" in out
    assert "Adaeze" not in out


def test_sign_in_fills_a_missing_email(directory):
    first = directory.sign_in("clerk", "user_5", "Ene")
    again = directory.sign_in("clerk", "user_5", "Ene", "ene@example.com")
    later = directory.sign_in("clerk", "user_5", "Ene", "other@example.com")

    assert first.email == ""
    assert again.email == "ene@example.com"
    assert later.email == "ene@example.com"
