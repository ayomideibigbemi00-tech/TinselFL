import type { ReactNode } from "react";

import lockup from "../assets/tinsel-edu-lockup.svg";
import lockupReversed from "../assets/tinsel-edu-lockup-reversed.svg";
import mark from "../assets/tinsel-mark.svg";
import markReversed from "../assets/tinsel-mark-reversed.svg";
import { BandPill } from "../components/BandPill";
import { PlainLink } from "../components/PlainLink";
import { ThemeToggle } from "../components/ThemeToggle";
import { useTheme } from "../lib/theme";
import { PRIVACY_PATH, SIGN_IN_PATH, SIGN_UP_PATH } from "../session/paths";

/*
 * The public front page for signed-out visitors: hero, demo video, how it
 * works, the gap-finding idea, curriculum, schools, FAQ, call to action,
 * footer. Kept calm on purpose (E, 2026-12-13): one idea per section, plenty
 * of space, few boxes and colours, and no "testing" or "development" wording.
 *
 * Everything it says is true of Tinsel today. The product pictures are drawn
 * in HTML from the real screens with example data; the "why" lines are ones
 * the recommender really gives. No user counts, ratings or testimonials:
 * there are none yet.
 */

/*
 * The subjects learners can study now, each with what every class covers.
 * The page reads as a finished product (E, 2026-12-13): it names only what is
 * live and never says "coming soon". To launch a subject, add it here.
 */
const SUBJECTS: { name: string; classes: { level: string; topics: string }[] }[] = [
  {
    name: "Mathematics",
    classes: [
      {
        level: "JSS1",
        topics: "Whole numbers, fractions and decimals, base two, simple equations, angles",
      },
      {
        level: "JSS2",
        topics: "Ratio and percentages, algebraic fractions, straight-line graphs, Pythagoras",
      },
      {
        level: "JSS3",
        topics: "Variation, simultaneous equations, similar shapes, trigonometry",
      },
      {
        level: "SS1",
        topics: "Indices and logarithms, quadratic equations, sets, loci, mensuration",
      },
      {
        level: "SS2",
        topics: "Sequences and series, surds, circle geometry, probability",
      },
      {
        level: "SS3",
        topics: "Matrices, financial arithmetic, introductory calculus, vectors",
      },
    ],
  },
];

/** "Mathematics", "Mathematics and English Language", "A, B and C". */
function listOf(names: string[]): string {
  return names.length < 2
    ? names.join("")
    : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

const SUBJECT_LIST = listOf(SUBJECTS.map((subject) => subject.name));

const FAQ: { question: string; answer: string }[] = [
  {
    question: "Is Tinsel free?",
    answer: "Yes. Creating an account and learning on Tinsel is free.",
  },
  {
    question: "Which classes and subjects are covered?",
    answer: `${SUBJECT_LIST} for every class from JSS1 to SS3, written to the NERDC curriculum.`,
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
                  Get started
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
                  NERDC curriculum, JSS1 to SS3
                </li>
                <li>
                  <Tick />
                  Works on any phone
                </li>
              </ul>
            </div>
            <HeroStage />
          </div>
        </section>

        <section className="lp-wrap lp-section lp-demo" id="demo" aria-labelledby="demo-heading">
          <SectionHead kicker="See it in action" id="demo-heading" title="A quick look at Tinsel" centered>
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
            </li>
          </ol>
        </section>

        <section className="lp-wrap lp-section lp-split" aria-labelledby="gap-heading">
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
              time, and always says why.
            </SectionHead>
          </div>
        </section>

        <section className="lp-wrap lp-section lp-split" id="curriculum" aria-labelledby="curriculum-heading">
          <SectionHead
            kicker="Curriculum"
            id="curriculum-heading"
            title="Every topic from JSS1 to SS3"
          >
            Written to the NERDC curriculum and taught in the order schools teach
            it, with a lesson, worked examples and practice for every concept.
          </SectionHead>
          <div className="lp-subjects">
            {SUBJECTS.map((subject) => (
              <div key={subject.name}>
                <h3>{subject.name}</h3>
                <dl className="lp-classes">
                  {subject.classes.map((item) => (
                    <div key={item.level}>
                      <dt>{item.level}</dt>
                      <dd>{item.topics}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            ))}
          </div>
        </section>

        <section className="lp-wrap lp-section lp-split" id="schools" aria-labelledby="schools-heading">
          <div>
            <SectionHead
              kicker="For schools and teachers"
              id="schools-heading"
              title="Built for classrooms as well as home study"
            >
              Each school gets its own private learning space. Students join with
              an invite code, and teachers confirm who is in each class.
            </SectionHead>
            <div className="lp-ctas">
              <PlainLink href={SIGN_UP_PATH} className="button button-large">
                Join with an invite code
              </PlainLink>
            </div>
          </div>
          <ul className="lp-list">
            <li>
              <Tick />
              Each school's records are kept separately, never pooled with another
              school's.
            </li>
            <li>
              <Tick />
              Teachers see the students in each class and can move them between
              classes.
            </li>
            <li>
              <Tick />
              No ads, and only the cookies needed to keep you signed in.
            </li>
          </ul>
        </section>

        <section className="lp-wrap lp-section lp-faq" id="faq" aria-labelledby="faq-heading">
          <SectionHead kicker="FAQ" id="faq-heading" title="Questions, answered" />
          <div className="lp-faq-list">
            {FAQ.map((item) => (
              <details key={item.question} className="lp-qa">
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
              <p>Create your account in under a minute.</p>
            </div>
            <PlainLink href={SIGN_UP_PATH} className="button button-large button-white">
              Get started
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
 * captions). The captions are part of the picture, because many people watch
 * with the sound off; the soft tune under them is our own (music.py). It downloads only when someone presses play, so a
 * visitor on mobile data doesn't pay for it.
 */
const DEMO_VIDEO = "/media/tinsel-demo.mp4";
const DEMO_POSTER = "/media/tinsel-demo-poster.jpg";
const DEMO_SIZE = "3.3 MB";

const DEMO_STEPS = [
  "Create an account with email or Google, then tell Tinsel your class.",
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
        Soft background music, and every step is written on screen. About{" "}
        {DEMO_SIZE}, and it only downloads when you press play.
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

    </div>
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
