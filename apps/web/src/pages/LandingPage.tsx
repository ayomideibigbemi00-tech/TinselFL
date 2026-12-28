import lockup from "../assets/tinsel-edu-lockup.svg";
import lockupReversed from "../assets/tinsel-edu-lockup-reversed.svg";
import { PlainLink } from "../components/PlainLink";
import { ThemeToggle } from "../components/ThemeToggle";
import { useTheme } from "../lib/theme";
import { PRIVACY_PATH, SIGN_IN_PATH, SIGN_UP_PATH } from "../session/paths";

/*
 * The public front page for signed-out visitors. The look follows the design
 * guide E approved on 2026-12-28 (see "Landing page" in styles.css): one idea
 * per section, one blue button, real photos and real screenshots.
 *
 * Everything it says is true of Tinsel today. The app pictures are screenshots
 * with simulated data, made by tools/landing-pictures (run it again when those
 * screens change; its README also covers the two photos). No user counts,
 * ratings or testimonials: there are none yet.
 */

/*
 * The subjects learners can study now, each with what every class covers.
 * The page reads as a finished product (E, 2026-12-13): it names only what is
 * live and never says "coming soon". To launch a subject, add it here.
 * tests/test_landing_page.py checks the concept counts against curricula/.
 */
const SUBJECTS: { name: string; classes: { level: string; concepts: number; topics: string }[] }[] = [
  {
    name: "Mathematics",
    classes: [
      {
        level: "JSS1",
        concepts: 48,
        topics: "Whole numbers, fractions and decimals, base two, simple equations, angles",
      },
      {
        level: "JSS2",
        concepts: 32,
        topics: "Ratio and percentages, algebraic fractions, straight-line graphs, Pythagoras",
      },
      {
        level: "JSS3",
        concepts: 31,
        topics: "Variation, simultaneous equations, similar shapes, trigonometry",
      },
      {
        level: "SS1",
        concepts: 38,
        topics: "Indices and logarithms, quadratic equations, sets, loci, mensuration",
      },
      {
        level: "SS2",
        concepts: 37,
        topics: "Sequences and series, surds, circle geometry, probability",
      },
      {
        level: "SS3",
        concepts: 32,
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
  const logo = theme === "dark" ? lockupReversed : lockup;

  return (
    <div className="lp">
      <header className="lp-nav">
        <div className="lp-wrap lp-nav-inner">
          <PlainLink href="/" className="lp-logo" aria-label="Tinsel Edu home">
            <img src={logo} alt="Tinsel Edu" height={30} />
          </PlainLink>
          <nav className="lp-links" aria-label="On this page">
            <a href="#how-it-works">How it works</a>
            <a href="#schools">For schools</a>
            <a href="#curriculum">Curriculum</a>
            <a href="#faq">Questions</a>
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
          <div className="lp-hero-text">
            <h1>Know exactly what to learn next.</h1>
            <p className="lp-lede">
              Tinsel finds the topics you haven't mastered, teaches them step by
              step, and tells you why each one comes next.
            </p>
            <div className="lp-actions">
              <PlainLink href={SIGN_UP_PATH} className="button button-large">
                Get started
              </PlainLink>
              <a href="#demo" className="lp-more">
                Watch the demo
              </a>
            </div>
          </div>
          <Photo name="hero" alt="A smiling student working on a laptop" eager />
        </section>

        <div className="lp-facts">
          <dl className="lp-wrap">
            <div>
              <dt>JSS1 to SS3</dt>
              <dd>{SUBJECT_LIST} for all six classes</dd>
            </div>
            <div>
              <dt>NERDC curriculum</dt>
              <dd>In the order schools teach it</dd>
            </div>
            <div>
              <dt>Free to learn</dt>
              <dd>Create an account in a minute</dd>
            </div>
            <div>
              <dt>Any phone or computer</dt>
              <dd>Nothing to install</dd>
            </div>
          </dl>
        </div>

        <section className="lp-section" id="how-it-works" aria-labelledby="how-heading">
          <div className="lp-wrap lp-split">
            <div>
              <h2 id="how-heading">It picks the next topic and gives the reason</h2>
              <p>
                Every answer updates what Tinsel knows about you. If a topic is hard
                because an earlier one is weak, it takes you back to the earlier one
                first.
              </p>
              <p>
                Here, a JSS1 student is struggling with HCF, so Tinsel recommends
                prime factors.
              </p>
            </div>
            <figure className="lp-figure">
              <picture>
                <source
                  media="(max-width: 760px)"
                  srcSet={picture(`home-phone-${theme}`)}
                  width={780}
                  height={908}
                />
                <img
                  className="lp-shot"
                  src={picture(`home-${theme}`)}
                  width={1952}
                  height={1558}
                  loading="lazy"
                  alt="A student's home page. Tinsel recommends prime numbers and prime factors next, and says why."
                />
              </picture>
              <figcaption>A student's home page, with example data.</figcaption>
            </figure>
          </div>
        </section>

        <section className="lp-section lp-section-follows" id="demo" aria-labelledby="demo-heading">
          <div className="lp-wrap lp-split">
            <div>
              <h2 id="demo-heading">See it in 95 seconds</h2>
              <p>
                A JSS1 student picks a class, reads a lesson, takes a short
                evaluation and sees what to learn next.
              </p>
            </div>
            <DemoVideo />
          </div>
        </section>

        <section className="lp-section lp-grey" aria-labelledby="lesson-heading">
          <div className="lp-wrap lp-lesson-split">
            <div>
              <h2 id="lesson-heading">Short lessons, then questions that build up</h2>
              <ul className="lp-points">
                <li>
                  <h3>Read a short lesson</h3>
                  Choose simple or regular wording, then follow worked examples from
                  easy to hard.
                </li>
                <li>
                  <h3>Answer ten questions</h3>
                  They start easy and build up. Each one shows its difficulty.
                </li>
                <li>
                  <h3>Check the working</h3>
                  If you get one wrong, Tinsel shows you how to work it out, step by
                  step.
                </li>
                <li>
                  <h3>See where you stand</h3>
                  Each topic is marked mastered, developing or needs work.
                </li>
              </ul>
            </div>
            <figure className="lp-figure">
              <img
                className="lp-shot"
                src={picture(`question-${theme}`)}
                width={696}
                height={1867}
                loading="lazy"
                alt="A question answered wrongly. Tinsel gives the right answer and shows how to work it out in three steps."
              />
            </figure>
          </div>
        </section>

        <section className="lp-section" id="schools" aria-labelledby="schools-heading">
          <div className="lp-wrap lp-split">
            <div>
              <h2 id="schools-heading">Teachers see who is stuck, and on what</h2>
              <p>
                The class report shows every student against every topic, so you know
                what to teach again and who needs help.
              </p>
              <p>
                Each school has its own private space. Students join with an invite
                code, and records are never mixed with another school's.
              </p>
              <PlainLink href={SIGN_UP_PATH} className="lp-more">
                Join with an invite code
              </PlainLink>
            </div>
            <figure className="lp-figure">
              <div className="lp-shot lp-shot-inset">
                <img
                  src={picture(`class-${theme}`)}
                  width={1340}
                  height={1294}
                  loading="lazy"
                  alt="A table of six students and eleven topics. A colour in each box shows whether the student has mastered the topic, is developing, needs work or has not started."
                />
              </div>
              <figcaption>A JSS1 class report, with example data.</figcaption>
            </figure>
          </div>
        </section>

        <section className="lp-section lp-grey" id="curriculum" aria-label="Curriculum">
          <div className="lp-wrap">
            {SUBJECTS.map((subject) => (
              <CurriculumTable key={subject.name} {...subject} />
            ))}
            <p className="lp-note">
              Every concept has a lesson, worked examples and practice questions.
            </p>
          </div>
        </section>

        <section className="lp-section" id="faq" aria-labelledby="faq-heading">
          <div className="lp-wrap lp-split">
            <h2 id="faq-heading">Common questions</h2>
            <div>
              {FAQ.map((item) => (
                <div key={item.question} className="lp-faq-item">
                  <h3>{item.question}</h3>
                  <p>{item.answer}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="lp-end" aria-labelledby="end-heading">
          <Photo name="student" alt="A student with a backpack and a notebook outside a school building" />
          <div className="lp-end-text">
            <h2 id="end-heading">Start with your class. It takes a minute.</h2>
            <p>Choose your class, and Tinsel picks your first topic.</p>
            <PlainLink href={SIGN_UP_PATH} className="button button-large">
              Get started
            </PlainLink>
          </div>
        </section>
      </main>

      <footer className="lp-footer">
        <div className="lp-wrap">
          <div className="lp-footer-grid">
            <div className="lp-footer-brand">
              <img src={lockupReversed} alt="Tinsel Edu" height={28} />
              <p>For the acquisition of infinite knowledge.</p>
            </div>
            <nav aria-label="Learn">
              <a href="#how-it-works">How it works</a>
              <a href="#curriculum">Curriculum</a>
              <a href="#faq">Questions</a>
            </nav>
            <nav aria-label="Schools">
              <a href="#schools">For schools</a>
              <a href="#schools">For teachers</a>
            </nav>
            <nav aria-label="Account">
              <PlainLink href={SIGN_IN_PATH}>Sign in</PlainLink>
              <PlainLink href={SIGN_UP_PATH}>Create account</PlainLink>
              <PlainLink href={PRIVACY_PATH}>Privacy and cookies</PlainLink>
            </nav>
          </div>
          <div className="lp-footer-base">
            <span>© {new Date().getFullYear()} Tinsel. Made for learners in Nigeria.</span>
            <span>Photos: Fotografía Editorial and Oluwaseyi Akinlolu, Unsplash</span>
            {/* On phones the nav has no room, so the switch sits here. */}
            <ThemeToggle className="lp-footer-theme" />
          </div>
        </div>
      </footer>
    </div>
  );
}

/** A picture in public/media/landing, by name. */
function picture(name: string): string {
  return `/media/landing/${name}.webp`;
}

/** One of the two photos, in a size that suits the screen. */
function Photo({ name, alt, eager = false }: { name: string; alt: string; eager?: boolean }) {
  return (
    <img
      className="lp-photo"
      src={picture(`${name}-1400`)}
      srcSet={`${picture(`${name}-800`)} 800w, ${picture(`${name}-1400`)} 1400w`}
      sizes="(max-width: 760px) 100vw, 50vw"
      width={1400}
      height={1400}
      loading={eager ? "eager" : "lazy"}
      fetchPriority={eager ? "high" : "auto"}
      alt={alt}
    />
  );
}

function CurriculumTable({ name, classes }: (typeof SUBJECTS)[number]) {
  const id = `covers-${name.toLowerCase().replace(/\W+/g, "-")}`;

  return (
    <>
      <h2 id={id}>What Tinsel covers in {name}</h2>
      <table className="lp-table" aria-labelledby={id}>
        <thead>
          <tr>
            <th scope="col">Class</th>
            <th scope="col">Some of the topics</th>
            <th scope="col">Concepts</th>
          </tr>
        </thead>
        <tbody>
          {classes.map((item) => (
            <tr key={item.level}>
              <th scope="row">{item.level}</th>
              <td>{item.topics}</td>
              <td>{item.concepts}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

/*
 * The demo video, recorded from the real app by tools/demo-video/record.mjs
 * (re-run it when the screens change, then update DEMO_STEPS to match its
 * captions). The captions are part of the picture, because many people watch
 * with the sound off; the soft tune under them is our own (music.py). It
 * downloads only when someone presses play, so a visitor on mobile data doesn't
 * pay for it. The still before it plays is a screenshot (tools/landing-pictures).
 */
const DEMO_VIDEO = "/media/tinsel-demo.mp4";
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
  const { theme } = useTheme();

  return (
    <figure className="lp-figure">
      <video
        className="lp-shot"
        controls
        playsInline
        preload="none"
        poster={picture(`lesson-${theme}`)}
        width={1280}
        height={720}
        aria-label="Demo of Tinsel Edu for students"
      >
        <source src={DEMO_VIDEO} type="video/mp4" />
      </video>
      <figcaption>
        Recorded from the real app with example data. It has soft music, and every
        step is written on screen. About {DEMO_SIZE}, downloaded only when you press
        play.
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
