import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { createApi, type Api } from "../api/client";
import type { ClassLevel, Me, Membership } from "../api/types";
import { useSession } from "./session";

export const INDEPENDENT = "tinsel_independent";
const INSTITUTION_KEY = "tinsel.institution";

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
  const [institutionId, setInstitution] = useState<string>(
    () => localStorage.getItem(INSTITUTION_KEY) ?? INDEPENDENT,
  );
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState<string | null>(null);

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
      setError(exc instanceof Error ? exc.message : "Could not reach Tinsel");
    }
  }, [accountApi]);

  useEffect(() => {
    void refreshMe();
  }, [refreshMe]);

  // If Tinsel has no name yet but the login provider does (the learner typed
  // it at sign-up), save it once so they are never greeted by an ID.
  const providerName = session.providerName?.trim();

  useEffect(() => {
    if (me && !me.account.display_name.trim() && providerName) {
      accountApi
        .updateProfile(providerName)
        .then(() => refreshMe())
        .catch(() => undefined);
    }
  }, [me, providerName, accountApi, refreshMe]);

  const activeMemberships = useMemo(
    () => (me ? me.memberships.filter((item) => item.status === "active") : []),
    [me],
  );

  // Fall back to Tinsel Independent if the stored choice is no longer valid.
  useEffect(() => {
    if (
      me &&
      !activeMemberships.some((item) => item.institution_id === institutionId)
    ) {
      setInstitution(INDEPENDENT);
      localStorage.setItem(INSTITUTION_KEY, INDEPENDENT);
    }
  }, [me, activeMemberships, institutionId]);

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
    setInstitution(value);
  }, []);

  if (error) {
    return (
      <div className="page-message" role="alert">
        <h1>We couldn't load your account</h1>
        <p>{error}</p>
        <button className="button" onClick={() => void refreshMe()}>
          Try again
        </button>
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
        refreshMe,
      }}
    >
      {children}
    </LearnerContext.Provider>
  );
}
