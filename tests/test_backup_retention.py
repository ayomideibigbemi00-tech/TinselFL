"""Which old backups the nightly job removes."""

from datetime import datetime, timedelta

from tools.backup_retention import to_delete


def _tag(stamp: datetime) -> str:
    return stamp.strftime("backup-%Y%m%d-%H%M%S")


def test_a_year_of_nightly_backups_keeps_daily_weekly_and_monthly():
    start = datetime(2026, 1, 1, 1, 0, 0)
    tags = [_tag(start + timedelta(days=day)) for day in range(400)]

    deleted = set(to_delete(tags))
    kept = sorted(set(tags) - deleted)

    # Newest 14 days are all kept.
    assert set(tags[-14:]) <= set(kept)
    # At most 14 + 8 + 12 survive (rules overlap, so fewer).
    assert 20 <= len(kept) <= 34
    # The oldest kept backup is about a year old (12 monthly copies).
    oldest = datetime.strptime(kept[0], "backup-%Y%m%d-%H%M%S")
    assert (start + timedelta(days=399) - oldest).days > 300


def test_several_backups_on_one_day_keep_the_newest_of_that_day():
    tags = [
        "backup-20261213-010000",
        "backup-20261213-090000",
        "backup-20261213-180000",
    ]

    assert to_delete(tags) == ["backup-20261213-010000", "backup-20261213-090000"]


def test_other_tags_are_never_touched():
    tags = ["v1.0", "backup-latest", "backup-20261399-010000", "notes"]

    assert to_delete(tags) == []


def test_few_backups_are_all_kept():
    tags = [_tag(datetime(2026, 12, day, 1)) for day in range(1, 6)]

    assert to_delete(tags) == []
