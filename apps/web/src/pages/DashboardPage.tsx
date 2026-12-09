import { useEffect, useState } from "react";
import { Link } from "react-router";

import { ApiError } from "../api/client";
import type { ConceptMastery, Recommendation } from "../api/types";
import { BandBar, BandPill } from "../components/BandPill";
import { NamePrompt } from "../components/NamePrompt";
import { firstName, learnerName } from "../lib/name";
import { INDEPENDENT, useLearner } from "../session/learner";

function greeting(now = new Date()): string {
  const hour = now.getHours();
  return hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
}

export function DashboardPage() {
  const { api, me, learnerId, institutionId } = useLearner();
  const [concepts, setConcepts] = useState<ConceptMastery[] | null>(null);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [recommendationNote, setRecommendationNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    api
      .masteryMap(learnerId)
      .then((items) => !cancelled && setConcepts(items))
      .catch((exc: Error) => !cancelled && setError(exc.message));

    api
      .recommendation(learnerId)
      .then((item) => !cancelled && setRecommendation(item))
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
  }, [api, learnerId, institutionId]);

  const name = learnerName(me);
  const mastered = concepts?.filter((item) => item.band === "mastered").length ?? 0;
  const gaps =
    concepts?.filter((item) => item.band === "needs_work").length ?? 0;
  const pending = me.memberships.filter((item) => item.status === "pending");
  const inSchool = me.memberships.some(
    (item) => item.institution_id !== INDEPENDENT && item.status === "active",
  );
  const recommended = concepts?.find(
    (item) => item.concept_id === recommendation?.recommended_concept,
  );
  const recommendedName =
    recommended?.name ??
    recommendation?.concept_name ??
    recommendation?.recommended_concept;

  return (
    <main className="page">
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
                  Start {recommendedName}
                </Link>
                <Link className="button button-secondary" to="/learn">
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
            <Link className="button button-secondary" to="/school">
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
        ) : (
          <ul className="concept-grid">
            {concepts.map((concept) => (
              <li key={concept.concept_id}>
                <Link
                  className="concept-tile"
                  to={`/concepts/${encodeURIComponent(concept.concept_id)}`}
                >
                  <span className="concept-tile-name">{concept.name}</span>
                  <BandBar band={concept.band} />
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
