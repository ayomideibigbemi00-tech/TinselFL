"""Directory support for the teacher, school admin and Tinsel admin portals."""

import pytest

from tinsel_edu.class_levels import CLASS_LEVELS
from tinsel_edu.directory import (
    ACTIVE,
    SCHOOL_ADMIN,
    STUDENT,
    TEACHER,
    Directory,
    DirectoryError,
)


@pytest.fixture
def directory(tmp_path):
    directory = Directory(tmp_path / "directory.db", tmp_path / "institutions")
    directory.initialize()
    directory.create_school("north", "North School", ACTIVE)
    directory.create_school("south", "South School", ACTIVE)
    return directory


def person(directory, name, school=None, role=STUDENT):
    account = directory.sign_in("development", name, name, f"{name}@x.test", name)

    if school is not None:
        directory.add_member(account.account_id, school, role)

    return account.account_id


def membership_id(directory, account_id, school, role):
    return next(
        m.membership_id
        for m in directory.memberships(account_id)
        if m.institution_id == school and m.role == role
    )


def test_school_admins_see_every_class_and_teachers_their_own(directory):
    admin = person(directory, "head", "north", SCHOOL_ADMIN)
    teacher = person(directory, "tolu", "north", TEACHER)
    student = person(directory, "ada", "north")

    assert directory.visible_classes(admin, "north") == CLASS_LEVELS
    assert directory.visible_classes(teacher, "north") == ()
    assert directory.visible_classes(student, "north") == ()

    directory.set_teacher_classes(
        membership_id(directory, teacher, "north", TEACHER),
        ["ss2", "jss1", "jss1"],
        set_by=admin,
    )

    assert directory.visible_classes(teacher, "north") == ("jss1", "ss2")
    assert directory.visible_classes(teacher, "south") == ()


def test_tinsel_admins_do_not_see_school_classes(directory):
    boss = person(directory, "boss")
    directory.make_platform_admin(boss)

    assert directory.visible_classes(boss, "north") == ()


def test_only_that_schools_admin_links_teachers(directory):
    person(directory, "head", "north", SCHOOL_ADMIN)
    other_admin = person(directory, "south_head", "south", SCHOOL_ADMIN)
    teacher = person(directory, "tolu", "north", TEACHER)
    teacher_membership = membership_id(directory, teacher, "north", TEACHER)

    with pytest.raises(PermissionError):
        directory.set_teacher_classes(teacher_membership, ["jss1"], set_by=teacher)

    with pytest.raises(PermissionError):
        directory.set_teacher_classes(teacher_membership, ["jss1"], set_by=other_admin)


def test_only_teachers_are_linked_to_classes(directory):
    admin = person(directory, "head", "north", SCHOOL_ADMIN)
    student = person(directory, "ada", "north")

    with pytest.raises(DirectoryError):
        directory.set_teacher_classes(
            membership_id(directory, student, "north", STUDENT), ["jss1"], admin
        )

    with pytest.raises(ValueError):
        directory.set_teacher_classes(
            membership_id(directory, admin, "north", SCHOOL_ADMIN), ["year9"], admin
        )


def test_roster_teaches_at_the_requested_class_until_confirmed(directory):
    admin = person(directory, "head", "north", SCHOOL_ADMIN)
    ada = person(directory, "ada")
    directory.request_to_join(ada, "north", "jss2")
    pending = membership_id(directory, ada, "north", STUDENT)

    assert directory.roster("north") == []

    directory.decide_request(pending, approve=True, decided_by=admin)
    tobi = person(directory, "tobi", "north")
    directory.choose_class(
        tobi, membership_id(directory, tobi, "north", STUDENT), "ss1"
    )

    entries = {entry.display_name: entry for entry in directory.roster("north")}
    assert entries["ada"].class_level == "jss2"
    assert not entries["ada"].awaiting_confirmation
    assert entries["tobi"].class_level == "ss1"
    assert entries["tobi"].awaiting_confirmation


def test_staff_lists_admins_and_teachers_with_classes(directory):
    admin = person(directory, "head", "north", SCHOOL_ADMIN)
    teacher = person(directory, "tolu", "north", TEACHER)
    person(directory, "ada", "north")
    directory.set_teacher_classes(
        membership_id(directory, teacher, "north", TEACHER), ["jss3"], admin
    )

    staff = directory.staff("north")

    assert [(s.display_name, s.role, s.classes) for s in staff] == [
        ("head", SCHOOL_ADMIN, ()),
        ("tolu", TEACHER, ("jss3",)),
    ]


def test_invite_codes_list_and_revoke(directory):
    admin = person(directory, "head", "north", SCHOOL_ADMIN)
    teacher = person(directory, "tolu", "north", TEACHER)
    code = directory.create_invite_code("north", STUDENT, created_by=admin)
    used_up = directory.create_invite_code("north", STUDENT, admin, max_uses=1)
    directory.redeem_invite_code(person(directory, "ada"), used_up.code)

    assert [item.code for item in directory.invite_codes("north")] == [code.code]
    assert directory.invite_codes("south") == []

    with pytest.raises(PermissionError):
        directory.revoke_invite_code(code.code, revoked_by=teacher)

    directory.revoke_invite_code(code.code.lower(), revoked_by=admin)

    assert directory.invite_codes("north") == []

    with pytest.raises(DirectoryError, match="expired"):
        directory.redeem_invite_code(person(directory, "bo"), code.code)


def test_institution_summaries_count_members_only(directory):
    person(directory, "head", "north", SCHOOL_ADMIN)
    person(directory, "tolu", "north", TEACHER)
    person(directory, "ada", "north")
    directory.request_to_join(person(directory, "bo"), "north")

    summaries = {
        item.institution_id: item for item in directory.institution_summaries()
    }
    north = summaries["north"]

    assert (north.students, north.teachers, north.school_admins) == (1, 1, 1)
    assert north.pending_requests == 1
    assert summaries["south"].students == 0
    assert summaries["tinsel_independent"].kind == "independent"


def test_accounts_by_email_ignores_case(directory):
    account = person(directory, "ada")

    assert [a.account_id for a in directory.accounts_by_email("ADA@x.test")] == [
        account
    ]
    assert directory.accounts_by_email("") == []
