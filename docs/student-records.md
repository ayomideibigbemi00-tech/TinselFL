# Student records: who looked, and deleting them

Status: **built (December 2026).**

## The audit log

Each school's own database has an `audit_log` table (`tinsel_edu.audit_log`).
An entry says who acted, in which role, what they did, to which student, when.

| Recorded | When |
|---|---|
| Views | a student's page, a class report, the student list or join requests |
| Changes | join request approved or declined; class confirmed, declined or set; student suspended, reinstated or deleted |

- **School admins** read it at **School > Activity log**, and from a student's
  page ("Who has viewed or changed this record"). Teachers, students, other
  schools and Tinsel admins cannot.
- **A view that cannot be recorded is not shown**: the request fails instead.
- A change is recorded straight after it is made. The two are in different
  databases, so if that write fails the request shows an error although the
  change was made. Deletion is the exception: the records and the entry are
  saved together or not at all.
- **Entries can be added, never changed or removed.** Database triggers refuse
  it. Someone with the database file itself could still alter it.
- **No names are stored**, only IDs, looked up when the log is read. The
  student's is their membership ID, which means nobody once they are deleted.

Not recorded: students using their own record; class totals and the school
overview (counts only); question reports (staff see the class, not the
student); joining with an invite code; anyone reading the database files
directly on the server.

## Deleting a student from a school

**Students > Delete data** (school admins only; they type the student's name to
confirm). It removes, for good:

- every answer, the mastery evidence made from them, finished lessons, and
  question reports, including the student's notes;
- their membership of the school and their class.

It keeps the student's Tinsel account and their independent learning, which are
not the school's, and the audit log. A student who joins again starts from
nothing.

The student is locked out first and their membership goes last. If anything
fails part-way they are still listed, as suspended, and the admin can press
Delete again.

## Deleting a student everywhere

For "delete everything you have about me". On the server:

1. In Clerk (Dashboard > Users), delete the person. Otherwise their next visit
   makes a new, empty account.
2. See what would go, then delete:

   ```
   cd ~/TinselFL && workon <virtualenv>
   python -m tinsel_edu.student_deletion account --email ada@example.com
   python -m tinsel_edu.student_deletion account --email ada@example.com --yes-delete
   ```

This deletes their records in every school and Tinsel Independent, then their
name, email and account. Accounts with a staff role are refused.

## Copies

| Copy | What happens |
|---|---|
| Live databases | deleted at once, and overwritten on disk |
| Copies on the server (before upgrades, set aside by a restore) | deleted at once; one that cannot be opened is reported |
| Encrypted nightly backups | cannot be edited; each expires within about 12 months, and a restore deletes the student again (`docs/backups.md`) |
| Server log | names no students by design; not searched |

So the honest promise is: **gone from Tinsel at once, gone from encrypted
backups within about a year, and never brought back by a restore.**

## Adding a table about learners

Add it to `LEARNER_TABLES` in `tinsel_edu/student_deletion.py`. A test fails if
an institution table with a `learner_id` column is missing there. A new page
that shows staff a named student should call `student_records.record`.
