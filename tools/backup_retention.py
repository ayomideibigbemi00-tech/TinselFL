"""Which backup releases to delete: keep 14 daily, 8 weekly, 12 monthly.

Reads release tags (one per line) on stdin and prints the tags to delete.
Only tags shaped ``backup-YYYYMMDD-HHMMSS`` are considered; anything else in
the backup repository is left alone.

- daily: the newest backup of each of the 14 most recent days that have one
- weekly: the newest of each of the 8 most recent ISO weeks
- monthly: the newest of each of the 12 most recent months

A backup kept by any rule stays. The newest backup always stays.

    gh release list ... | python tools/backup_retention.py
"""

from __future__ import annotations

import re
import sys
from datetime import datetime

TAG = re.compile(r"backup-(\d{8}-\d{6})")
DAILY = 14
WEEKLY = 8
MONTHLY = 12


def _keep_newest_per(stamps: list[datetime], period, count: int) -> set[datetime]:
    kept: dict[object, datetime] = {}

    for stamp in sorted(stamps, reverse=True):
        key = period(stamp)

        if key not in kept:
            if len(kept) == count:
                break

            kept[key] = stamp

    return set(kept.values())


def to_delete(
    tags: list[str], *, daily: int = DAILY, weekly: int = WEEKLY, monthly: int = MONTHLY
) -> list[str]:
    by_stamp: dict[datetime, list[str]] = {}

    for tag in tags:
        match = TAG.fullmatch(tag.strip())

        if not match:
            continue

        try:
            stamp = datetime.strptime(match.group(1), "%Y%m%d-%H%M%S")
        except ValueError:
            continue

        by_stamp.setdefault(stamp, []).append(tag.strip())

    stamps = list(by_stamp)

    if not stamps:
        return []

    keep = {max(stamps)}
    keep |= _keep_newest_per(stamps, lambda s: s.date(), daily)
    keep |= _keep_newest_per(stamps, lambda s: s.isocalendar()[:2], weekly)
    keep |= _keep_newest_per(stamps, lambda s: (s.year, s.month), monthly)

    return sorted(
        tag for stamp in stamps if stamp not in keep for tag in by_stamp[stamp]
    )


def main() -> int:
    for tag in to_delete(sys.stdin.read().split()):
        print(tag)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
