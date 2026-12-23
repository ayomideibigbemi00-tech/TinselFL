import lockup from "../assets/tinsel-edu-lockup.svg";
import lockupReversed from "../assets/tinsel-edu-lockup-reversed.svg";
import { PlainLink } from "../components/PlainLink";
import { ThemeToggle } from "../components/ThemeToggle";
import { useTheme } from "../lib/theme";

/**
 * Short privacy and cookie notice for the prototype. The full policy still
 * needs legal review under the Nigeria Data Protection Act 2023, because
 * Tinsel serves minors.
 */
export function PrivacyPage() {
  const { theme } = useTheme();

  return (
    <main className="page page-narrow privacy">
      <div className="privacy-top">
        <PlainLink href="/" className="privacy-logo" aria-label="Tinsel Edu home">
          <img src={theme === "dark" ? lockupReversed : lockup} alt="Tinsel Edu" height={32} />
        </PlainLink>
        <ThemeToggle />
      </div>
      <h1>Privacy and cookies</h1>
      <p className="muted">
        Prototype notice. A full privacy policy will follow after legal review.
      </p>

      <section>
        <h2>What we keep</h2>
        <ul>
          <li>Your name and email, so you can sign in.</li>
          <li>
            Your learning: the lessons you finish and the answers you give, so
            Tinsel can work out what to teach you next.
          </li>
          <li>The schools you join or ask to join.</li>
        </ul>
        <p>
          Learning in a school's space is kept with that school, separate from
          your independent learning. We don't sell your data or show ads.
        </p>
      </section>

      <section>
        <h2>Cookies</h2>
        <p>
          We only use cookies that are needed to keep you signed in. They are
          set by Clerk, our sign-in provider. We use no advertising or tracking
          cookies, so there is nothing to accept or decline.
        </p>
        <p>
          Your browser also remembers which learning space you picked, so it
          opens there next time.
        </p>
      </section>

      <section>
        <h2>Who sees it, and deleting it</h2>
        <p>
          In a school's space, your teachers and school admins can see your
          learning. The school keeps a log of who viewed or changed your record.
        </p>
        <p>
          Your school can delete everything you did in its space. To delete your
          Tinsel account and independent learning too, write to us at the address
          below. Deleting removes the data from Tinsel's server at once. Encrypted
          backups made earlier can't be edited; each is removed within about 12
          months, and if we ever restore one, we delete you from it again.
        </p>
      </section>

      <section>
        <h2>Questions</h2>
        <p>
          Contact us at{" "}
          <a href="mailto:ayomideibigbemi00@gmail.com">
            ayomideibigbemi00@gmail.com
          </a>
          .
        </p>
      </section>
    </main>
  );
}
