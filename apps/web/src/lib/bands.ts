import type { Band, ConceptMastery } from "../api/types";

// Learners see bands, never mastery numbers (E, 2026-12-09). The API applies
// the recommender's thresholds: mastered from 0.70, needs work below 0.40.
export const BAND_LABEL: Record<Band, string> = {
  mastered: "Mastered",
  developing: "Developing",
  needs_work: "Needs work",
  not_started: "Not started",
};

/**
 * Prerequisites the learner has not mastered yet. Earlier-class concepts the
 * learner hasn't tried are presumed known (their class says so) and left out.
 */
export function unmetPrerequisites(
  concept: ConceptMastery,
  all: ConceptMastery[],
): ConceptMastery[] {
  const byId = new Map(all.map((item) => [item.concept_id, item]));

  return concept.prerequisites
    .map((id) => byId.get(id))
    .filter(
      (item): item is ConceptMastery =>
        !!item && item.band !== "mastered" && !item.presumed,
    );
}
