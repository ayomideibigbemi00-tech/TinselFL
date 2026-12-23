import { useCallback, useMemo, useState } from "react";
import { Link, useParams } from "react-router";

import type { Band, StudentConcept } from "../../api/types";
import { BandBar } from "../../components/BandBar";
import { BandPill } from "../../components/BandPill";
import { BAND_LABEL } from "../../lib/bands";
import { CLASS_LABEL } from "../../lib/classes";
import { dateLabel, sinceLabel } from "../../lib/time";
import { isSchoolStaff, useLearner } from "../../session/learner";
import { NotStaff } from "./TeachPage";
import { useLoad } from "./useLoad";

type Filter = Band | "all";
const FILTERS: Filter[] = ["all", "needs_work", "developing", "mastered", "not_started"];

/** One student: next step, what they are stuck on, bands, recent answers. */
export function StudentDetailPage() {
  const { membershipId = "" } = useParams();
  const { api, role, institutionId } = useLearner();
  const staff = isSchoolStaff(role, institutionId);
  const load = useCallback(() => api.studentDetail(membershipId), [api, membershipId]);
  const { data: student, error } = useLoad(load, staff);
  const [filter, setFilter] = useState<Filter>("all");

  const shown = useMemo(
    () =>
      (student?.concepts ?? []).filter(
        (concept) => filter === "all" || concept.band === filter,
      ),
    [student, filter],
  );

  if (!staff) {
    return <NotStaff />;
  }

  return (
    <main className="page">
      <Link
        to={student ? `/teach/${student.class_level}` : "/teach"}
        className="back-link"
      >
        ← {student ? CLASS_LABEL[student.class_level] : "All classes"}
      </Link>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {!student && !error && <p className="muted">Loading…</p>}

      {student && (
        <>
          <div className="page-head">
            <h1>{student.display_name}</h1>
            <p className="muted">
              {CLASS_LABEL[student.class_level]}
              {student.awaiting_confirmation && " (asked for, not yet confirmed)"} ·{" "}
              {sinceLabel(student.last_answer_at)}
            </p>
            {role === "school_admin" && (
              <p>
                <Link to={`/school-admin/activity?student=${student.membership_id}`}>
                  Who has viewed or changed this record
                </Link>
              </p>
            )}
          </div>

          <div className="two-up">
            <section className="card card-feature" aria-labelledby="next-heading">
              <h2 id="next-heading">Tinsel's next step for them</h2>
              {student.next_step ? (
                <>
                  <p className="concept-row-name">{student.next_step.concept_name}</p>
                  <p className="muted">{student.next_step.reason}</p>
                </>
              ) : (
                <p className="muted">Nothing to recommend right now.</p>
              )}
            </section>

            <section className="card" aria-labelledby="stuck-heading">
              <h2 id="stuck-heading">Stuck on</h2>
              {student.struggling_with.length === 0 ? (
                <p className="muted">Nothing at the moment.</p>
              ) : (
                <ul className="plain-list">
                  {student.struggling_with.map((name) => (
                    <li key={name}>
                      <BandPill band="needs_work" /> {name}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <section className="card" aria-labelledby="concepts-heading">
            <h2 id="concepts-heading">{CLASS_LABEL[student.class_level]} concepts</h2>
            <BandBar counts={student.band_counts} />
            <div className="tabs" role="tablist" aria-label="Filter concepts">
              {FILTERS.map((value) => (
                <button
                  key={value}
                  role="tab"
                  className="tab"
                  aria-selected={filter === value}
                  onClick={() => setFilter(value)}
                >
                  {value === "all" ? "All" : BAND_LABEL[value]}
                </button>
              ))}
            </div>
            <ConceptRows concepts={shown} empty="No concepts in this band." />
          </section>

          {student.earlier_concepts.length > 0 && (
            <section className="card" aria-labelledby="earlier-heading">
              <h2 id="earlier-heading">Earlier-class foundations they have practised</h2>
              <ConceptRows concepts={student.earlier_concepts} empty="" showClass />
            </section>
          )}

          <section className="card" aria-labelledby="recent-heading">
            <h2 id="recent-heading">Recent answers</h2>
            {student.recent_answers.length === 0 ? (
              <p className="muted">No answers yet.</p>
            ) : (
              <ul className="concept-list">
                {student.recent_answers.map((answer, index) => (
                  <li key={index} className="gap-row answer-row">
                    <span>{answer.concept_name}</span>
                    <span className="muted">
                      <span className={answer.correct ? "answer-right" : "answer-wrong"}>
                        {answer.correct ? "Right" : "Wrong"}
                      </span>{" "}
                      · {dateLabel(answer.timestamp)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}

function ConceptRows({
  concepts,
  empty,
  showClass = false,
}: {
  concepts: StudentConcept[];
  empty: string;
  showClass?: boolean;
}) {
  if (concepts.length === 0) {
    return <p className="muted">{empty}</p>;
  }

  return (
    <ul className="concept-list">
      {concepts.map((concept) => (
        <li key={concept.concept_id} className="gap-row concept-band-row">
          <span className="concept-row-main">
            <span>{concept.name}</span>
            <span className="muted">
              {showClass && concept.class_level
                ? `${CLASS_LABEL[concept.class_level]} · `
                : ""}
              {concept.topic_name}
            </span>
          </span>
          <BandPill band={concept.band} />
        </li>
      ))}
    </ul>
  );
}
