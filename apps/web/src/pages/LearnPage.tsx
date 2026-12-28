import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router";

import type { ConceptMastery, Subject, Topic } from "../api/types";
import { BandPill } from "../components/BandPill";
import { SubjectPicker } from "../components/SubjectPicker";
import { unmetPrerequisites } from "../lib/bands";
import { useLearner } from "../session/learner";

/** Choose any subject, topic and concept. Tinsel warns; the learner decides. */
export function LearnPage() {
  const { api, learnerId, institutionId, classLevel, subjectId: chosenSubject } =
    useLearner();
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [concepts, setConcepts] = useState<ConceptMastery[]>([]);
  const [subjectId, setSubjectId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setError(null);

    Promise.all([api.subjects(), api.masteryMap(learnerId)])
      .then(([subjectList, conceptList]) => {
        if (cancelled) {
          return;
        }

        setConcepts(conceptList);
        // Only the chosen subject's classes, opening on the learner's class.
        const shown = chosenSubject
          ? subjectList.filter((subject) => subject.field_id === chosenSubject)
          : subjectList;
        const list = shown.length > 0 ? shown : subjectList;
        const own = list.find(
          (subject) => classLevel && subject.class_level === classLevel,
        );
        setSubjects(list);
        setSubjectId((own ?? list[0])?.subject_id ?? null);
      })
      .catch((exc: Error) => {
        if (!cancelled) {
          setError(exc.message);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, learnerId, institutionId, classLevel, chosenSubject]);

  useEffect(() => {
    if (!subjectId) {
      setTopics([]);
      return;
    }

    let cancelled = false;
    setError(null);

    api
      .topics(subjectId)
      .then((items) => {
        if (!cancelled) {
          setTopics(items);
        }
      })
      .catch((exc: Error) => {
        if (!cancelled) {
          setError(exc.message);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, subjectId]);

  const byTopic = useMemo(() => {
    const groups = new Map<string, ConceptMastery[]>();

    for (const concept of concepts) {
      if (concept.subject_id === subjectId) {
        groups.set(concept.topic_id, [...(groups.get(concept.topic_id) ?? []), concept]);
      }
    }

    return groups;
  }, [concepts, subjectId]);

  return (
    <main className="page page-open">
      <div className="page-head">
        <h1>Choose what to study</h1>
        <p className="muted">
          Pick any concept. We'll flag anything to learn first.
        </p>
        <SubjectPicker />
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {subjects && subjects.length === 0 && (
        <p className="muted">
          No curriculum yet. Subjects appear here once a curriculum is loaded.
        </p>
      )}

      {subjects && subjects.length > 1 && (
        <div className="tabs" role="tablist" aria-label="Subjects">
          {subjects.map((subject) => (
            <button
              key={subject.subject_id}
              role="tab"
              aria-selected={subject.subject_id === subjectId}
              className="tab"
              onClick={() => setSubjectId(subject.subject_id)}
            >
              {subject.name}
            </button>
          ))}
        </div>
      )}

      {topics.map((topic) => (
        <section key={topic.topic_id} className="card topic" aria-labelledby={`topic-${topic.topic_id}`}>
          <div className="topic-head">
            <h2 id={`topic-${topic.topic_id}`}>{topic.name}</h2>
            {topic.description && <p className="muted">{topic.description}</p>}
          </div>
          <ul className="concept-list">
            {(byTopic.get(topic.topic_id) ?? []).map((concept) => {
              const unmet = unmetPrerequisites(concept, concepts);

              return (
                <li key={concept.concept_id}>
                  <Link
                    className="concept-row"
                    to={`/concepts/${encodeURIComponent(concept.concept_id)}`}
                  >
                    <span className="concept-row-main">
                      <span className="concept-row-name">{concept.name}</span>
                      <span className="muted">{concept.description}</span>
                      {unmet.length > 0 && (
                        <span className="warn-tag">
                          Needs {unmet.map((item) => item.name).join(" and ")} first
                        </span>
                      )}
                    </span>
                    <BandPill band={concept.band} />
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </main>
  );
}
