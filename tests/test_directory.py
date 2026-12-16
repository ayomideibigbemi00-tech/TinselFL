"""Tests for the platform directory: schools, accounts and memberships."""

import pytest

from tinsel_edu.directory import (
    ACTIVE,
    INDEPENDENT_INSTITUTION_ID,
    PENDING,
    REJECTED,
    SCHOOL_ADMIN,
    STUDENT,
    SUSPENDED,
    TEACHER,
    Directory,
    DirectoryError,
)


@pytest.fixture
def directory(tmp_path):
    directory = Directory(tmp_path / "directory.db", tmp_path / "institutions")
    directory.initialize()
    return directory


def account(directory, name):
    return directory.sign_in("test", name, account_id=name)


def test_initialize_creates_independent_institution_and_its_database(directory):
    institution = directory.get_institution(INDEPENDENT_INSTITUTION_ID)

    assert institution.kind == "independent"
    assert institution.status == ACTIVE
    assert directory.institution_database(
        INDEPENDENT_INSTITUTION_ID
    ).database_path.exists()


def test_initialize_is_idempotent(directory):
    directory.initialize()

    assert len(directory.list_institutions()) == 1


def test_first_sign_in_creates_account_with_independent_membership(directory):
    created = directory.sign_in("clerk", "user_abc", "Ada", "ada@example.com")

    memberships = directory.memberships(created.account_id)

    assert created.display_name == "Ada"
    assert not created.is_platform_admin
    assert [(m.institution_id, m.role, m.status) for m in memberships] == [
        (INDEPENDENT_INSTITUTION_ID, STUDENT, ACTIVE)
    ]


def test_repeat_sign_in_returns_same_account(directory):
    first = directory.sign_in("clerk", "user_abc")
    second = directory.sign_in("clerk", "user_abc")

    assert first == second
    assert len(directory.memberships(first.account_id)) == 1


def test_same_subject_from_different_providers_are_different_accounts(directory):
    clerk = directory.sign_in("clerk", "same")
    development = directory.sign_in("development", "same")

    assert clerk.account_id != development.account_id


def test_blank_provider_or_subject_is_rejected(directory):
    with pytest.raises(DirectoryError):
        directory.sign_in("clerk", "  ")


def test_school_application_waits_for_tinsel_admin(directory):
    applicant = account(directory, "head")
    school = directory.apply_for_school("head", "greenfield", "Greenfield College")

    assert school.status == PENDING
    assert directory.active_membership(applicant.account_id, "greenfield") is None

    with pytest.raises(PermissionError):
        directory.approve_school("greenfield", approved_by="head")

    account(directory, "tinsel_staff")
    directory.make_platform_admin("tinsel_staff")
    approved = directory.approve_school("greenfield", approved_by="tinsel_staff")

    assert approved.status == ACTIVE
    assert directory.active_membership("head", "greenfield").role == SCHOOL_ADMIN
    assert directory.institution_database("greenfield").database_path.exists()


def test_school_ids_are_validated_and_unique(directory):
    with pytest.raises(ValueError):
        directory.create_school("../escape", "Bad")

    directory.create_school("greenfield", "Greenfield")

    with pytest.raises(DirectoryError):
        directory.create_school("greenfield", "Greenfield again")


def test_suspended_school_grants_no_access(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "ada")
    directory.add_member("ada", "greenfield", STUDENT)

    directory.set_institution_status("greenfield", SUSPENDED)

    assert directory.active_membership("ada", "greenfield") is None


def test_independent_institution_cannot_change_status(directory):
    with pytest.raises(DirectoryError):
        directory.set_institution_status(INDEPENDENT_INSTITUTION_ID, SUSPENDED)


def test_active_membership_returns_most_privileged_role(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "ms_bello")
    directory.add_member("ms_bello", "greenfield", STUDENT)
    directory.add_member("ms_bello", "greenfield", TEACHER)

    assert directory.active_membership("ms_bello", "greenfield").role == TEACHER


def test_join_request_is_pending_until_a_teacher_approves(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "ada")
    account(directory, "ms_bello")
    directory.add_member("ms_bello", "greenfield", TEACHER)

    request = directory.request_to_join("ada", "greenfield")

    assert request.status == PENDING
    assert directory.active_membership("ada", "greenfield") is None
    assert directory.active_membership("ada", INDEPENDENT_INSTITUTION_ID) is not None
    assert directory.pending_requests("greenfield") == [request]

    approved = directory.decide_request(request.membership_id, True, "ms_bello")

    assert approved.status == ACTIVE
    assert directory.active_membership("ada", "greenfield").role == STUDENT
    assert directory.pending_requests("greenfield") == []


def test_join_request_can_be_rejected_once(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "ada")
    account(directory, "ms_bello")
    directory.add_member("ms_bello", "greenfield", TEACHER)
    request = directory.request_to_join("ada", "greenfield")

    rejected = directory.decide_request(request.membership_id, False, "ms_bello")

    assert rejected.status == REJECTED

    with pytest.raises(DirectoryError):
        directory.decide_request(request.membership_id, True, "ms_bello")


def test_students_and_outsiders_cannot_decide_requests(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    directory.create_school("riverside", "Riverside", ACTIVE)
    for name in ("ada", "classmate", "other_teacher"):
        account(directory, name)
    directory.add_member("classmate", "greenfield", STUDENT)
    directory.add_member("other_teacher", "riverside", TEACHER)
    request = directory.request_to_join("ada", "greenfield")

    for decider in ("classmate", "other_teacher", "ada"):
        with pytest.raises(PermissionError):
            directory.decide_request(request.membership_id, True, decider)


def test_cannot_request_to_join_pending_school_or_independent(directory):
    directory.create_school("greenfield", "Greenfield")
    account(directory, "ada")

    for institution_id in ("greenfield", INDEPENDENT_INSTITUTION_ID):
        with pytest.raises(DirectoryError):
            directory.request_to_join("ada", institution_id)


def test_invite_code_makes_redeemer_an_active_member(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "ms_bello")
    account(directory, "ada")
    directory.add_member("ms_bello", "greenfield", TEACHER)

    invite = directory.create_invite_code("greenfield", STUDENT, "ms_bello")
    membership = directory.redeem_invite_code("ada", invite.code.lower())

    assert membership.status == ACTIVE
    assert membership.role == STUDENT
    assert directory.active_membership("ada", "greenfield") is not None


def test_invite_code_activates_a_pending_request(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "ms_bello")
    account(directory, "ada")
    directory.add_member("ms_bello", "greenfield", TEACHER)
    request = directory.request_to_join("ada", "greenfield")

    invite = directory.create_invite_code("greenfield", STUDENT, "ms_bello")
    membership = directory.redeem_invite_code("ada", invite.code)

    assert membership.membership_id == request.membership_id
    assert membership.status == ACTIVE


def test_invite_code_permissions(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    for name in ("ms_bello", "principal", "ada"):
        account(directory, name)
    directory.add_member("ms_bello", "greenfield", TEACHER)
    directory.add_member("principal", "greenfield", SCHOOL_ADMIN)
    directory.add_member("ada", "greenfield", STUDENT)

    with pytest.raises(PermissionError):
        directory.create_invite_code("greenfield", TEACHER, "ms_bello")

    with pytest.raises(PermissionError):
        directory.create_invite_code("greenfield", STUDENT, "ada")

    assert directory.create_invite_code("greenfield", TEACHER, "principal").role == (
        TEACHER
    )

    with pytest.raises(DirectoryError):
        directory.create_invite_code("greenfield", SCHOOL_ADMIN, "principal")


def test_no_invite_codes_for_independent(directory):
    account(directory, "tinsel_staff")
    directory.make_platform_admin("tinsel_staff")

    with pytest.raises(DirectoryError):
        directory.create_invite_code(
            INDEPENDENT_INSTITUTION_ID, STUDENT, "tinsel_staff"
        )


def test_invite_code_limits(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    for name in ("principal", "ada", "bola"):
        account(directory, name)
    directory.add_member("principal", "greenfield", SCHOOL_ADMIN)
    invite = directory.create_invite_code(
        "greenfield", STUDENT, "principal", max_uses=1
    )

    directory.redeem_invite_code("ada", invite.code)

    with pytest.raises(DirectoryError, match="no uses left"):
        directory.redeem_invite_code("bola", invite.code)

    with pytest.raises(DirectoryError, match="not recognised"):
        directory.redeem_invite_code("bola", "NOPE-NOPE")


def test_expired_invite_code_is_refused(directory, monkeypatch):
    from tinsel_edu import directory as directory_module

    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "principal")
    account(directory, "ada")
    directory.add_member("principal", "greenfield", SCHOOL_ADMIN)
    invite = directory.create_invite_code("greenfield", STUDENT, "principal")

    later = invite.expires_at + 1
    monkeypatch.setattr(directory_module, "_now", lambda: later)

    with pytest.raises(DirectoryError, match="expired"):
        directory.redeem_invite_code("ada", invite.code)


def test_redeeming_twice_is_refused(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "principal")
    account(directory, "ada")
    directory.add_member("principal", "greenfield", SCHOOL_ADMIN)
    invite = directory.create_invite_code("greenfield", STUDENT, "principal")
    directory.redeem_invite_code("ada", invite.code)

    with pytest.raises(DirectoryError, match="already a member"):
        directory.redeem_invite_code("ada", invite.code)


def test_learner_can_set_their_name(directory):
    account(directory, "ada")

    updated = directory.set_display_name("ada", "  Ada   Obi ")

    assert updated.display_name == "Ada Obi"

    with pytest.raises(DirectoryError):
        directory.set_display_name("ada", "   ")


def test_provider_name_fills_a_missing_name_but_never_overwrites(directory):
    created = directory.sign_in("clerk", "user_1")
    assert created.display_name == ""

    filled = directory.sign_in("clerk", "user_1", display_name="Ada Obi")
    assert filled.display_name == "Ada Obi"

    directory.set_display_name(created.account_id, "Ada")
    again = directory.sign_in("clerk", "user_1", display_name="Ada Obi")
    assert again.display_name == "Ada"


def test_overlong_provider_name_is_capped_not_rejected(directory):
    created = directory.sign_in("clerk", "user_2")
    filled = directory.sign_in("clerk", "user_2", display_name="A" * 200)
    fresh = directory.sign_in("clerk", "user_3", display_name="  Bola   " + "B" * 200)

    assert created.display_name == ""
    assert len(filled.display_name) == 80
    assert fresh.display_name.startswith("Bola B")
    assert len(fresh.display_name) == 80


def test_concurrent_first_sign_in_returns_one_account(directory):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [
            pool.submit(directory.sign_in, "clerk", "race_user", "Ada Obi")
            for _ in range(6)
        ]
        accounts = [future.result() for future in futures]

    assert len({item.account_id for item in accounts}) == 1


def test_concurrent_invite_code_redemption_enforces_max_uses(directory):
    from concurrent.futures import ThreadPoolExecutor

    directory.create_school("greenfield", "Greenfield", ACTIVE)
    account(directory, "principal")
    directory.add_member("principal", "greenfield", SCHOOL_ADMIN)
    learners = [f"learner_{i}" for i in range(6)]
    for learner in learners:
        account(directory, learner)

    invite = directory.create_invite_code(
        "greenfield", TEACHER, "principal", max_uses=1
    )

    def attempt(learner_id: str) -> bool:
        try:
            directory.redeem_invite_code(learner_id, invite.code)
            return True
        except DirectoryError:
            return False

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(attempt, learners))

    assert outcomes.count(True) == 1
    assert outcomes.count(False) == 5


def test_rejected_membership_cannot_be_reactivated_by_invite_code(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    for name in ("principal", "ada"):
        account(directory, name)
    directory.add_member("principal", "greenfield", SCHOOL_ADMIN)
    pending = directory.request_to_join("ada", "greenfield")
    directory.decide_request(
        pending.membership_id, approve=False, decided_by="principal"
    )
    invite = directory.create_invite_code("greenfield", STUDENT, "principal")

    with pytest.raises(DirectoryError, match="declined"):
        directory.redeem_invite_code("ada", invite.code)


def test_teacher_cannot_approve_non_student_membership_request(directory):
    directory.create_school("greenfield", "Greenfield", ACTIVE)
    for name in ("teacher", "applicant"):
        account(directory, name)
    directory.add_member("teacher", "greenfield", TEACHER)
    pending_teacher = directory.add_member("applicant", "greenfield", TEACHER, PENDING)

    with pytest.raises(PermissionError, match="school admin"):
        directory.decide_request(
            pending_teacher.membership_id, approve=True, decided_by="teacher"
        )
