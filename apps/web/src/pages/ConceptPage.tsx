import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";

import type {
  AnswerResult,
  ConceptMastery,
  LearningPath,
  NextActivity,
  PublicQuestion,
} from "../api/types";
import { BandPill } from "../components/BandPill";
import { EvaluationResults } from "../components/EvaluationResults";
import { unmetPrerequisites } from "../lib/bands";
import { ExplanationToggle } from "../components/ExplanationToggle";
import { explanationText, useExplanationLevel } from "../lib/explanations";
import { DIFFICULTY_LABEL, difficultyLevel } from "../lib/difficulty";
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
      "Answer a few questions first. If you miss any, learn the lesson and examples next.",
    steps: ["Evaluation", "Lesson and examples if needed", "Questions"],
    start: "Start the evaluation",
  },
];

const PATH_KEY = "tinsel.path";

function savedPath(): LearningPath {
  return localStorage.getItem(PATH_KEY) === "evaluation_first"
    ? "evaluation_first"
    : "lessons_first";
}

// The concept being studied, per institution, kept for this browser tab so a
// reload (phones often reload a tab after switching apps) resumes the session
// instead of returning to the path choice.
function studyKey(institutionId: string, conceptId: string): string {
  return `tinsel.studying.${institutionId}.${conceptId}`;
}

export function ConceptPage() {
  const { conceptId = "" } = useParams();
  const { api, learnerId, institutionId } = useLearner();
  const [concepts, setConcepts] = useState<ConceptMastery[] | null>(null);
  const [path, setPath] = useState<LearningPath>(savedPath);
  const [started, setStarted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMap = useCallback(() => {
    api
      .masteryMap(learnerId)
      .then(setConcepts)
      .catch((exc: Error) => setError(exc.message));
  }, [api, learnerId]);

  // Only a different concept or institution ends a study session. A new API
  // client (for example after a sign-in token refresh) must not send the
  // learner back to the path choice.
  useEffect(() => {
    const resumed = sessionStorage.getItem(studyKey(institutionId, conceptId));

    if (resumed === "lessons_first" || resumed === "evaluation_first") {
      setPath(resumed);
      setStarted(true);
    } else {
      setPath(savedPath());
      setStarted(false);
    }
  }, [institutionId, conceptId]);

  useEffect(() => {
    loadMap();
  }, [loadMap, institutionId, conceptId]);

  function start() {
    localStorage.setItem(PATH_KEY, path);
    sessionStorage.setItem(studyKey(institutionId, conceptId), path);
    setStarted(true);
  }

  function changePath() {
    sessionStorage.removeItem(studyKey(institutionId, conceptId));
    setStarted(false);
  }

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
        <>
          <StudySession
            key={`${institutionId}:${concept.concept_id}:${path}`}
            concept={concept}
            gaps={unmet}
            path={path}
            onAnswered={loadMap}
          />
          <p className="muted change-path">
            Studying with {PATHS.find((item) => item.id === path)?.title.toLowerCase()}.{" "}
            <button className="link-button" onClick={changePath}>
              Change
            </button>
          </p>
        </>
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
          <button className="button" onClick={start}>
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
  concept,
  gaps,
  path,
  onAnswered,
}: {
  concept: ConceptMastery;
  gaps: ConceptMastery[];
  path: LearningPath;
  onAnswered: () => void;
}) {
  const conceptId = concept.concept_id;
  const { api, learnerId } = useLearner();
  const [activity, setActivity] = useState<NextActivity | null>(null);
  // The results screen opens by itself when an evaluation has just ended.
  const [showResults, setShowResults] = useState(false);
  const shown = useRef<NextActivity | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [level, setLevel] = useExplanationLevel();

  const load = useCallback(async () => {
    setBusy(true);

    try {
      const next = await api.nextActivity(learnerId, conceptId, path);
      const previous = shown.current;

      if (previous && inEvaluation(previous) && !inEvaluation(next) && next.evaluation) {
        setShowResults(true);
      }

      shown.current = next;
      setActivity(next);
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

  const evaluating = inEvaluation(activity);
  const evaluation = activity.evaluation;
  const evaluationDone =
    activity.path === "evaluation_first" &&
    !evaluating &&
    !!evaluation &&
    evaluation.answered > 0;

  if (showResults && evaluation) {
    return (
      <article className="card study-card" aria-live="polite">
        <EvaluationResults
          evaluation={evaluation}
          concept={concept}
          gaps={gaps}
          next={activity}
          onContinue={() => setShowResults(false)}
        />
      </article>
    );
  }

  return (
    <article className="card study-card" aria-live="polite">
      <span className="eyebrow">
        {evaluating && evaluation
          ? `Evaluation · question ${evaluation.answered + 1} of ${evaluation.total}`
          : ACTIVITY_LABEL[activity.activity_type]}
        {activity.source === "prerequisite_review" &&
          ` · building block: ${activity.concept_name}`}
      </span>
      {evaluationDone && (
        <button className="link-button results-link" onClick={() => setShowResults(true)}>
          See your evaluation results
        </button>
      )}

      {activity.content && (
        <>
          <h2>{activity.content.title}</h2>
          <ExplanationToggle level={level} onChange={setLevel} />
          <ContentBody text={explanationText(activity.content, level)} />
          <div className="actions">
            <button
              className="button"
              disabled={busy}
              onClick={() => void finishContent(activity.content!.content_id)}
            >
              Done, next
            </button>
          </div>
        </>
      )}

      {activity.question && (
        <QuestionCard
          key={activity.question.question_id}
          question={activity.question}
          evaluating={evaluating}
          onAnswered={onAnswered}
          onNext={() => void load()}
        />
      )}
    </article>
  );
}

/** Lesson, worked-example or working text, with figures kept on one line. */
function ContentBody({ text }: { text: string }) {
  return (
    <div className="content-body">
      {contentParagraphs(text).map((paragraph, index) => (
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
  );
}

/** True while the activity is one of the evaluation's questions. */
function inEvaluation(activity: NextActivity): boolean {
  const evaluation = activity.evaluation;

  return (
    activity.path === "evaluation_first" &&
    activity.activity_type === "question" &&
    !!evaluation &&
    evaluation.answered < evaluation.total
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
  evaluating,
  onAnswered,
  onNext,
}: {
  question: PublicQuestion;
  evaluating: boolean;
  onAnswered: () => void;
  onNext: () => void;
}) {
  const { api, learnerId } = useLearner();
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [explanationLevel] = useExplanationLevel();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const choices = answerChoices(question);
  const level = difficultyLevel(question.difficulty);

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
      <span className={`band difficulty difficulty-${level}`}>
        <span className="visually-hidden">Difficulty: </span>
        {DIFFICULTY_LABEL[level]}
      </span>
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
              <p>
                <strong>Correct.</strong> Your answer, {result.submitted_answer}, is
                right. Well done.
              </p>
            ) : (
              <>
                <p>
                  <strong>Not quite.</strong> You answered {result.submitted_answer}.
                  {result.correct_answer ? (
                    <>
                      {" "}
                      The correct answer is <strong>{result.correct_answer}</strong>.
                    </>
                  ) : null}
                </p>
                <p>
                  {result.working
                    ? "See how to work it out below."
                    : evaluating
                      ? "Carry on with the evaluation. After it, the lesson and worked examples show how to get answers like this one."
                      : "Look back at the worked examples to see how to get it. You can answer this question again after you finish them."}
                </p>
              </>
            )}
          </div>
          {result.working && (
            <details className="working" open={!result.is_correct}>
              <summary>How to work it out</summary>
              <ContentBody
                text={
                  explanationLevel === "regular" && result.working_regular
                    ? result.working_regular
                    : result.working
                }
              />
            </details>
          )}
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
