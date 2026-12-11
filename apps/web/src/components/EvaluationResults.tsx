import { Link } from "react-router";

import type {
  ConceptMastery,
  EvaluationItem,
  EvaluationProgress,
  NextActivity,
} from "../api/types";
import { DIFFICULTY_LABEL, difficultyLevel, type DifficultyLevel } from "../lib/difficulty";
import { BandPill } from "./BandPill";

const LEVELS: DifficultyLevel[] = ["easy", "medium", "hard"];

// At least two thirds right at a level counts as a strength.
const STRONG = 2 / 3;

interface LevelResult {
  level: DifficultyLevel;
  right: number;
  asked: number;
}

export function levelResults(evaluation: EvaluationProgress): LevelResult[] {
  return LEVELS.map((level) => {
    const items = (evaluation.items ?? []).filter(
      (item) => difficultyLevel(item.difficulty) === level,
    );

    return {
      level,
      right: items.filter((item) => item.is_correct).length,
      asked: items.length,
    };
  }).filter((result) => result.asked > 0);
}

/** Questions from easiest to hardest. */
function QuestionList({ items }: { items: EvaluationItem[] }) {
  const ordered = [...items].sort((a, b) => a.difficulty - b.difficulty);

  return (
    <ul className="results-missed">
      {ordered.map((item) => {
        const level = difficultyLevel(item.difficulty);

        return (
          <li key={item.question_id}>
            <span className={`band difficulty difficulty-${level}`}>
              {DIFFICULTY_LABEL[level]}
            </span>{" "}
            {item.prompt}
          </li>
        );
      })}
    </ul>
  );
}

function nextStep(next: NextActivity): string {
  if (next.activity_type === "lesson" || next.activity_type === "worked_example") {
    return `Next comes the lesson and worked examples on ${next.concept_name}, then more questions.`;
  }

  if (next.activity_type === "question") {
    return "Next come more practice questions, so the topic stays fresh.";
  }

  return "Next you'll look back over a worked example, which opens more questions.";
}

/** The screen after an evaluation: thanks, score, strengths, weaknesses, next. */
export function EvaluationResults({
  evaluation,
  concept,
  gaps,
  next,
  onContinue,
}: {
  evaluation: EvaluationProgress;
  concept: ConceptMastery;
  gaps: ConceptMastery[];
  next: NextActivity;
  onContinue: () => void;
}) {
  const items = evaluation.items ?? [];
  const levels = levelResults(evaluation);
  const strong = levels.filter((result) => result.right / result.asked >= STRONG);
  const weak = levels.filter((result) => result.right / result.asked < STRONG);
  const missed = items.filter((item) => !item.is_correct);
  const right = items.filter((item) => item.is_correct);
  const allRight = evaluation.answered > 0 && missed.length === 0;

  return (
    <section className="evaluation-results" aria-labelledby="results-heading">
      <span className="eyebrow">Evaluation results</span>
      <h2 id="results-heading">Thank you for completing the evaluation!</h2>
      <p className="results-score">
        You got <strong>{evaluation.correct}</strong> of{" "}
        <strong>{evaluation.answered}</strong> questions right.
      </p>
      <p className="results-band">
        Your level in {concept.name} now: <BandPill band={concept.band} />
      </p>

      <h3>How you did at each level</h3>
      <ul className="results-levels">
        {levels.map((result) => (
          <li key={result.level}>
            <span className={`band difficulty difficulty-${result.level}`}>
              {DIFFICULTY_LABEL[result.level]}
            </span>
            <span>
              {result.right} of {result.asked} right
            </span>
          </li>
        ))}
      </ul>

      <div className="results-columns">
        <div>
          <h3>Your strengths</h3>
          {strong.length > 0 ? (
            <ul className="plain-list results-list">
              {strong.map((result) => (
                <li key={result.level}>
                  Strong at {DIFFICULTY_LABEL[result.level].toLowerCase()} questions (
                  {result.right} of {result.asked} right)
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">
              None yet at any level. That's what the lesson is for, and your
              strengths will grow as you practise.
            </p>
          )}
          {right.length > 0 && (
            <details className="results-details">
              <summary>
                See the {right.length} question{right.length === 1 ? "" : "s"} you got
                right
              </summary>
              <QuestionList items={right} />
            </details>
          )}
        </div>
        <div>
          <h3>To work on</h3>
          {allRight ? (
            <p className="muted">Nothing: you answered every question correctly.</p>
          ) : (
            <>
              {weak.length > 0 && (
                <ul className="plain-list results-list">
                  {weak.map((result) => (
                    <li key={result.level}>
                      More practice on {DIFFICULTY_LABEL[result.level].toLowerCase()}{" "}
                      questions ({result.right} of {result.asked} right)
                    </li>
                  ))}
                </ul>
              )}
              <p className="results-subhead">Questions you missed:</p>
              <QuestionList items={missed} />
            </>
          )}
        </div>
      </div>

      {gaps.length > 0 && (
        <div className="notice notice-warn" role="note">
          <strong>Building blocks to check:</strong> {concept.name} builds on{" "}
          {gaps.map((item) => item.name).join(" and ")}, which you haven't mastered
          yet.{" "}
          <Link to={`/concepts/${encodeURIComponent(gaps[0].concept_id)}`}>
            Study {gaps[0].name}
          </Link>
        </div>
      )}

      <h3>What's next</h3>
      <p>{nextStep(next)}</p>
      <div className="actions">
        <button className="button" onClick={onContinue}>
          Continue
        </button>
      </div>
    </section>
  );
}
