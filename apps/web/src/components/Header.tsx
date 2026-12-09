import { useEffect, useState } from "react";
import { NavLink } from "react-router";

import lockup from "../assets/tinsel-edu-lockup.svg";
import { INDEPENDENT, useLearner } from "../session/learner";
import { useSession } from "../session/session";

const ROLE_LABEL = {
  student: "Student",
  teacher: "Teacher",
  school_admin: "School admin",
} as const;

export function Header() {
  const { api, me, institutionId, activeMemberships, setInstitutionId } =
    useLearner();
  const session = useSession();
  const [names, setNames] = useState<Record<string, string>>({
    [INDEPENDENT]: "Independent learning",
  });

  useEffect(() => {
    api
      .schools()
      .then((schools) =>
        setNames((current) => ({
          ...current,
          ...Object.fromEntries(schools.map((s) => [s.institution_id, s.name])),
        })),
      )
      .catch(() => undefined);
  }, [api]);

  const name = me.account.display_name || me.account.account_id;
  const initials = name
    .split(/\s+/)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("")
    .slice(0, 2);

  return (
    <header className="header">
      <div className="header-inner">
        <NavLink to="/" className="header-logo" aria-label="Tinsel Edu home">
          <img src={lockup} alt="Tinsel Edu" height={32} />
        </NavLink>
        <nav className="header-nav" aria-label="Main">
          <NavLink to="/" end>
            Home
          </NavLink>
          <NavLink to="/learn">Learn</NavLink>
          <NavLink to="/school">My school</NavLink>
        </nav>
        <div className="header-space">
          {activeMemberships.length > 1 ? (
            <label className="institution-switch">
              <span className="visually-hidden">Learning space</span>
              <select
                value={institutionId}
                onChange={(event) => setInstitutionId(event.target.value)}
              >
                {activeMemberships
                  .filter(
                    (item, index, all) =>
                      all.findIndex(
                        (other) => other.institution_id === item.institution_id,
                      ) === index,
                  )
                  .map((item) => (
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
          <span className="avatar" title={name} aria-hidden="true">
            {initials}
          </span>
          <button className="link-button" onClick={session.signOut}>
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
