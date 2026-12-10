import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";

import type {
  AnswerResult,
  ConceptMastery,
  LearningPath,
  NextActivity,
  PublicQuestion,
} from "../api/types";
import { BandPill } from "../components/BandPill";
import { unmetPrerequisites } from "../lib/bands";
import { ExplanationToggle } from "../components/ExplanationToggle";
import { explanationText, useExplanationLevel } from "../lib/explanations";
import { contentParagraphs, paragraphSegments } from "../lib/text";
import { useLearner } from "../session/learner";

const PATHS: {
  id: LearningPath;
  title: string;
  description: string;
  steps: string[];
  start: string;
}[] = [
  {
    id: "lessons_first",
    title: "Lessons first",
    description:
      "Learn it, see examples, then test yourself.",
    steps: ["Lesson", "Worked examples", "Questions"],
    start: "Start with the lesson",
  },
  {
    id: "evaluation_first",
    title: "Evaluation first",
    description:
      "Test yourself first, then learn what you missed.",
    steps: ["Questions", "Lesson", "Worked examples", "Questions"],
    start: "Start with questions",
  },
];

export function ConceptPage() {
  const { conceptId = "" } = useParams();
  const { api, learnerId, institutionId } = useLearner();
  const [concepts, setConcepts] = useState<ConceptMastery[] | null>(null);
  const [path, setPath] = useState<LearningPath>("lessons_first");
  const [started, setStarted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMap = useCallback(() => {
    api
      .masteryMap(learnerId)
      .then(setConcepts)
      .catch((exc: Error) => setError(exc.message));
  }, [api, learnerId]);

  useEffect(() => {
    setStarted(false);
    loadMap();
  }, [loadMap, institutionId, conceptId]);

  if (error) {
    return (
      <main className="page">
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      </main>
    );
  }

  if (!concepts) {
    return <main className="page muted">Loading…</main>;
  }

  const concept = concepts.find((item) => item.concept_id === conceptId);

  if (!concept) {
    return (
      <main className="page">
        <h1>Concept not found</h1>
        <p className="muted">It may belong to a different learning space.</p>
        <Link to="/learn">Back to concepts</Link>
      </main>
    );
  }

  const unmet = unmetPrerequisites(concept, concepts);

  return (
    <main className="page page-narrow">
      <Link to="/learn" className="back-link">
        ‹ Back to concepts
      </Link>
      <div className="page-head">
        <h1>{concept.name}</h1>
        <p className="muted">{concept.description}</p>
        <BandPill band={concept.band} />
      </div>

      {unmet.length > 0 && (
        <div className="notice notice-warn" role="note">
          <strong>
            {concept.name} builds on {unmet.map((item) => item.name).join(" and ")},
            which you haven't mastered yet.
          </strong>{" "}
          You can still carry on.{" "}
          {!started && (
            <Link to={`/concepts/${encodeURIComponent(unmet[0].concept_id)}`}>
              Study {unmet[0].name} first
            </Link>
          )}
        </div>
      )}

      {started ? (
        <StudySession conceptId={concept.concept_id} path={path} onAnswered={loadMap} />
      ) : (
        <section aria-labelledby="path-heading">
          <h2 id="path-heading">How do you want to start?</h2>
          <div className="path-grid" role="radiogroup" aria-label="Learning path">
            {PATHS.map((item) => (
              <label
                key={item.id}
                className={`path-card${path === item.id ? " path-card-selected" : ""}`}
              >
                <input
                  type="radio"
                  name="path"
                  value={item.id}
                  checked={path === item.id}
                  onChange={() => setPath(item.id)}
                />
                <span className="path-card-title">{item.title}</span>
                <span className="muted">{item.description}</span>
                <span className="path-steps">{item.steps.join(" › ")}</span>
              </label>
            ))}
          </div>
          <button className="button" onClick={() => setStarted(true)}>
            {PATHS.find((item) => item.id === path)?.start}
          </button>
        </section>
      )}
    </main>
  );
}

const ACTIVITY_LABEL: Record<NextActivity["activity_type"], string> = {
  lesson: "Lesson",
  worked_example: "Worked example",
  review_worked_example: "Review a worked example",
  question: "Question",
  none: "",
};

function StudySession({
  conceptId,
  path,
  onAnswered,
}: {
  conceptId: string;
  path: LearningPath;
  onAnswered: () => void;
}) {
  const { api, learnerId } = useLearner();
  const [activity, setActivity] = useState<NextActivity | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [level, setLevel] = useExplanationLevel();

  const load = useCallback(async () => {
    setBusy(true);

    try {
      setActivity(await api.nextActivity(learnerId, conceptId, path));
      setError(null);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }, [api, learnerId, conceptId, path]);

  useEffect(() => {
    void load();
  }, [load]);

  async function finishContent(contentId: string) {
    setBusy(true);

    try {
      await api.completeContent(learnerId, contentId);
      await load();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
      setBusy(false);
    }
  }

  if (error) {
    return (
      <div className="notice notice-error" role="alert">
        {error}{" "}
        <button className="link-button" onClick={() => void load()}>
          Try again
        </button>
      </div>
    );
  }

  if (!activity) {
    return <p className="muted">Loading…</p>;
  }

  if (activity.activity_type === "none") {
    return (
      <article className="card study-card">
        <h2>You're up to date on {activity.concept_name}</h2>
        <p className="muted">
          You've worked through everything available for this concept for now.
          New questions will appear as the curriculum grows.
        </p>
        <div className="actions">
          <Link className="button" to="/">
            Back to home
          </Link>
          <Link className="button button-secondary" to="/learn">
            Choose another concept
          </Link>
        </div>
      </article>
    );
  }

  return (
    <article className="card study-card" aria-live="polite">
      <span className="eyebrow">
        {ACTIVITY_LABEL[activity.activity_type]}
        {activity.source === "prerequisite_review" &&
          ` · building block: ${activity.concept_name}`}
      </span>

      {activity.content && (
        <>
          <h2>{activity.content.title}</h2>
          <ExplanationToggle level={level} onChange={setLevel} />
          <div className="content-body">
            {contentParagraphs(explanationText(activity.content, level)).map((paragraph, index) => (
              <p key={index}>
                {paragraphSegments(paragraph).map((segment, part) =>
                  segment.kind === "figure" ? (
                    <span key={part} className="content-figure">
                      {segment.text}
                    </span>
                  ) : (
                    <span key={part} className="content-text">
                      {segment.text}
                    </span>
                  ),
                )}
              </p>
            ))}
          </div>
          <div className="actions">
            <button
              className="button"
              disabled={busy}
              onClick={() => void finishContent(activity.content!.content_id)}
            >
              {activity.content.kind === "lesson"
                ? "Done, see an example"
                : "Done, next"}
            </button>
          </div>
        </>
      )}

      {activity.question && (
        <QuestionCard
          key={activity.question.question_id}
          question={activity.question}
          onAnswered={onAnswered}
          onNext={() => void load()}
        />
      )}
    </article>
  );
}

function answerChoices(question: PublicQuestion): string[] | null {
  if (question.question_type === "true_false") {
    return question.options.length > 0 ? question.options : ["True", "False"];
  }

  return question.question_type === "multiple_choice" ? question.options : null;
}

function QuestionCard({
  question,
  onAnswered,
  onNext,
}: {
  question: PublicQuestion;
  onAnswered: () => void;
  onNext: () => void;
}) {
  const { api, learnerId } = useLearner();
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const choices = answerChoices(question);

  async function submit(event: FormEvent) {
    event.preventDefault();

    if (!answer.trim()) {
      return;
    }

    setBusy(true);

    try {
      setResult(await api.submitAnswer(learnerId, question.question_id, answer));
      setError(null);
      onAnswered();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="question">
      <h2>{question.prompt}</h2>

      {choices ? (
        <fieldset className="choices" disabled={!!result}>
          <legend className="visually-hidden">Choose an answer</legend>
          {choices.map((choice) => (
            <label
              key={choice}
              className={`choice${answer === choice ? " choice-selected" : ""}`}
            >
              <input
                type="radio"
                name="answer"
                value={choice}
                checked={answer === choice}
                onChange={() => setAnswer(choice)}
              />
              {choice}
            </label>
          ))}
        </fieldset>
      ) : (
        <label className="field">
          <span>Your answer</span>
          <input
            value={answer}
            onChange={(event) => setAnswer(event.target.value)}
            disabled={!!result}
            autoComplete="off"
            maxLength={500}
          />
        </label>
      )}

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {result ? (
        <>
          <div
            className={`result ${result.is_correct ? "result-correct" : "result-wrong"}`}
            role="status"
          >
            {result.is_correct ? (
              <strong>Correct.</strong>
            ) : (
              <>
                <strong>Not quite.</strong> Look back at the worked examples. You
                can answer this question again after you finish them.
              </>
            )}
          </div>
          <div className="actions">
            <button type="button" className="button" onClick={onNext}>
              Next
            </button>
          </div>
        </>
      ) : (
        <div className="actions">
          <button className="button" type="submit" disabled={busy || !answer.trim()}>
            Check answer
          </button>
        </div>
      )}
    </form>
  );
}
