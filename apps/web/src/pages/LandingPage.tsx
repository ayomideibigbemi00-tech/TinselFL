import type { ReactNode } from "react";

import lockup from "../assets/tinsel-edu-lockup.svg";
import lockupReversed from "../assets/tinsel-edu-lockup-reversed.svg";
import mark from "../assets/tinsel-mark.svg";
import markReversed from "../assets/tinsel-mark-reversed.svg";
import { BandPill } from "../components/BandPill";
import { ConceptGraph } from "../components/ConceptGraph";
import { PlainLink } from "../components/PlainLink";
import { ThemeToggle } from "../components/ThemeToggle";
import { useTheme } from "../lib/theme";
import { PRIVACY_PATH, SIGN_IN_PATH, SIGN_UP_PATH } from "../session/paths";

/*
 * The public front page for signed-out visitors, laid out the way established
 * learning sites are (hero with product imagery, who it's for, how it works,
 * coverage, schools, FAQ, closing call to action, footer).
 *
 * Everything it says is true of Tinsel today. The product pictures are drawn
 * in HTML from the real screens with example data; the "why" lines are ones
 * the recommender really gives. No user counts, ratings or testimonials:
 * there are none yet.
 */

const CLASSES = [
  {
    level: "JSS1",
    subject: "Mathematics",
    topics: "Whole numbers, fractions and decimals, base two, simple equations, angles",
  },
  {
    level: "JSS2",
    subject: "Mathematics",
    topics: "Ratio and percentages, algebraic fractions, straight-line graphs, Pythagoras",
  },
  {
    level: "JSS3",
    subject: "Mathematics",
    topics: "Variation, simultaneous equations, similar shapes, trigonometry",
  },
  {
    level: "SS1",
    subject: "General Mathematics",
    topics: "Indices and logarithms, quadratic equations, sets, loci, mensuration",
  },
  {
    level: "SS2",
    subject: "General Mathematics",
    topics: "Sequences and series, surds, circle geometry, probability",
  },
  {
    level: "SS3",
    subject: "General Mathematics",
    topics: "Matrices, financial arithmetic, introductory calculus, vectors",
  },
];

const FAQ: { question: string; answer: string }[] = [
  {
    question: "Is Tinsel free?",
    answer:
      "Yes. Tinsel is free for students, teachers and schools while it is being tested.",
  },
  {
    question: "Which classes and subjects are covered?",
    answer:
      "Mathematics for JSS1, JSS2, JSS3, SS1, SS2 and SS3, written to the NERDC curriculum. English Language is being prepared, and other subjects will follow.",
  },
  {
    question: "Do I need to be at a school to use it?",
    answer:
      "No. Anyone can learn as an independent learner. If your school uses Tinsel, join it with the invite code your teacher gives you. Your independent progress stays separate from your school's.",
  },
  {
    question: "Does it work on my phone?",
    answer:
      "Yes. Tinsel runs in the web browser on any phone, tablet or computer, so there is nothing to install.",
  },
  {
    question: "How does Tinsel decide what I learn next?",
    answer:
      "It estimates how well you know each concept from the questions you answer, giving more weight to harder questions. It starts at your class, recommends the concept you need most, and tells you why. If you keep getting stuck, it brings back the earlier concept that one builds on.",
  },
];

export function LandingPage() {
  const { theme } = useTheme();

  return (
    <div className="lp">
      <header className="lp-nav">
        <div className="lp-wrap lp-nav-inner">
          <PlainLink href="/" className="lp-logo" aria-label="Tinsel Edu home">
            <img src={theme === "dark" ? lockupReversed : lockup} alt="Tinsel Edu" height={30} />
          </PlainLink>
          <nav className="lp-links" aria-label="On this page">
            <a href="#how-it-works">How it works</a>
            <a href="#curriculum">Curriculum</a>
            <a href="#schools">For schools</a>
            <a href="#faq">FAQ</a>
          </nav>
          <div className="lp-account">
            <ThemeToggle className="lp-nav-theme" />
            <PlainLink href={SIGN_IN_PATH} className="lp-signin">
              Sign in
            </PlainLink>
            <PlainLink href={SIGN_UP_PATH} className="button button-small">
              Get started
            </PlainLink>
          </div>
        </div>
      </header>

      <main>
        <section className="lp-hero">
          <div className="lp-wrap lp-hero-inner">
            <div className="lp-hero-text">
              <p className="lp-pill">
                <b>New</b> Mathematics for JSS1 to SS3
              </p>
              <h1>
                Know exactly what to <span>learn next.</span>
              </h1>
              <p className="lp-lede">
                Tinsel follows your understanding one concept at a time. It shows
                you where you stand, explains why each lesson comes next, and takes
                you back a step when you need it.
              </p>
              <div className="lp-ctas">
                <PlainLink href={SIGN_UP_PATH} className="button button-large">
                  Get started for free
                </PlainLink>
                <PlainLink
                  href={SIGN_IN_PATH}
                  className="button button-secondary button-large"
                >
                  I already have an account
                </PlainLink>
              </div>
              <ul className="lp-ticks">
                <li>
                  <Tick />
                  NERDC-aligned
                </li>
                <li>
                  <Tick />
                  Works on any phone
                </li>
                <li>
                  <Tick />
                  Free while in testing
                </li>
              </ul>
            </div>
            <HeroStage />
          </div>
        </section>

        <section className="lp-wrap lp-roles" aria-labelledby="roles-heading">
          <h2 id="roles-heading">Get started as a</h2>
          <ul className="lp-role-grid">
            <li>
              <PlainLink href={SIGN_UP_PATH} className="lp-role">
                <span className="lp-role-icon lp-tone-blue" aria-hidden="true">
                  <svg width="26" height="26" viewBox="0 0 26 26" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
                    <path d="M3 9l10-5 10 5-10 5z" />
                    <path d="M7 11v5c2 2 10 2 12 0v-5" />
                  </svg>
                </span>
                <span className="lp-role-text">
                  <b>Student</b>
                  <span>Learn at your own class level</span>
                </span>
                <Arrow />
              </PlainLink>
            </li>
            <li>
              <PlainLink href={SIGN_UP_PATH} className="lp-role">
                <span className="lp-role-icon lp-tone-violet" aria-hidden="true">
                  <svg width="26" height="26" viewBox="0 0 26 26" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
                    <rect x="3" y="4" width="20" height="13" rx="2" />
                    <path d="M9 22h8M13 17v5" />
                  </svg>
                </span>
                <span className="lp-role-text">
                  <b>Teacher</b>
                  <span>Join with your school's teacher code</span>
                </span>
                <Arrow />
              </PlainLink>
            </li>
            <li>
              <a href="#schools" className="lp-role">
                <span className="lp-role-icon lp-tone-amber" aria-hidden="true">
                  <svg width="26" height="26" viewBox="0 0 26 26" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
                    <path d="M3 22h20M5 22V10l8-5 8 5v12" />
                    <path d="M10 22v-6h6v6" />
                  </svg>
                </span>
                <span className="lp-role-text">
                  <b>School</b>
                  <span>Bring Tinsel to your students</span>
                </span>
                <Arrow />
              </a>
            </li>
          </ul>
        </section>

        <section className="lp-wrap lp-section lp-demo" id="demo" aria-labelledby="demo-heading">
          <SectionHead kicker="See it in action" id="demo-heading" title="Ninety seconds with Tinsel" centered>
            A JSS1 student picks a class, reads a lesson, takes a short evaluation
            and sees what to learn next. Recorded from the real app with example
            data.
          </SectionHead>
          <DemoVideo />
        </section>

        <section className="lp-wrap lp-section" id="how-it-works" aria-labelledby="how-heading">
          <SectionHead
            kicker="How it works"
            id="how-heading"
            title="Three steps, then it adapts to you"
            centered
          >
            No placement exam and nothing to set up. Tell Tinsel your class and
            start.
          </SectionHead>
          <ol className="lp-steps">
            <li className="lp-step">
              <span className="lp-step-number" aria-hidden="true">
                1
              </span>
              <h3>Choose your class</h3>
              <p>
                Recommendations start at your level. Earlier work only comes back
                when your answers show a gap.
              </p>
              <div className="lp-step-art" aria-hidden="true">
                <span className="lp-chip">JSS1</span>
                <span className="lp-chip lp-chip-on">JSS2</span>
                <span className="lp-chip">JSS3</span>
                <span className="lp-chip">SS1</span>
              </div>
            </li>
            <li className="lp-step">
              <span className="lp-step-number" aria-hidden="true">
                2
              </span>
              <h3>Learn first, or test first</h3>
              <p>
                Read a short lesson and its worked examples, or go straight to
                questions that start easy and build up.
              </p>
              <div className="lp-step-art lp-step-art-column" aria-hidden="true">
                <span className="lp-path">Lesson › Worked examples › Questions</span>
                <span className="lp-progress">
                  <span style={{ width: "60%" }} />
                </span>
                <span className="lp-caption">Worked example 6 of 10</span>
              </div>
            </li>
            <li className="lp-step">
              <span className="lp-step-number" aria-hidden="true">
                3
              </span>
              <h3>See where you stand</h3>
              <p>
                Every concept shows a clear band. No points to chase and no streaks
                to protect.
              </p>
              <div className="lp-step-art" aria-hidden="true">
                <BandPill band="needs_work" />
                <BandPill band="developing" />
                <BandPill band="mastered" />
              </div>
            </li>
          </ol>
        </section>

        <section className="lp-wrap lp-split" aria-labelledby="gap-heading">
          <div className="lp-visual" aria-hidden="true">
            <div className="lp-chain">
              <div className="lp-node">
                <span>Percentages of quantities</span>
                <BandPill band="mastered" />
              </div>
              <div className="lp-link" />
              <div className="lp-node lp-node-hot">
                <span>
                  Profit and loss
                  <small>Three answers in, and still struggling</small>
                </span>
                <BandPill band="needs_work" />
              </div>
              <div className="lp-link" />
              <div className="lp-node lp-node-faded">
                <span>Simple interest</span>
                <BandPill band="not_started" />
              </div>
            </div>
          </div>
          <div>
            <SectionHead
              kicker="Finds the real gap"
              id="gap-heading"
              title="When something doesn't click, Tinsel looks underneath"
            >
              Every concept is linked to the ideas it builds on. If you keep getting
              stuck, Tinsel brings back the earlier concept you need, one step at a
              time.
            </SectionHead>
            <ul className="lp-list">
              <li>
                <Tick />
                Lessons and worked examples for every concept
              </li>
              <li>
                <Tick />A plain reason for every recommendation
              </li>
              <li>
                <Tick />A warning, not a wall, if you jump ahead
              </li>
            </ul>
          </div>
        </section>

        <section className="lp-wrap lp-split lp-split-reverse" aria-labelledby="map-heading">
          <div>
            <SectionHead
              kicker="Progress you can read"
              id="map-heading"
              title="Your whole subject on one page"
            >
              See which concepts you've mastered, which are developing and which
              need work. Bands, not scores, so you always know what they mean.
            </SectionHead>
          </div>
          <div className="lp-visual" aria-hidden="true">
            <MasteryMapPicture />
          </div>
        </section>

        <section className="lp-band" id="curriculum" aria-labelledby="curriculum-heading">
          <div className="lp-wrap">
            <SectionHead
              kicker="Curriculum"
              id="curriculum-heading"
              title="Every Maths topic from JSS1 to SS3"
            >
              Written to the NERDC curriculum and taught in the order schools teach
              it, with worked examples and practice for every concept.
            </SectionHead>
            <ul className="lp-class-grid">
              {CLASSES.map((item) => (
                <li key={item.level} className="lp-class">
                  <div className="lp-class-head">
                    <b>{item.level}</b>
                    <span>{item.subject}</span>
                  </div>
                  <p>{item.topics}</p>
                </li>
              ))}
            </ul>
            <p className="lp-soon">
              Coming next: <span>English Language</span>
              <span>More subjects</span>
            </p>
          </div>
        </section>

        <section className="lp-wrap lp-section lp-schools" id="schools" aria-labelledby="schools-heading">
          <div>
            <SectionHead
              kicker="For schools and teachers"
              id="schools-heading"
              title="Built for classrooms as well as home study"
            >
              Each school gets its own private learning space. Students join with
              an invite code, and teachers confirm who is in each class. During
              testing, Tinsel is setting schools up one at a time.
            </SectionHead>
            <div className="lp-ctas">
              <PlainLink href={SIGN_UP_PATH} className="button button-large">
                Join with an invite code
              </PlainLink>
            </div>
          </div>
          <ul className="lp-features">
            <Feature title="Your data stays yours" icon={<LockIcon />}>
              Each school's records are stored separately, never pooled with
              another school's.
            </Feature>
            <Feature title="Invite codes" icon={<GridIcon />}>
              Students and teachers join in seconds with a code from the school.
            </Feature>
            <Feature title="Class lists" icon={<PeopleIcon />}>
              Teachers see the students in each class, from JSS1 to SS3, and can
              move them between classes.
            </Feature>
            <Feature title="Class mastery views" icon={<BarsIcon />} soon>
              See where each class is strong and where it needs help.
            </Feature>
          </ul>
        </section>

        <section className="lp-wrap lp-section" aria-labelledby="values-heading">
          <SectionHead
            kicker="What we stand for"
            id="values-heading"
            title="Learning first. Nothing else."
            centered
          />
          <ul className="lp-values">
            <li>
              <Spark />
              <b>No ads</b>
              <span>Nothing on Tinsel competes for a learner's attention.</span>
            </li>
            <li>
              <Spark />
              <b>No streaks or points</b>
              <span>Progress is shown as mastery, not as a game to keep up.</span>
            </li>
            <li>
              <Spark />
              <b>Private by design</b>
              <span>Only the cookies needed to keep you signed in.</span>
            </li>
            <li>
              <Spark />
              <b>Free while testing</b>
              <span>Every feature, for every learner, during testing.</span>
            </li>
          </ul>
        </section>

        <section className="lp-wrap lp-section lp-faq" id="faq" aria-labelledby="faq-heading">
          <SectionHead kicker="FAQ" id="faq-heading" title="Questions, answered" />
          <div className="lp-faq-list">
            {FAQ.map((item, index) => (
              <details key={item.question} className="lp-qa" open={index === 0}>
                <summary>{item.question}</summary>
                <p>{item.answer}</p>
              </details>
            ))}
          </div>
        </section>

        <section className="lp-wrap">
          <div className="lp-cta">
            <div>
              <h2>Start learning today</h2>
              <p>Create a free account in under a minute.</p>
            </div>
            <PlainLink href={SIGN_UP_PATH} className="button button-large button-white">
              Get started for free
            </PlainLink>
          </div>
        </section>
      </main>

      <footer className="lp-footer">
        <div className="lp-wrap">
          <div className="lp-footer-grid">
            <div className="lp-footer-brand">
              <img src={lockupReversed} alt="Tinsel Edu" height={30} />
              <p>For the acquisition of infinite knowledge.</p>
            </div>
            <nav aria-label="Learn">
              <h3>Learn</h3>
              <a href="#how-it-works">How it works</a>
              <a href="#curriculum">Curriculum</a>
              <a href="#faq">FAQ</a>
            </nav>
            <nav aria-label="Schools">
              <h3>Schools</h3>
              <a href="#schools">For schools</a>
              <a href="#schools">For teachers</a>
            </nav>
            <nav aria-label="Account">
              <h3>Account</h3>
              <PlainLink href={SIGN_IN_PATH}>Sign in</PlainLink>
              <PlainLink href={SIGN_UP_PATH}>Create account</PlainLink>
              <PlainLink href={PRIVACY_PATH}>Privacy and cookies</PlainLink>
            </nav>
          </div>
          <div className="lp-footer-base">
            <span>© {new Date().getFullYear()} Tinsel</span>
            <span>Made for learners in Nigeria</span>
            {/* On phones the nav has no room, so the switch sits here. */}
            <ThemeToggle className="lp-footer-theme" />
          </div>
        </div>
      </footer>
    </div>
  );
}

function SectionHead({
  kicker,
  id,
  title,
  centered = false,
  children,
}: {
  kicker: string;
  id: string;
  title: string;
  centered?: boolean;
  children?: ReactNode;
}) {
  return (
    <div className={`lp-head${centered ? " lp-head-center" : ""}`}>
      <p className="lp-kicker">{kicker}</p>
      <h2 id={id}>{title}</h2>
      {children && <p className="lp-sub">{children}</p>}
    </div>
  );
}

/*
 * The demo video, recorded from the real app by tools/demo-video/record.mjs
 * (re-run it when the screens change, then update DEMO_STEPS to match its
 * captions). The captions are part of the picture, because most people watch
 * with the sound off. It downloads only when someone presses play, so a
 * visitor on mobile data doesn't pay for it.
 */
const DEMO_VIDEO = "/media/tinsel-demo.mp4";
const DEMO_POSTER = "/media/tinsel-demo-poster.jpg";
const DEMO_SIZE = "2.5 MB";

const DEMO_STEPS = [
  "Sign up free with email or Google, then tell Tinsel your class.",
  "Tinsel recommends what to learn next and says why.",
  "Read a short lesson in simple or regular wording, then worked examples.",
  "See every concept as a band. Gaps come first: a weak building block comes before the topics that need it.",
  "Take a short evaluation. Each question shows its difficulty, and a wrong answer shows how to work it out.",
  "See the result as a band, and what to do next.",
];

function DemoVideo() {
  return (
    <figure className="lp-video">
      <video
        controls
        playsInline
        preload="none"
        poster={DEMO_POSTER}
        width={1280}
        height={720}
        aria-label="Demo of Tinsel Edu for students"
      >
        <source src={DEMO_VIDEO} type="video/mp4" />
      </video>
      <figcaption className="lp-video-note">
        No sound needed: the steps are written on screen. About {DEMO_SIZE}, and
        it only downloads when you press play.
      </figcaption>
      <details className="lp-transcript">
        <summary>What the video shows</summary>
        <ol>
          {DEMO_STEPS.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </details>
    </figure>
  );
}

/** The hero picture: the dashboard on a laptop and a question on a phone. */
function HeroStage() {
  const brandMark = useTheme().theme === "dark" ? markReversed : mark;

  return (
    <div className="lp-stage" role="img" aria-label="Tinsel on a laptop and a phone, with example data">
      <ConceptGraph className="lp-graph" />

      <div className="lp-laptop" aria-hidden="true">
        <div className="lp-screen-bar">
          <img src={brandMark} alt="" height={16} />
          <span className="lp-screen-tab-on">Home</span>
          <span>Learn</span>
          <span>My school</span>
        </div>
        <div className="lp-screen">
          <div className="lp-screen-greeting">
            Good evening, Ada
            <small>JSS2 · You have mastered 12 of 31 concepts</small>
          </div>
          <div className="lp-screen-card">
            <span className="lp-screen-kicker">Recommended next</span>
            <span className="lp-screen-title">Profit and loss</span>
            <span className="lp-screen-sub">JSS2 · Arithmetic in the home and office</span>
            <span className="lp-screen-why">
              <b>Why this?</b> This concept has the lowest estimated mastery among
              the attempted concepts.
            </span>
            <span className="lp-screen-button">Start Profit and loss</span>
          </div>
          <div className="lp-screen-card">
            <span className="lp-screen-kicker lp-screen-kicker-navy">Your concepts</span>
            <span className="lp-screen-row">
              Ratio and sharing <BandPill band="developing" />
            </span>
            <span className="lp-screen-row">
              Percentages <BandPill band="mastered" />
            </span>
            <span className="lp-screen-row">
              Profit and loss <BandPill band="needs_work" />
            </span>
            <span className="lp-screen-row">
              Standard form <BandPill band="mastered" />
            </span>
          </div>
        </div>
      </div>

      <div className="lp-phone" aria-hidden="true">
        <div className="lp-phone-screen">
          <div className="lp-phone-top">
            <img src={brandMark} alt="" height={16} />
            <span>Question 4 of 16</span>
          </div>
          <div className="lp-phone-body">
            <span className="lp-screen-kicker">Profit and loss</span>
            <span className="lp-phone-question">
              A trader buys a radio for ₦8,000 and sells it for ₦10,000. What is the
              percentage profit?
            </span>
            <span className="lp-phone-choice">20%</span>
            <span className="lp-phone-choice lp-phone-choice-right">25%</span>
            <span className="lp-phone-choice">2%</span>
            <span className="lp-phone-choice">80%</span>
            <span className="lp-phone-result">
              <b>Correct.</b> Profit ₦2,000 ÷ cost ₦8,000 = 25%.
            </span>
          </div>
        </div>
      </div>

      <div className="lp-float" aria-hidden="true">
        <span className="lp-float-icon">
          <Spark />
        </span>
        <span>
          <b>Profit and loss</b>
          <small>Moved up to Developing</small>
        </span>
      </div>
    </div>
  );
}

const MAP_ROWS: { topic: string; cells: string }[] = [
  { topic: "Ratio and percentages", cells: "mmdm" },
  { topic: "Home and office", cells: "mnd" },
  { topic: "Algebra", cells: "ddn" },
  { topic: "Graphs", cells: "md" },
  { topic: "Geometry", cells: "mmmd" },
];

const CELL_CLASS: Record<string, string> = {
  m: "lp-cell-mastered",
  d: "lp-cell-developing",
  n: "lp-cell-needs",
};

function MasteryMapPicture() {
  return (
    <div className="lp-map">
      <div className="lp-map-head">
        <span>JSS2 Mathematics</span>
        <span>Example</span>
      </div>
      {MAP_ROWS.map((row) => (
        <div key={row.topic} className="lp-map-row">
          <span>{row.topic}</span>
          <span className="lp-cells">
            {Array.from({ length: 7 }, (_, index) => (
              <i key={index} className={CELL_CLASS[row.cells[index]] ?? ""} />
            ))}
          </span>
        </div>
      ))}
      <div className="lp-legend">
        <span>
          <i className="lp-cell-mastered" />
          Mastered
        </span>
        <span>
          <i className="lp-cell-developing" />
          Developing
        </span>
        <span>
          <i className="lp-cell-needs" />
          Needs work
        </span>
        <span>
          <i />
          Not started
        </span>
      </div>
    </div>
  );
}

function Feature({
  title,
  icon,
  soon = false,
  children,
}: {
  title: string;
  icon: ReactNode;
  soon?: boolean;
  children: ReactNode;
}) {
  return (
    <li className="lp-feature">
      <span className="lp-feature-icon" aria-hidden="true">
        {icon}
      </span>
      <b>
        {title}
        {soon && <span className="lp-soon-tag">Coming soon</span>}
      </b>
      <span>{children}</span>
    </li>
  );
}

function Tick() {
  return (
    <svg className="lp-tick" width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
      <circle cx="10" cy="10" r="10" style={{ fill: "var(--blue-tint)" }} />
      <path d="M6 10.5l2.6 2.6L14 7.6" style={{ stroke: "var(--link)" }} strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** The four-pointed spark from the Tinsel mark. */
function Spark() {
  return (
    <svg className="lp-spark" width="24" height="24" viewBox="0 0 10 10" aria-hidden="true">
      <path d="M5 0Q5.7 4.3 10 5Q5.7 5.7 5 10Q4.3 5.7 0 5Q4.3 4.3 5 0Z" fill="currentColor" />
    </svg>
  );
}

function Arrow() {
  return (
    <svg className="lp-arrow" width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M4 10h12M11 5l5 5-5 5" />
    </svg>
  );
}

function LockIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="8" width="14" height="10" rx="2" />
      <path d="M6 8V6a4 4 0 018 0v2" />
    </svg>
  );
}

function GridIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="3" width="14" height="14" rx="2" />
      <path d="M8 3v14M3 8h14" />
    </svg>
  );
}

function PeopleIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <circle cx="7" cy="7" r="3" />
      <circle cx="14" cy="11" r="2.5" />
      <path d="M2 18c1-3 3-4.5 5-4.5s4 1.5 5 4.5M12 18c.4-1.5 1.2-2.6 2.5-2.6" />
    </svg>
  );
}

function BarsIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M4 17V10M10 17V4M16 17v-6" />
    </svg>
  );
}
