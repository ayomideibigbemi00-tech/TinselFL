# Tinsel Independent schemes of work

One scheme of work per subject per class, JSS1 to SS3, for Tinsel Independent
(learners without a school). Each file is plain text in the layout Nigerian
schools use, so it goes through the same upload and split as a school's own
scheme ([docs/curriculum-upload.md](../../docs/curriculum-upload.md)): paste it
or upload the `.txt` file, check the split, and confirm.

To load them all into Tinsel Independent at once, run
`python -m tinsel_edu.scheme_library import --skip-subject mathematics` from
the repository folder (why Mathematics is skipped: see the upload doc).

Status: **draft**. Topic lists, gathered and checked on 12 December 2026, in
Tinsel's own words. No lessons or questions are in these files; those are
generated (or reused from the Mathematics bundles) after an upload is
confirmed. A subject teacher's review is welcome but not required.

## What is here

| Class | Subjects |
| --- | --- |
| JSS1, JSS2, JSS3 | 12 each: English Studies, Mathematics, Intermediate Science, Digital Technologies, Social and Citizenship Studies, Nigerian History, Business Studies, Physical and Health Education, Cultural and Creative Arts, Christian Religious Studies, Islamic Religious Studies, French |
| SS1, SS2, SS3 | 23 each: English Language, Mathematics, Citizenship and Heritage Studies, Digital Technologies, Biology, Chemistry, Physics, Agricultural Science, Further Mathematics, Food and Nutrition, Geography, Technical Drawing, Government, Economics, Commerce, Financial Accounting, Marketing, Literature in English, Nigerian History, Christian Religious Studies, Islamic Religious Studies, Visual Arts, French |

105 files in all. The subject list is the 2025 NERDC one (the "unified"
schemes). Senior secondary subjects keep their WAEC and NECO names.

Not written yet: Hausa, Igbo, Yoruba and Arabic (need native-speaker or
language-teacher sources), Catering Craft Practice, and the six trade subjects
(Solar Photovoltaic Installation and Maintenance, Fashion Design and Garment
Making, Livestock Farming, Beauty and Cosmetology, Computer Hardware and GSM
Repairs, Horticulture and Crop Production). Older-curriculum subjects that some
schools still teach (Basic Science, Basic Technology, Social Studies, Civic
Education, Computer Studies, Agricultural Science and Home Economics in JSS)
are not written either; their topics are compared in each `SOURCES.md`.

## Layout of a file

```
SS 1 PHYSICS

FIRST TERM
Week 1: Topic title; subtopic; subtopic
...
Week 9: Revision
Week 10: Examination
```

- The first line names the class and subject; the term headings follow.
- Each teaching week is one topic. Text after the first `;` is subtopics.
- Revision and examination weeks are kept apart as no-teaching weeks.
- SS3 has two terms (the third is the WASSCE). JSS3's third term is short
  because of the BECE.
- Topic titles are unique within a term, because they are what a learner sees
  and what generation is keyed on.

## Sources and checks

Every class folder has a `SOURCES.md`: the sources used, the licence position,
and a per-subject coverage check against at least two sources, with the topics
one source has and the other doesn't and the known gaps. No source states a
licence, so only facts (which topics are taught when) are taken; no wording is
copied.

`tests/scheme_import/test_scheme_library.py` runs every file through the
upload importer and fails on any split issue, a wrong class or subject, a
missing term, fewer than six topics in a term, a repeated topic title, or a
file missing from its `SOURCES.md`.
