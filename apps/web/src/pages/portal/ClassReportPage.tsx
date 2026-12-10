import { useCallback, useMemo, useState } from "react";
import { Link, useParams } from "react-router";

import type { Band, ClassConcept, ClassLevel, ConceptGap } from "../../api/types";
import { BandBar } from "../../components/BandBar";
import { BAND_LABEL } from "../../lib/bands";
import { CLASS_LABEL, CLASS_LEVELS } from "../../lib/classes";
import { sinceLabel } from "../../lib/time";
import { isSchoolStaff, useLearner } from "../../session/learner";
import { NotStaff } from "./TeachPage";
import { useLoad } from "./useLoad";

/** One class: who needs help, the hardest concepts, gaps, and a band grid. */
export function ClassReportPage() {
  const { classLevel = "" } = useParams();
  const { api, role, institutionId } = useLearner();
  const staff = isSchoolStaff(role, institutionId);
  const known = (CLASS_LEVELS as string[]).includes(classLevel);
  const load = useCallback(
    () => api.classReport(classLevel as ClassLevel),
    [api, classLevel],
  );
  const { data: report, error } = useLoad(load, staff && known);
  const [startedOnly, setStartedOnly] = useState(true);

  const concepts = useMemo(() => {
    if (!report) {
      return [];
    }

    return startedOnly
      ? report.concepts.filter((concept) =>
          report.students.some(
            (student) => student.bands[concept.concept_id] !== "not_started",
          ),
        )
      : report.concepts;
  }, [report, startedOnly]);

  if (!staff) {
    return <NotStaff />;
  }

  const label = known ? CLASS_LABEL[classLevel as ClassLevel] : classLevel;
  const attention = report?.students.filter((student) => student.needs_attention) ?? [];
  const names = new Map(report?.concepts.map((item) => [item.concept_id, item.name]));

  return (
    <main className="page">
      <Link to="/teach" className="back-link">
        ← All classes
      </Link>
      <div className="page-head">
        <h1>{label}</h1>
        {report && (
          <p className="muted">
            {report.students.length}{" "}
            {report.students.length === 1 ? "student" : "students"} ·{" "}
            {report.active_this_week} active this week
          </p>
        )}
      </div>

      {(error || !known) && (
        <div className="notice notice-error" role="alert">
          {error ?? "That class doesn't exist."}
        </div>
      )}

      {!report && !error && known && <p className="muted">Loading…</p>}

      {report && report.students.length === 0 && (
        <div className="card">
          <p className="muted">No students in this class yet.</p>
        </div>
      )}

      {report && report.students.length > 0 && (
        <>
          <section className="card" aria-labelledby="overall-heading">
            <h2 id="overall-heading">The class at a glance</h2>
            <p className="muted">Every student on every {label} concept.</p>
            <BandBar counts={report.band_totals} />
          </section>

          <div className="two-up">
            <GapCard
              id="weak-heading"
              title="Concepts the class finds hardest"
              empty="Nobody is in “needs work” on a concept yet."
              hint="Students in “needs work” on each."
              gaps={report.weak_concepts}
            />
            <GapCard
              id="missing-heading"
              title="Foundations to revisit"
              empty="No missing foundations found yet."
              hint="Earlier concepts these students are not secure on, under the ones they are stuck on."
              gaps={report.missing_prerequisites}
            />
          </div>

          <section className="card" aria-labelledby="students-heading">
            <div className="card-head">
              <h2 id="students-heading">Students</h2>
              {attention.length > 0 && (
                <span className="warn-tag">{attention.length} need attention</span>
              )}
            </div>
            <ul className="concept-list">
              {report.students.map((student) => (
                <li key={student.membership_id}>
                  <Link
                    to={`/teach/students/${student.membership_id}`}
                    className="concept-row student-row"
                  >
                    <span className="concept-row-main">
                      <span className="concept-row-name">{student.display_name}</span>
                      <span className="muted">
                        {sinceLabel(student.last_answer_at)}
                        {student.awaiting_confirmation && " · class not confirmed"}
                      </span>
                      {student.needs_attention && (
                        <span className="warn-tag">
                          Stuck on{" "}
                          {student.struggling_with
                            .slice(0, 2)
                            .map((id) => names.get(id) ?? "an earlier concept")
                            .join(", ")}
                          {student.struggling_with.length > 2 &&
                            ` and ${student.struggling_with.length - 2} more`}
                        </span>
                      )}
                    </span>
                    <span className="student-row-bar">
                      <BandBar counts={student.band_counts} showLegend={false} />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>

          <section className="card" aria-labelledby="map-heading">
            <div className="card-head">
              <h2 id="map-heading">Class mastery map</h2>
              <label className="check">
                <input
                  type="checkbox"
                  checked={startedOnly}
                  onChange={(event) => setStartedOnly(event.target.checked)}
                />
                Only concepts someone has started
              </label>
            </div>
            <MapLegend />
            <MasteryGrid
              concepts={concepts}
              students={report.students.map((student) => ({
                id: student.membership_id,
                name: student.display_name,
                bands: student.bands,
              }))}
            />
          </section>
        </>
      )}
    </main>
  );
}

function GapCard({
  id,
  title,
  hint,
  empty,
  gaps,
}: {
  id: string;
  title: string;
  hint: string;
  empty: string;
  gaps: ConceptGap[];
}) {
  return (
    <section className="card" aria-labelledby={id}>
      <h2 id={id}>{title}</h2>
      {gaps.length === 0 ? (
        <p className="muted">{empty}</p>
      ) : (
        <>
          <p className="muted">{hint}</p>
          <ul className="concept-list">
            {gaps.map((gap) => (
              <li key={gap.concept_id} className="gap-row">
                <span className="concept-row-name">{gap.name}</span>
                <span className="muted">
                  {gap.students.length}{" "}
                  {gap.students.length === 1 ? "student" : "students"}:{" "}
                  {gap.students.join(", ")}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

const LEGEND: Band[] = ["mastered", "developing", "needs_work", "not_started"];

function MapLegend() {
  return (
    <ul className="band-legend">
      {LEGEND.map((band) => (
        <li key={band}>
          <i className={`band-fill-${band}`} />
          {BAND_LABEL[band]}
        </li>
      ))}
    </ul>
  );
}

function firstName(name: string): string {
  return name.split(" ")[0] || name;
}

/** Concepts down the side (grouped by topic), students across the top. */
export function MasteryGrid({
  concepts,
  students,
}: {
  concepts: ClassConcept[];
  students: { id: string; name: string; bands: Record<string, Band> }[];
}) {
  if (concepts.length === 0) {
    return <p className="muted">No concepts started yet.</p>;
  }

  const rows: (ClassConcept | string)[] = [];
  let topic = "";

  for (const concept of concepts) {
    if (concept.topic_name !== topic) {
      topic = concept.topic_name;
      rows.push(topic);
    }

    rows.push(concept);
  }

  return (
    <div className="grid-scroll">
      <table className="mastery-grid">
        <thead>
          <tr>
            <th scope="col">Concept</th>
            {students.map((student) => (
              <th key={student.id} scope="col" title={student.name}>
                {firstName(student.name)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) =>
            typeof row === "string" ? (
              <tr key={`topic-${index}`} className="grid-topic">
                <th colSpan={students.length + 1} scope="colgroup">
                  {row}
                </th>
              </tr>
            ) : (
              <tr key={row.concept_id}>
                <th scope="row">{row.name}</th>
                {students.map((student) => {
                  const band = student.bands[row.concept_id] ?? "not_started";
                  return (
                    <td key={student.id}>
                      <span
                        className={`grid-cell band-fill-${band}`}
                        title={`${student.name}: ${BAND_LABEL[band]}`}
                      >
                        <span className="visually-hidden">
                          {student.name}: {BAND_LABEL[band]}
                        </span>
                      </span>
                    </td>
                  );
                })}
              </tr>
            ),
          )}
        </tbody>
      </table>
    </div>
  );
}
