import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { ApiError, createApi, type Api } from "../api/client";
import type { ClassLevel, Me, Membership } from "../api/types";
import type { AuthMode } from "../config";
import { useSession } from "./session";

export const INDEPENDENT = "tinsel_independent";

/** Teachers and school admins of a school (not Tinsel Independent). */
export function isSchoolStaff(
  role: Membership["role"] | null,
  institutionId: string,
): boolean {
  return institutionId !== INDEPENDENT && (role === "teacher" || role === "school_admin");
}

interface LoadError {
  message: string;
  status: number | null;
}

/**
 * Explain a 401 from /me. The usual local cause is the web app and the API
 * running in different sign-in modes, which leaves a signed-in learner with no
 * way forward unless we say so and offer a way out.
 */
export function signInHint(mode: AuthMode, detail: string): string {
  if (mode === "development" && !detail.includes("X-Tinsel-Dev-User")) {
    return (
      "This web app uses developer sign-in, but the server expects Clerk sign-in. " +
      "Set VITE_CLERK_PUBLISHABLE_KEY in apps/web/.env.local, remove " +
      "VITE_AUTH_MODE=development, restart npm run dev, then sign out here."
    );
  }

  if (mode === "clerk" && detail.includes("X-Tinsel-Dev-User")) {
    return (
      "This web app uses Clerk sign-in, but the server is in developer mode. " +
      "Restart the API with TINSEL_AUTH_MODE=clerk and TINSEL_CLERK_ISSUER set."
    );
  }

  if (detail.includes("not configured")) {
    return (
      "The server has no Clerk settings. Restart the API with " +
      "TINSEL_CLERK_ISSUER=https://actual-bee-7744.clerk.accounts.dev set " +
      "(see apps/web/README.md)."
    );
  }

  return `${detail}. Sign out and sign in again.`;
}
const INSTITUTION_KEY = "tinsel.institution";

/**
 * The learning space to open. The one chosen on this device, while it is
 * still an active membership; otherwise the first active school (Tinsel is
 * schools-first, so a student or teacher on a new phone lands in their
 * school, not in Tinsel Independent); otherwise Tinsel Independent.
 */
export function defaultInstitution(
  stored: string | null,
  activeMemberships: Membership[],
): string {
  if (stored && activeMemberships.some((item) => item.institution_id === stored)) {
    return stored;
  }

  return (
    activeMemberships.find((item) => item.institution_id !== INDEPENDENT)
      ?.institution_id ?? INDEPENDENT
  );
}
const SUBJECT_KEY = "tinsel.subject";

/** The signed-in learner, the API client, and the institution they act for. */
export interface LearnerContextValue {
  api: Api;
  me: Me;
  learnerId: string;
  institutionId: string;
  activeMemberships: Membership[];
  /** The learner's active student membership in the current institution. */
  studentMembership: Membership | null;
  /** The class they are taught at here: confirmed, else requested ("" if none). */
  classLevel: ClassLevel | "";
  /** The role they act as here (the most senior one, as the API decides). */
  role: Membership["role"] | null;
  setInstitutionId: (institutionId: string) => void;
  /** The subject (academic field, e.g. "mathematics") chosen to study; "" = all. */
  subjectId: string;
  setSubjectId: (subjectId: string) => void;
  refreshMe: () => Promise<void>;
}

export const LearnerContext = createContext<LearnerContextValue | null>(null);

export function useLearner(): LearnerContextValue {
  const value = useContext(LearnerContext);

  if (!value) {
    throw new Error("useLearner must be used inside LearnerProvider");
  }

  return value;
}

export function LearnerProvider({
  children,
  apiFactory = createApi,
}: {
  children: ReactNode;
  apiFactory?: typeof createApi;
}) {
  const session = useSession();
  // The space chosen on this device (null: never chosen here).
  const [chosenInstitution, setChosenInstitution] = useState<string | null>(() =>
    localStorage.getItem(INSTITUTION_KEY),
  );
  const [me, setMe] = useState<Me | null>(null);
  const [subjectId, setSubject] = useState<string>(
    () => localStorage.getItem(SUBJECT_KEY) ?? "",
  );
  const setSubjectId = useCallback((value: string) => {
    localStorage.setItem(SUBJECT_KEY, value);
    setSubject(value);
  }, []);
  const [error, setError] = useState<LoadError | null>(null);

  const activeMemberships = useMemo(
    () => (me ? me.memberships.filter((item) => item.status === "active") : []),
    [me],
  );
  // Until the account loads only /me is called, which needs no institution.
  const institutionId = me
    ? defaultInstitution(chosenInstitution, activeMemberships)
    : (chosenInstitution ?? INDEPENDENT);

  const api = useMemo(
    () => apiFactory(session.authHeaders, () => institutionId),
    [apiFactory, session.authHeaders, institutionId],
  );
  // /me does not depend on the institution, so it uses its own client.
  const accountApi = useMemo(
    () => apiFactory(session.authHeaders, () => null),
    [apiFactory, session.authHeaders],
  );

  const refreshMe = useCallback(async () => {
    try {
      setMe(await accountApi.me());
      setError(null);
    } catch (exc) {
      setError({
        message: exc instanceof Error ? exc.message : "Could not reach Tinsel",
        status: exc instanceof ApiError ? exc.status : null,
      });
    }
  }, [accountApi]);

  useEffect(() => {
    void refreshMe();
  }, [refreshMe]);

  // If Tinsel has no name yet but the login provider does (the learner typed
  // it at sign-up), save it once so they are never greeted by an ID.
  const providerName = session.providerName?.trim();
  const syncedProviderName = useRef(false);

  useEffect(() => {
    if (
      me &&
      !me.account.display_name.trim() &&
      providerName &&
      !syncedProviderName.current
    ) {
      syncedProviderName.current = true;
      accountApi
        .updateProfile(providerName.slice(0, 80))
        .then(() => refreshMe())
        .catch(() => undefined);
    }
  }, [me, providerName, accountApi, refreshMe]);

  const here = activeMemberships.filter(
    (item) => item.institution_id === institutionId,
  );
  const studentMembership = here.find((item) => item.role === "student") ?? null;
  const role =
    (["school_admin", "teacher", "student"] as const).find((value) =>
      here.some((item) => item.role === value),
    ) ?? null;
  // The API teaches at the class of the membership it acts with (the most
  // senior role), so a teacher gets no class even if also a student there.
  const classLevel =
    role === "student" && studentMembership
      ? studentMembership.class_level || studentMembership.requested_class_level
      : "";

  const setInstitutionId = useCallback((value: string) => {
    localStorage.setItem(INSTITUTION_KEY, value);
    setChosenInstitution(value);
  }, []);

  if (error) {
    const rejected = error.status === 401;

    return (
      <div className="page-message" role="alert">
        <h1>
          {rejected ? "Tinsel didn't accept your sign-in" : "We couldn't load your account"}
        </h1>
        <p>{rejected ? signInHint(session.mode, error.message) : error.message}</p>
        <div className="actions">
          <button className="button" onClick={() => void refreshMe()}>
            Try again
          </button>
          <button className="button button-secondary" onClick={session.signOut}>
            Sign out
          </button>
        </div>
      </div>
    );
  }

  if (!me) {
    return <div className="page-message">Loading your account…</div>;
  }

  return (
    <LearnerContext.Provider
      value={{
        api,
        me,
        learnerId: me.account.account_id,
        institutionId,
        activeMemberships,
        studentMembership,
        classLevel,
        role,
        setInstitutionId,
        subjectId,
        setSubjectId,
        refreshMe,
      }}
    >
      {children}
    </LearnerContext.Provider>
  );
}
