# Tinsel Independent curriculum roadmap

Tinsel Independent serves learners without a school, starting in Nigeria. Its
curriculum follows the NERDC subject offerings for secondary school, JSS1 to
SSS3, as published by the Federal Ministry of Education in September 2025.
Primary school is out of scope for now and can be added later if needed.

A bundle is one subject for one class, such as `nerdc/jss1-mathematics`. Every
bundle uses the format in [README.md](README.md) and passes the same validator.
Bundles are built in batches, each delivered as one pull request.

Status key:

- **Draft**: in the repository, AI-drafted, awaiting review by a subject teacher.
- **Reviewed**: a qualified teacher has reviewed it, and `status` is set to
  `reviewed`.
- **Planned**: will be built through the standard pipeline, in the batch shown.
- **Deferred**: will be built, but needs something we do not have yet, named in
  the "Needs" column. Deferred does not mean dropped.

Update this file in the same pull request that adds or changes a bundle.

## Source alignment

The detailed 2025 revised subject documents were not public when this roadmap
was written. Bundles align to the established NERDC themes for each subject.
Each concept records its alignment, so it can be re-mapped when the revised
documents are published. WAEC and NECO will first examine the revised
curriculum in 2028.

## Junior secondary (JSS1–JSS3)

| Subject | JSS1 | JSS2 | JSS3 | Needs |
| --- | --- | --- | --- | --- |
| Mathematics | Draft (coverage: [COVERAGE.md](nerdc/jss1-mathematics/COVERAGE.md)) | Planned, batch 4 | Planned, batch 6 | |
| English Studies | Planned, batch 2 | Planned, batch 4 | Planned, batch 6 | Writing and composition skills are deferred until a review feature exists |
| Intermediate Science | Planned, batch 2 | Planned, batch 4 | Planned, batch 6 | |
| Social and Citizenship Studies | Planned, batch 3 | Planned, batch 5 | Planned, batch 7 | |
| Nigerian History | Planned, batch 3 | Planned, batch 5 | Planned, batch 7 | |
| Digital Technologies | Planned, batch 3 | Planned, batch 5 | Planned, batch 7 | |
| Business Studies | Planned, batch 3 | Planned, batch 5 | Planned, batch 7 | |
| Physical and Health Education | Planned, batch 3 (theory) | Planned, batch 5 (theory) | Planned, batch 7 (theory) | Practical skills deferred |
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
| General Mathematics | Core | Planned, batch 8 | Planned, batch 10 | Planned, batch 12 | |
| English Language | Core | Planned, batch 8 | Planned, batch 10 | Planned, batch 12 | Essay writing deferred |
| Citizenship and Heritage Studies | Core | Planned, batch 8 | Planned, batch 10 | Planned, batch 12 | |
| Digital Technologies | Core | Planned, batch 8 | Planned, batch 10 | Planned, batch 12 | |
| Trade subject (one of six) | Core | Deferred | Deferred | Deferred | Practical assessment |
| Biology | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | Diagrams in content |
| Chemistry | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Physics | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | Diagrams in content |
| Further Mathematics | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Agriculture | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Geography | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | Maps in content |
| Physical Education | Science | Planned, batch 9 (theory) | Planned, batch 11 (theory) | Planned, batch 13 (theory) | Practical skills deferred |
| Health Education | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Foods and Nutrition | Science | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Technical Drawing | Science | Deferred | Deferred | Deferred | Review of drawings |
| Economics | Business | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Accounting | Business | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Commerce | Business | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Marketing | Business | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Government | Humanities | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Nigerian History | Humanities | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
| Literature in English | Humanities | Deferred | Deferred | Deferred | Licensing for set texts; essay marking |
| Home Management | Humanities | Planned, batch 9 | Planned, batch 11 | Planned, batch 13 | |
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

Batch numbers show the order, not dates. Batches can be reordered if learner
demand points elsewhere.
