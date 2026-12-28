import { useEffect, useState } from "react";
import { Link } from "react-router";

import { ApiError } from "../api/client";
import type { ConceptMastery, Recommendation } from "../api/types";
import { BandPill } from "../components/BandPill";
import { ClassPicker } from "../components/ClassPicker";
import { NamePrompt } from "../components/NamePrompt";
import { SubjectPicker } from "../components/SubjectPicker";
import { firstName, learnerName } from "../lib/name";
import { INDEPENDENT, useLearner } from "../session/learner";

// Gaps first, then concepts in progress, then mastered ones. Array.sort is
// stable, so each group keeps the curriculum order from the API.
const BAND_ORDER: Record<ConceptMastery["band"], number> = {
  needs_work: 0,
  developing: 1,
  mastered: 2,
  not_started: 3,
};

function greeting(now = new Date()): string {
  const hour = now.getHours();
  return hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
}

export function DashboardPage() {
  const { api, me, learnerId, institutionId, classLevel, subjectId } = useLearner();
  const [concepts, setConcepts] = useState<ConceptMastery[] | null>(null);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [recommendationNote, setRecommendationNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Reloads when the class or subject changes: recommendations follow both.
  useEffect(() => {
    let cancelled = false;
    setError(null);
    setRecommendationNote(null);

    api
      .masteryMap(learnerId)
      .then((items) => {
        if (!cancelled) {
          setConcepts(items);
          setError(null);
        }
      })
      .catch((exc: Error) => !cancelled && setError(exc.message));

    api
      .recommendation(learnerId, subjectId)
      .then((item) => {
        if (!cancelled) {
          setRecommendation(item);
          setRecommendationNote(null);
        }
      })
      .catch((exc: Error) => {
        if (!cancelled) {
          setRecommendation(null);
          setRecommendationNote(
            exc instanceof ApiError && exc.status === 409
              ? "There is nothing new to recommend right now."
              : exc.message,
          );
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, learnerId, institutionId, classLevel, subjectId]);

  const name = learnerName(me);
  const mastered = concepts?.filter((item) => item.band === "mastered").length ?? 0;
  const gaps =
    concepts?.filter((item) => item.band === "needs_work").length ?? 0;
  const pending = me.memberships.filter((item) => item.status === "pending");
  const inSchool = me.memberships.some(
    (item) => item.institution_id !== INDEPENDENT && item.status === "active",
  );
  // With a full curriculum (hundreds of concepts) the dashboard shows only the
  // concepts the learner has started, gaps first; Learn lists everything.
  const started = (concepts ?? [])
    .filter((item) => item.band !== "not_started")
    .sort((a, b) => BAND_ORDER[a.band] - BAND_ORDER[b.band]);
  const recommended = concepts?.find(
    (item) => item.concept_id === recommendation?.recommended_concept,
  );
  const recommendedName =
    recommended?.name ??
    recommendation?.concept_name ??
    recommendation?.recommended_concept;

  return (
    <main className="page page-open">
      <div className="page-head">
        <h1>{name ? `${greeting()}, ${firstName(name)}` : greeting()}</h1>
        {concepts && concepts.length > 0 && (
          <p className="muted">
            You have mastered {mastered} of {concepts.length} concepts.
            {gaps > 0 && ` ${gaps === 1 ? "One gap needs" : `${gaps} gaps need`} work.`}
          </p>
        )}
      </div>

      {!name && <NamePrompt />}

      <div className="study-settings">
        <ClassPicker />
        <SubjectPicker />
      </div>

      {pending.length > 0 && (
        <div className="notice" role="status">
          Your school is verifying your request. Meanwhile you can keep learning
          here as an independent learner; that progress stays separate.
        </div>
      )}

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      <div className="dashboard-grid">
        <section className="card card-feature" aria-labelledby="recommended-heading">
          <span className="eyebrow" id="recommended-heading">
            Recommended next
          </span>
          {recommendation ? (
            <>
              <h2>{recommendedName}</h2>
              {recommended?.description && (
                <p className="muted">{recommended.description}</p>
              )}
              <div className="why">
                <strong>Why this?</strong> {recommendation.reason}
              </div>
              <div className="actions">
                <Link
                  className="button"
                  to={`/concepts/${encodeURIComponent(recommendation.recommended_concept)}`}
                >
                  Start{" "}
                  <span className="visually-hidden">{recommendedName}</span>
                </Link>
                <Link className="text-link" to="/learn">
                  Choose something else
                </Link>
              </div>
            </>
          ) : (
            <>
              <h2>Choose what to study</h2>
              <p className="muted">{recommendationNote ?? "Loading…"}</p>
              <div className="actions">
                <Link className="button" to="/learn">
                  Browse concepts
                </Link>
              </div>
            </>
          )}
        </section>

        {!inSchool && pending.length === 0 && (
          <section className="card" aria-labelledby="school-heading">
            <h2 id="school-heading">Studying at a school?</h2>
            <p className="muted">
              Join it to learn from your school's curriculum.
            </p>
            <Link className="text-link" to="/school">
              Join your school
            </Link>
          </section>
        )}
      </div>

      <section className="card" aria-labelledby="concepts-heading">
        <div className="card-head">
          <h2 id="concepts-heading">Your concepts</h2>
          <Link to="/learn">See all</Link>
        </div>
        {concepts === null ? (
          <p className="muted">Loading…</p>
        ) : concepts.length === 0 ? (
          <p className="muted">
            No curriculum yet. Concepts appear here once a curriculum is loaded.
          </p>
        ) : started.length === 0 ? (
          <p className="muted">
            You haven't started any concepts yet. Begin with the recommendation
            above, or <Link to="/learn">choose any concept</Link>.
          </p>
        ) : (
          <ul className="concept-list">
            {started.map((concept) => (
              <li key={concept.concept_id}>
                <Link
                  className="concept-row"
                  to={`/concepts/${encodeURIComponent(concept.concept_id)}`}
                >
                  <span className="concept-row-name">{concept.name}</span>
                  <BandPill band={concept.band} />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
