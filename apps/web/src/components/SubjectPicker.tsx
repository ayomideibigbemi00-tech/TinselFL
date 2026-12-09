import { useEffect, useState } from "react";

import type { AcademicField } from "../api/types";
import { useLearner } from "../session/learner";

/**
 * Choose which subject to study (Mathematics, English, ...). Recommendations
 * and the Learn page follow the choice; "All subjects" mixes them. A subject
 * here spans every class, so the class still decides where it starts.
 */
export function SubjectPicker() {
  const { api, subjectId, setSubjectId, institutionId } = useLearner();
  const [fields, setFields] = useState<AcademicField[] | null>(null);

  useEffect(() => {
    let cancelled = false;

    api
      .fields()
      .then((items) => !cancelled && setFields(items))
      .catch(() => !cancelled && setFields([]));

    return () => {
      cancelled = true;
    };
  }, [api, institutionId]);

  // Forget a stored choice this institution doesn't teach.
  useEffect(() => {
    if (fields && subjectId && !fields.some((item) => item.field_id === subjectId)) {
      setSubjectId("");
    }
  }, [fields, subjectId, setSubjectId]);

  if (!fields || fields.length === 0) {
    return null;
  }

  return (
    <label className="field field-inline subject-picker">
      <span>Subject</span>
      <select
        value={subjectId}
        onChange={(event) => setSubjectId(event.target.value)}
      >
        <option value="">All subjects</option>
        {fields.map((item) => (
          <option key={item.field_id} value={item.field_id}>
            {item.name}
          </option>
        ))}
      </select>
    </label>
  );
}
