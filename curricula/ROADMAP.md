# Tinsel Independent curriculum roadmap

Tinsel Independent serves learners without a school, starting in Nigeria. Its
curriculum follows the NERDC subject offerings for secondary school, JSS1 to
SSS3, as published by the Federal Ministry of Education in September 2025.
Primary school is out of scope for now and can be added later if needed.

A bundle is one subject for one class, such as `nerdc/jss1-mathematics`. Every
bundle uses the format in [README.md](README.md) and passes the same validator.
Bundles are built one subject at a time, through every class from JSS1 to SSS3,
so prerequisites can link across classes. Each class (or pair of classes) is
delivered as one pull request with its own `COVERAGE.md`.

## Build order (agreed with E, 9 December 2026)

1. Mathematics: JSS1, JSS2, JSS3, then General Mathematics SSS1, SSS2, SSS3.
2. English: English Studies JSS1–JSS3, then English Language SSS1–SSS3.
3. Sciences: Intermediate Science JSS1–JSS3, then Biology, Chemistry and
   Physics SSS1–SSS3.
4. Further Mathematics SSS1–SSS3.
5. Civic and social subjects: Social and Citizenship Studies and Nigerian
   History (JSS), Citizenship and Heritage Studies (SSS), Government.
6. Digital Technologies JSS1–SSS3.
7. Business subjects: Business Studies (JSS), then Economics, Accounting,
   Commerce and Marketing (SSS).
8. The other SSS electives: Agriculture, Geography, Health Education, Physical
   Education (theory), Foods and Nutrition, Home Management.
9. Physical and Health Education (JSS, theory).
10. Deferred subjects, once what they need exists.

The order can change if learner demand points elsewhere.

Status key:

- **Draft**: in the repository, AI-drafted, awaiting review by a subject teacher.
- **Reviewed**: a qualified teacher has reviewed it, and `status` is set to
  `reviewed`.
- **Planned**: will be built through the standard pipeline, at the step shown in the build order.
- **Deferred**: will be built, but needs something we do not have yet, named in
  the "Needs" column. Deferred does not mean dropped.

Update this file in the same pull request that adds or changes a bundle.

## Schemes of work for every subject

Before bundles exist, every subject has a topic-level scheme of work for each
class in [schemes/](schemes/README.md) (JSS1 to SS3, 105 files, added 12
December 2026). They go through the school curriculum upload, so content can
be generated a few topics at a time; the step order below still applies to
hand-built, reviewed bundles.

## Source alignment

The detailed 2025 revised subject documents were not public when this roadmap
was written. Bundles align to the established NERDC themes for each subject.
Each concept records its alignment, so it can be re-mapped when the revised
documents are published. WAEC and NECO will first examine the revised
curriculum in 2028.

## Junior secondary (JSS1–JSS3)

| Subject | JSS1 | JSS2 | JSS3 | Needs |
| --- | --- | --- | --- | --- |
| Mathematics | Draft (coverage: [COVERAGE.md](nerdc/jss1-mathematics/COVERAGE.md)) | Draft (coverage: [COVERAGE.md](nerdc/jss2-mathematics/COVERAGE.md)) | Draft (coverage: [COVERAGE.md](nerdc/jss3-mathematics/COVERAGE.md)) | |
| English Studies | Planned, step 2 | Planned, step 2 | Planned, step 2 | Writing and composition skills are deferred until a review feature exists |
| Intermediate Science | Planned, step 3 | Planned, step 3 | Planned, step 3 | |
| Social and Citizenship Studies | Planned, step 5 | Planned, step 5 | Planned, step 5 | |
| Nigerian History | Planned, step 5 | Planned, step 5 | Planned, step 5 | |
| Digital Technologies | Planned, step 6 | Planned, step 6 | Planned, step 6 | |
| Business Studies | Planned, step 7 | Planned, step 7 | Planned, step 7 | |
| Physical and Health Education | Planned, step 9 (theory) | Planned, step 9 (theory) | Planned, step 9 (theory) | Practical skills deferred |
| Cultural and Creative Arts | Deferred | Deferred | Deferred | Teacher review of creative work |
| Nigerian language: Hausa | Deferred | Deferred | Deferred | Native-speaker authors and reviewers |
| Nigerian language: Igbo | Deferred | Deferred | Deferred | Native-speaker authors and reviewers |
| Nigerian language: Yoruba | Deferred | Deferred | Deferred | Native-speaker authors and reviewers |
| Christian Religious Studies | Deferred | Deferred | Deferred | Reviewers from the faith community |
| Islamic Studies | Deferred | Deferred | Deferred | Reviewers from the faith community |
| French (optional) | Deferred | Deferred | Deferred | Language reviewer |
| Arabic (optional) | Deferred | Deferred | Deferred | Language reviewer |
| Trade subject (one of the six below) | Deferred | Deferred | Deferred | Practical assessment; theory parts can go earlier |

The six trade subjects are Solar Photovoltaic Installation and Maintenance,
Fashion Design and Garment Making, Livestock Farming, Beauty and Cosmetology,
Computer Hardware and GSM Repairs, and Horticulture and Crop Production. Each one
runs as a separate bundle per class from JSS1 to SSS3.

## Senior secondary (SSS1–SSS3)

The core compulsory subjects come first, then the electives.

| Subject | Group | SSS1 | SSS2 | SSS3 | Needs |
| --- | --- | --- | --- | --- | --- |
| General Mathematics | Core | Draft (coverage: [COVERAGE.md](nerdc/sss1-mathematics/COVERAGE.md)) | Draft (coverage: [COVERAGE.md](nerdc/sss2-mathematics/COVERAGE.md)) | Draft (coverage: [COVERAGE.md](nerdc/sss3-mathematics/COVERAGE.md)) | |
| English Language | Core | Planned, step 2 | Planned, step 2 | Planned, step 2 | Essay writing deferred |
| Citizenship and Heritage Studies | Core | Planned, step 5 | Planned, step 5 | Planned, step 5 | |
| Digital Technologies | Core | Planned, step 6 | Planned, step 6 | Planned, step 6 | |
| Trade subject (one of six) | Core | Deferred | Deferred | Deferred | Practical assessment |
| Biology | Science | Planned, step 3 | Planned, step 3 | Planned, step 3 | Diagrams in content |
| Chemistry | Science | Planned, step 3 | Planned, step 3 | Planned, step 3 | |
| Physics | Science | Planned, step 3 | Planned, step 3 | Planned, step 3 | Diagrams in content |
| Further Mathematics | Science | Planned, step 4 | Planned, step 4 | Planned, step 4 | |
| Agriculture | Science | Planned, step 8 | Planned, step 8 | Planned, step 8 | |
| Geography | Science | Planned, step 8 | Planned, step 8 | Planned, step 8 | Maps in content |
| Physical Education | Science | Planned, step 8 (theory) | Planned, step 8 (theory) | Planned, step 8 (theory) | Practical skills deferred |
| Health Education | Science | Planned, step 8 | Planned, step 8 | Planned, step 8 | |
| Foods and Nutrition | Science | Planned, step 8 | Planned, step 8 | Planned, step 8 | |
| Technical Drawing | Science | Deferred | Deferred | Deferred | Review of drawings |
| Economics | Business | Planned, step 7 | Planned, step 7 | Planned, step 7 | |
| Accounting | Business | Planned, step 7 | Planned, step 7 | Planned, step 7 | |
| Commerce | Business | Planned, step 7 | Planned, step 7 | Planned, step 7 | |
| Marketing | Business | Planned, step 7 | Planned, step 7 | Planned, step 7 | |
| Government | Humanities | Planned, step 5 | Planned, step 5 | Planned, step 5 | |
| Nigerian History | Humanities | Planned, step 5 | Planned, step 5 | Planned, step 5 | |
| Literature in English | Humanities | Deferred | Deferred | Deferred | Licensing for set texts; essay marking |
| Home Management | Humanities | Planned, step 8 | Planned, step 8 | Planned, step 8 | |
| Catering Craft | Humanities | Deferred | Deferred | Deferred | Practical assessment |
| Visual Arts | Humanities | Deferred | Deferred | Deferred | Teacher review of creative work |
| Music | Humanities | Deferred | Deferred | Deferred | Audio content; teacher review |
| Christian Religious Studies | Humanities | Deferred | Deferred | Deferred | Reviewers from the faith community |
| Islamic Studies | Humanities | Deferred | Deferred | Deferred | Reviewers from the faith community |
| Nigerian language (Hausa, Igbo, Yoruba) | Humanities | Deferred | Deferred | Deferred | Native-speaker authors and reviewers |
| French | Humanities | Deferred | Deferred | Deferred | Language reviewer |
| Arabic | Humanities | Deferred | Deferred | Deferred | Language reviewer |

## What unblocks the deferred subjects

1. **A teacher review flow.** This gives teachers a way to mark open answers
   (essays, drawings, creative work) and to review drafted bundles. Teacher
   approval stays optional, never a bottleneck, so it can unblock these
   subjects without slowing down the others.
2. **Images and audio in lessons and questions.** Geometry, science diagrams,
   maps and music need them. The current model holds text only.
3. **Qualified authors or reviewers** for languages and religious studies.

Step numbers refer to the build order above. They show order, not dates.
