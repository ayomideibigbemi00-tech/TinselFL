import { useEffect, useState } from "react";
import { NavLink } from "react-router";

import lockup from "../assets/tinsel-edu-lockup.svg";
import lockupReversed from "../assets/tinsel-edu-lockup-reversed.svg";
import { useTheme } from "../lib/theme";
import { initials, learnerName } from "../lib/name";
import { INDEPENDENT, isSchoolStaff, useLearner } from "../session/learner";
import { useSession } from "../session/session";
import { ThemeToggle } from "./ThemeToggle";

const ROLE_LABEL = {
  student: "Student",
  teacher: "Teacher",
  school_admin: "School admin",
} as const;

const ROLE_PRIORITY: Record<keyof typeof ROLE_LABEL, number> = {
  student: 0,
  teacher: 1,
  school_admin: 2,
};

export function Header() {
  const { api, me, institutionId, activeMemberships, setInstitutionId, role } =
    useLearner();
  const managesSchool = isSchoolStaff(role, institutionId);
  const session = useSession();
  const { theme } = useTheme();
  const [names, setNames] = useState<Record<string, string>>({
    [INDEPENDENT]: "Independent learning",
  });

  useEffect(() => {
    let cancelled = false;

    api
      .schools()
      .then((schools) => {
        if (!cancelled) {
          setNames((current) => ({
            ...current,
            ...Object.fromEntries(schools.map((s) => [s.institution_id, s.name])),
          }));
        }
      })
      .catch(() => undefined);

    return () => {
      cancelled = true;
    };
  }, [api]);

  const uniqueInstitutions = Array.from(
    activeMemberships
      .reduce((map, item) => {
        const existing = map.get(item.institution_id);
        if (
          !existing ||
          ROLE_PRIORITY[item.role] > ROLE_PRIORITY[existing.role]
        ) {
          map.set(item.institution_id, item);
        }
        return map;
      }, new Map<string, (typeof activeMemberships)[number]>())
      .values(),
  );

  const name = learnerName(me);

  return (
    <header className="header">
      <div className="header-inner">
        <NavLink to="/" className="header-logo" aria-label="Tinsel Edu home">
          <img src={theme === "dark" ? lockupReversed : lockup} alt="Tinsel Edu" height={32} />
        </NavLink>
        <nav className="header-nav" aria-label="Main">
          {managesSchool ? (
            <>
              <NavLink to="/teach">Classes</NavLink>
              <NavLink to="/classes">Students</NavLink>
              {role === "school_admin" && <NavLink to="/school-admin">School</NavLink>}
            </>
          ) : (
            <>
              <NavLink to="/" end>
                Home
              </NavLink>
              <NavLink to="/learn">Learn</NavLink>
              <NavLink to="/progress">Progress</NavLink>
            </>
          )}
          <NavLink to="/school">My school</NavLink>
          {me.account.is_platform_admin && <NavLink to="/platform">Tinsel admin</NavLink>}
        </nav>
        <div className="header-space">
          {uniqueInstitutions.length > 1 ? (
            <label className="institution-switch">
              <span className="visually-hidden">Learning space</span>
              <select
                value={institutionId}
                onChange={(event) => setInstitutionId(event.target.value)}
              >
                {uniqueInstitutions.map((item) => (
                  <option key={item.membership_id} value={item.institution_id}>
                    {names[item.institution_id] ?? item.institution_id} ·{" "}
                    {ROLE_LABEL[item.role]}
                  </option>
                ))}
              </select>
            </label>
          ) : (
            <span className="institution-label">
              {names[institutionId] ?? institutionId}
            </span>
          )}
        </div>
        <div className="header-account">
          <ThemeToggle />
          <span className="avatar" title={name ?? undefined} aria-hidden="true">
            {name ? (
              initials(name)
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="8" r="4" />
                <path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" />
              </svg>
            )}
          </span>
          <button className="link-button" onClick={session.signOut}>
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
