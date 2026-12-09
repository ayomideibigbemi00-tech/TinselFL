"""JSS1 English Studies: tenses, sentence types, voice, question tags,
punctuation, spelling and vocabulary."""

from __future__ import annotations

import random

from .english_lib import Item, bank, mc, short, tf

# ------------------------------------------------------------------ tenses

PRESENT = [
    ("She", "walk", "to school every day.", "walks"),
    ("Ada", "watch", "the news every evening.", "watches"),
    ("He", "go", "to church on Sundays.", "goes"),
    ("My father", "carry", "a big bag to work.", "carries"),
    ("The baby", "cry", "when she is hungry.", "cries"),
    ("Musa", "play", "football after school.", "plays"),
    ("The mechanic", "fix", "cars in his workshop.", "fixes"),
    ("Mother", "do", "the cooking at home.", "does"),
    ("Bola", "have", "two brothers.", "has"),
    ("Water", "boil", "at 100 °C.", "boils"),
    ("The sun", "rise", "in the east.", "rises"),
    ("They", "live", "in Enugu.", "live"),
    ("We", "eat", "rice on Sundays.", "eat"),
    ("The pupils", "wear", "uniforms to school.", "wear"),
    ("I", "study", "every night.", "study"),
    ("Chidi", "study", "every night.", "studies"),
    ("A bird", "fly", "with its wings.", "flies"),
    ("He", "miss", "his village a lot.", "misses"),
    ("The bus", "stop", "at every junction.", "stops"),
    ("You", "speak", "English very well.", "speak"),
]


def simple_present() -> list[Item]:
    items = []
    for index, (subject, verb, rest, answer) in enumerate(PRESENT):
        singular = answer != verb
        items.append(
            short(
                0.1 + 0.035 * index,
                f"Fill the gap with the simple present form of '{verb}': {subject} ___ {rest}",
                answer,
                f"'{subject}' is {'a singular subject (he, she or it)' if singular else 'not he, she or it'}.",
                f"So the verb is '{answer}'."
                if not singular
                else f"Add -s or -es with the right spelling: '{answer}'.",
                title="Simple present",
            )
        )
    items += [
        mc(
            0.2,
            "Which sentence shows a habit?",
            "Ngozi drinks pap every morning.",
            [
                "Ngozi is drinking pap now.",
                "Ngozi drank pap yesterday.",
                "Ngozi will drink pap tomorrow.",
            ],
            "The simple present is used for things done regularly.",
            "'every morning' shows a habit.",
        ),
        mc(
            0.3,
            "Which sentence states a general truth?",
            "The earth moves round the sun.",
            [
                "The earth moved round the sun.",
                "The earth is moving round the sun now.",
                "The earth will move round the sun.",
            ],
            "General truths are written in the simple present.",
            "'moves' is simple present.",
        ),
        mc(
            0.45,
            "Choose the correct question: ___ your sister sell fruit?",
            "Does",
            ["Do", "Is", "Are"],
            "Questions in the simple present use 'do' or 'does'.",
            "'your sister' is singular, so 'Does'.",
        ),
        mc(
            0.5,
            "Choose the correct negative: My uncle ___ eat beef.",
            "does not",
            ["do not", "is not", "not"],
            "Negatives in the simple present use 'do not' or 'does not'.",
            "'My uncle' is singular, so 'does not'.",
        ),
        mc(
            0.55,
            "Which sentence is correct?",
            "Does she like okra?",
            ["Does she likes okra?", "Do she like okra?", "Does she liking okra?"],
            "After 'does', the main verb goes back to its base form.",
            "So: 'Does she like okra?'",
        ),
        mc(
            0.6,
            "Which sentence is correct?",
            "He doesn't know the answer.",
            [
                "He don't know the answer.",
                "He doesn't knows the answer.",
                "He not know the answer.",
            ],
            "With 'he', use 'doesn't' and the base form of the verb.",
            "So: 'He doesn't know the answer.'",
        ),
    ]
    return items


PAST = [
    ("go", "went"),
    ("eat", "ate"),
    ("write", "wrote"),
    ("buy", "bought"),
    ("bring", "brought"),
    ("teach", "taught"),
    ("catch", "caught"),
    ("think", "thought"),
    ("see", "saw"),
    ("take", "took"),
    ("give", "gave"),
    ("come", "came"),
    ("run", "ran"),
    ("sing", "sang"),
    ("swim", "swam"),
    ("drink", "drank"),
    ("begin", "began"),
    ("speak", "spoke"),
    ("break", "broke"),
    ("choose", "chose"),
    ("fly", "flew"),
    ("know", "knew"),
    ("throw", "threw"),
    ("feel", "felt"),
    ("keep", "kept"),
    ("sleep", "slept"),
    ("leave", "left"),
    ("sell", "sold"),
    ("tell", "told"),
    ("find", "found"),
    ("stand", "stood"),
    ("sit", "sat"),
    ("put", "put"),
    ("cut", "cut"),
    ("lose", "lost"),
    ("pay", "paid"),
    ("say", "said"),
]
REGULAR = [
    ("stop", "stopped", "double the last consonant"),
    ("plan", "planned", "double the last consonant"),
    ("cry", "cried", "consonant + y: change y to i"),
    ("carry", "carried", "consonant + y: change y to i"),
    ("play", "played", "vowel + y: just add -ed"),
    ("like", "liked", "ends in e: just add -d"),
    ("travel", "travelled", "British spelling doubles the l"),
    ("prefer", "preferred", "stress on the last syllable: double the r"),
    ("visit", "visited", "stress on the first syllable: just add -ed"),
    ("admit", "admitted", "stress on the last syllable: double the t"),
]


def simple_past() -> list[Item]:
    items = []
    for index, (base, past) in enumerate(PAST):
        items.append(
            short(
                0.2 + 0.018 * index,
                f"Write the simple past form of '{base}'.",
                past,
                f"'{base}' is an irregular verb; it does not add -ed.",
                f"Its simple past is '{past}'.",
                title="Irregular past forms",
            )
        )
    for index, (base, past, rule) in enumerate(REGULAR):
        items.append(
            short(
                0.3 + 0.05 * index,
                f"Write the simple past form of '{base}', spelt correctly.",
                past,
                f"Rule: {rule}.",
                f"So '{base}' becomes '{past}'.",
                title="Spelling regular past forms",
            )
        )
    items += [
        mc(
            0.15,
            "Which sentence is in the simple past tense?",
            "We visited Calabar last year.",
            [
                "We visit Calabar every year.",
                "We are visiting Calabar.",
                "We will visit Calabar.",
            ],
            "The simple past tells of a finished action.",
            "'last year' and 'visited' show the past.",
        ),
        mc(
            0.5,
            "Which sentence is correct?",
            "Did you see the match?",
            [
                "Did you saw the match?",
                "Do you saw the match?",
                "Did you seen the match?",
            ],
            "After 'did', the main verb goes back to its base form.",
            "So: 'Did you see the match?'",
        ),
        mc(
            0.55,
            "Which sentence is correct?",
            "She did not go to school yesterday.",
            [
                "She did not went to school yesterday.",
                "She not went to school yesterday.",
                "She does not went to school yesterday.",
            ],
            "After 'did not', use the base form.",
            "So: 'She did not go'.",
        ),
    ]
    return items


FUTURE = [
    (
        "Tomorrow we ___ to Abuja.",
        "will travel",
        ["travelled", "travels", "are travel"],
        "'Tomorrow' points to the future: will + base verb.",
    ),
    (
        "___ I close the window for you?",
        "Shall",
        ["Will", "Did", "Was"],
        "To offer help with 'I' or 'we', English uses 'Shall I ...?'",
    ),
    (
        "Look at those dark clouds! It ___ rain.",
        "is going to",
        ["rained", "was going to", "has rained"],
        "When we can see the signs now, we use 'going to'.",
    ),
    (
        "Ada ___ fifteen next month.",
        "will be",
        ["was", "is being", "has been"],
        "'next month' is in the future.",
    ),
    (
        "I promise I ___ you on Saturday.",
        "will call",
        ["called", "am call", "have called"],
        "Promises use 'will'.",
    ),
    (
        "The plane ___ at 6 p.m. tomorrow.",
        "will land",
        ["landed", "has landed", "was landing"],
        "'tomorrow' needs a future form.",
    ),
    (
        "We ___ our exams next week.",
        "will write",
        ["wrote", "have written", "were writing"],
        "'next week' needs a future form.",
    ),
    (
        "___ we sing the anthem now?",
        "Shall",
        ["Will", "Did", "Were"],
        "For suggestions with 'we', English uses 'Shall we ...?'",
    ),
    (
        "If it rains, the match ___ cancelled.",
        "will be",
        ["was", "is being", "has been"],
        "In 'if' sentences about real future events, the result uses 'will'.",
    ),
    (
        "My brother ___ his NECO examination next year.",
        "will take",
        ["took", "has taken", "was taking"],
        "'next year' is in the future.",
    ),
    (
        "She has bought the tickets; she ___ visit her aunt in Jos.",
        "is going to",
        ["went to", "was going", "has gone to"],
        "A plan already made uses 'going to'.",
    ),
    (
        "I think Nigeria ___ win the match.",
        "will",
        ["won", "has", "was"],
        "A prediction uses 'will'.",
    ),
    (
        "The meeting ___ start at ten o'clock tomorrow.",
        "will",
        ["did", "has", "was"],
        "'tomorrow' needs 'will'.",
    ),
    (
        "By this time next week, we ___ in Port Harcourt.",
        "will be",
        ["were", "are been", "had been"],
        "'next week' needs 'will be'.",
    ),
    (
        "Don't worry, I ___ help you with your homework.",
        "will",
        ["did", "was", "had"],
        "An offer made at the moment of speaking uses 'will'.",
    ),
    (
        "___ you come to my party on Saturday?",
        "Will",
        ["Did", "Were", "Had"],
        "A request about the future uses 'Will you ...?'",
    ),
]


def future() -> list[Item]:
    items = []
    for index, (sentence, answer, wrong, why) in enumerate(FUTURE):
        items.append(
            mc(
                0.15 + 0.04 * index,
                f"Choose the right form: {sentence}",
                answer,
                wrong,
                why,
                f"So the answer is '{answer}'.",
                title="Talking about the future",
            )
        )
    words = [
        ("go", "will go"),
        ("eat", "will eat"),
        ("write", "will write"),
        ("visit", "will visit"),
        ("buy", "will buy"),
        ("finish", "will finish"),
        ("read", "will read"),
        ("travel", "will travel"),
        ("see", "will see"),
        ("help", "will help"),
    ]
    for index, (verb, answer) in enumerate(words):
        items.append(
            short(
                0.2 + 0.03 * index,
                f"Write the future form of '{verb}' with 'will' to fill the gap: Next week, Tunde ___ his grandmother's house."
                if verb == "visit"
                else f"Write '{verb}' in the future with 'will' (for example 'will ___').",
                answer,
                "The simple future is 'will' + the base form of the verb.",
                f"So '{verb}' becomes '{answer}'.",
                title="Will + verb",
            )
        )
    return items


CONT_PRESENT = [
    ("Listen! The baby", "cry", "is crying"),
    ("Look! The boys", "run", "are running"),
    ("I", "write", "am writing"),
    ("Mother", "cook", "is cooking"),
    ("We", "swim", "are swimming"),
    ("She", "sit", "is sitting"),
    ("The dog", "lie", "is lying"),
    ("They", "play", "are playing"),
    ("Ade", "make", "is making"),
    ("You", "talk", "are talking"),
]
CONT_PAST = [
    ("I", "sleep", "was sleeping", "when the phone rang."),
    ("They", "eat", "were eating", "when the light went off."),
    ("She", "read", "was reading", "when I came in."),
    ("We", "walk", "were walking", "home when it started to rain."),
    ("The pupils", "write", "were writing", "when the bell rang."),
    ("Bayo", "drive", "was driving", "when he saw the accident."),
    ("You", "dance", "were dancing", "when the music stopped."),
    ("My sister", "bath", "was bathing", "when the visitors arrived."),
]


def continuous() -> list[Item]:
    items = []
    for index, (subject, verb, answer) in enumerate(CONT_PRESENT):
        items.append(
            short(
                0.15 + 0.04 * index,
                f"Fill the gap with the present continuous form of '{verb}': {subject} ___ now.",
                answer,
                "Present continuous = am / is / are + verb-ing.",
                f"With '{subject.split('! ')[-1]}', the answer is '{answer}'.",
                title="Present continuous",
            )
        )
    for index, (subject, verb, answer, rest) in enumerate(CONT_PAST):
        items.append(
            short(
                0.45 + 0.04 * index,
                f"Fill the gap with the past continuous form of '{verb}': {subject} ___ {rest}",
                answer,
                "Past continuous = was / were + verb-ing.",
                f"It shows an action that was going on when something else happened: '{answer}'.",
                title="Past continuous",
            )
        )
    spell = [
        ("run", "running"),
        ("write", "writing"),
        ("swim", "swimming"),
        ("lie", "lying"),
        ("sit", "sitting"),
        ("make", "making"),
        ("die", "dying"),
        ("begin", "beginning"),
    ]
    for index, (verb, ing) in enumerate(spell):
        items.append(
            short(
                0.3 + 0.05 * index,
                f"Write the -ing form of '{verb}', spelt correctly.",
                ing,
                "Drop a final -e, change -ie to -y, or double a final consonant after a short stressed vowel.",
                f"So '{verb}' becomes '{ing}'.",
                title="Spelling -ing forms",
            )
        )
    items.append(
        mc(
            0.4,
            "Which sentence is in the present continuous tense?",
            "The children are singing in the hall.",
            [
                "The children sing in the hall.",
                "The children sang in the hall.",
                "The children were singing in the hall.",
            ],
            "Present continuous uses am / is / are + -ing.",
            "'are singing' is present continuous.",
        )
    )
    return items


# --------------------------------------------------------------- sentences

KINDS = [
    ("Please close the door.", "Imperative"),
    ("Where is the library?", "Interrogative"),
    ("What a lovely dress!", "Exclamatory"),
    ("The market opens at seven.", "Declarative"),
    ("Bring your notebooks tomorrow.", "Imperative"),
    ("Did you finish your homework?", "Interrogative"),
    ("How tall you have grown!", "Exclamatory"),
    ("My uncle lives in Ilorin.", "Declarative"),
    ("Do not run in the corridor.", "Imperative"),
    ("Who broke the window?", "Interrogative"),
    ("What a terrible noise!", "Exclamatory"),
    ("The rainy season starts in April.", "Declarative"),
]
FORMS = [
    ("The bell rang.", "Simple"),
    ("Ada sang and Bola danced.", "Compound"),
    ("I stayed at home because I was sick.", "Complex"),
    ("The tall boy kicked the ball.", "Simple"),
    ("He was tired, but he finished the work.", "Compound"),
    ("The man who sells bread is my uncle.", "Complex"),
    ("We waited for the bus.", "Simple"),
    ("You can stay, or you can go home.", "Compound"),
    ("When the rain stopped, we went out.", "Complex"),
    ("My mother bought fish at the market.", "Simple"),
    ("She was hungry, so she ate some bread.", "Compound"),
    ("This is the book that I lost.", "Complex"),
    ("The pupils clapped loudly.", "Simple"),
    ("The lights went off, and the room became dark.", "Compound"),
    ("Although it was late, the shop was open.", "Complex"),
    ("Every morning, Musa sweeps the compound.", "Simple"),
    ("The girl whose bag was stolen is crying.", "Complex"),
    ("I called him, but he did not answer.", "Compound"),
]
FORM_WHY = {
    "Simple": "It has one clause: one subject with one finite verb.",
    "Compound": "It has two main clauses joined by 'and', 'but', 'or' or 'so'.",
    "Complex": "It has a main clause and a dependent clause (with 'because', 'when', 'who', 'that', 'although' and so on).",
}


def sentence_types() -> list[Item]:
    items = []
    names = ["Declarative", "Interrogative", "Imperative", "Exclamatory"]
    for index, (sentence, kind) in enumerate(KINDS):
        items.append(
            mc(
                0.1 + 0.03 * index,
                f"What kind of sentence is this? '{sentence}'",
                kind,
                [n for n in names if n != kind],
                {
                    "Imperative": "It gives a command or request.",
                    "Interrogative": "It asks a question.",
                    "Exclamatory": "It shows strong feeling.",
                    "Declarative": "It makes a statement.",
                }[kind],
                f"So it is {kind.lower()}.",
                title="Sentences by purpose",
            )
        )
    for index, (sentence, form) in enumerate(FORMS):
        items.append(
            mc(
                0.4 + 0.03 * index,
                f"Is this sentence simple, compound or complex? '{sentence}'",
                form,
                [f for f in ["Simple", "Compound", "Complex"] if f != form]
                + ["Not a sentence"],
                FORM_WHY[form],
                f"So it is {form.lower()}.",
                title="Simple, compound and complex",
            )
        )
    items += [
        mc(
            0.35,
            "Which of these is NOT a complete sentence?",
            "Running to the market.",
            ["Ada ran to the market.", "Run to the market.", "Who ran to the market?"],
            "A sentence needs a subject and a finite verb, unless it is a command.",
            "'Running to the market' has neither a subject nor a finite verb.",
        ),
        mc(
            0.45,
            "In 'The old farmer sold his goats', what is the subject?",
            "The old farmer",
            ["sold", "his goats", "goats"],
            "The subject is who or what does the action.",
            "'The old farmer' did the selling.",
        ),
        mc(
            0.5,
            "In 'The old farmer sold his goats', what is the predicate?",
            "sold his goats",
            ["The old farmer", "The old", "farmer sold"],
            "The predicate is everything said about the subject.",
            "Here it is 'sold his goats'.",
        ),
    ]
    return items


VOICE = [
    (
        "Ada cooked the rice.",
        "The rice was cooked by Ada.",
        [
            "The rice is cooked by Ada.",
            "Ada was cooked by the rice.",
            "The rice was cook by Ada.",
        ],
    ),
    (
        "The dog bit the boy.",
        "The boy was bitten by the dog.",
        [
            "The boy was bit by the dog.",
            "The dog was bitten by the boy.",
            "The boy is bitten by the dog.",
        ],
    ),
    (
        "Musa wrote the letter.",
        "The letter was written by Musa.",
        [
            "The letter was wrote by Musa.",
            "The letter is written by Musa.",
            "Musa was written by the letter.",
        ],
    ),
    (
        "The teacher punishes lazy pupils.",
        "Lazy pupils are punished by the teacher.",
        [
            "Lazy pupils were punished by the teacher.",
            "The teacher is punished by lazy pupils.",
            "Lazy pupils are punish by the teacher.",
        ],
    ),
    (
        "The wind broke the window.",
        "The window was broken by the wind.",
        [
            "The window was broke by the wind.",
            "The wind was broken by the window.",
            "The window is broken by the wind.",
        ],
    ),
    (
        "Farmers grow yams in Benue.",
        "Yams are grown in Benue by farmers.",
        [
            "Yams were grown in Benue by farmers.",
            "Farmers are grown by yams in Benue.",
            "Yams are grew in Benue by farmers.",
        ],
    ),
    (
        "The girls sang the anthem.",
        "The anthem was sung by the girls.",
        [
            "The anthem was sang by the girls.",
            "The girls were sung by the anthem.",
            "The anthem is sung by the girls.",
        ],
    ),
    (
        "My father built this house.",
        "This house was built by my father.",
        [
            "This house is built by my father.",
            "My father was built by this house.",
            "This house was build by my father.",
        ],
    ),
    (
        "The cat ate the fish.",
        "The fish was eaten by the cat.",
        [
            "The fish was ate by the cat.",
            "The cat was eaten by the fish.",
            "The fish is eaten by the cat.",
        ],
    ),
    (
        "The principal opened the new library.",
        "The new library was opened by the principal.",
        [
            "The new library is opened by the principal.",
            "The principal was opened by the new library.",
            "The new library was open by the principal.",
        ],
    ),
    (
        "Chika sweeps the classroom every day.",
        "The classroom is swept by Chika every day.",
        [
            "The classroom was swept by Chika every day.",
            "Chika is swept by the classroom every day.",
            "The classroom is sweep by Chika every day.",
        ],
    ),
    (
        "The police caught the thief.",
        "The thief was caught by the police.",
        [
            "The thief was catched by the police.",
            "The police were caught by the thief.",
            "The thief is caught by the police.",
        ],
    ),
]
WHICH_VOICE = [
    ("The match was won by our school.", "passive"),
    ("Our school won the match.", "active"),
    ("The goats were sold yesterday.", "passive"),
    ("The nurse gave him an injection.", "active"),
    ("The road is repaired every year.", "passive"),
    ("Bisi drew a map of Nigeria.", "active"),
    ("The cake was baked by my aunt.", "passive"),
    ("The boys cleaned the toilets.", "active"),
    ("English is spoken in many countries.", "passive"),
    ("The thief climbed the fence.", "active"),
]


def voice() -> list[Item]:
    items = []
    for index, (active, passive, wrong) in enumerate(VOICE):
        items.append(
            mc(
                0.4 + 0.04 * index,
                f"Which is the passive form of '{active}'?",
                passive,
                wrong,
                "Move the object to the front, use the right form of 'be' in the same tense, and use the past participle.",
                "Put the doer after 'by'.",
                f"So: '{passive}'",
                title="Active to passive",
            )
        )
    for index, (sentence, kind) in enumerate(WHICH_VOICE):
        items.append(
            short(
                0.15 + 0.03 * index,
                f"Is this sentence active or passive? '{sentence}' Answer active or passive.",
                kind,
                "In the active voice the subject does the action."
                if kind == "active"
                else "In the passive voice the subject receives the action, with 'be' + past participle.",
                f"So it is {kind}.",
                title="Active or passive?",
            )
        )
    items += [
        mc(
            0.2,
            "In the active voice, the subject of the sentence...",
            "does the action",
            ["receives the action", "is always a pronoun", "comes after the verb"],
            "'Ada cooked the rice': Ada does the cooking.",
            "That is the active voice.",
        ),
        mc(
            0.3,
            "Which helping verb is used to form the passive?",
            "be (is, are, was, were)",
            ["do (does, did)", "have (has, had)", "will (shall)"],
            "The passive is formed with 'be' and the past participle.",
            "'The rice was cooked.'",
        ),
    ]
    return items


TAGS = [
    (
        "You are tired,",
        "aren't you?",
        ["are you?", "isn't it?", "don't you?"],
        "A positive statement takes a negative tag with the same helping verb.",
    ),
    (
        "She can swim,",
        "can't she?",
        ["can she?", "isn't she?", "doesn't she?"],
        "The tag repeats 'can' in the negative.",
    ),
    (
        "They aren't coming,",
        "are they?",
        ["aren't they?", "do they?", "isn't it?"],
        "A negative statement takes a positive tag.",
    ),
    (
        "Ada lives in Owerri,",
        "doesn't she?",
        ["isn't she?", "does she?", "didn't she?"],
        "With no helping verb in the simple present, the tag uses 'does'.",
    ),
    (
        "You went to the market,",
        "didn't you?",
        ["don't you?", "did you?", "weren't you?"],
        "With no helping verb in the simple past, the tag uses 'did'.",
    ),
    (
        "He has finished,",
        "hasn't he?",
        ["has he?", "didn't he?", "isn't he?"],
        "The tag repeats 'has' in the negative.",
    ),
    (
        "We will win,",
        "won't we?",
        ["will we?", "don't we?", "aren't we?"],
        "The negative of 'will' is 'won't'.",
    ),
    (
        "I am late,",
        "aren't I?",
        ["amn't I?", "am I?", "isn't I?"],
        "English uses 'aren't I?' as the tag for 'I am'.",
    ),
    (
        "Let's go home,",
        "shall we?",
        ["will we?", "don't we?", "aren't we?"],
        "After 'Let's', the tag is 'shall we?'.",
    ),
    (
        "Close the door,",
        "will you?",
        ["shall you?", "don't you?", "do you?"],
        "After a command, the tag is usually 'will you?'.",
    ),
    (
        "Nobody called me,",
        "did they?",
        ["didn't they?", "did he?", "didn't it?"],
        "'Nobody' is negative, so the tag is positive; it takes 'they'.",
    ),
    (
        "There is some water,",
        "isn't there?",
        ["isn't it?", "is there?", "doesn't it?"],
        "After 'There is', the tag uses 'there'.",
    ),
    (
        "Your brother doesn't eat meat,",
        "does he?",
        ["doesn't he?", "is he?", "did he?"],
        "A negative statement takes a positive tag.",
    ),
    (
        "The pupils were noisy,",
        "weren't they?",
        ["were they?", "wasn't it?", "didn't they?"],
        "The tag repeats 'were' in the negative.",
    ),
    (
        "Bola never comes late,",
        "does she?",
        ["doesn't she?", "is she?", "did she?"],
        "'never' makes the statement negative, so the tag is positive.",
    ),
    (
        "This is your pen,",
        "isn't it?",
        ["is it?", "isn't this?", "doesn't it?"],
        "'This' in a tag becomes 'it'.",
    ),
    (
        "You should rest,",
        "shouldn't you?",
        ["should you?", "don't you?", "aren't you?"],
        "The tag repeats 'should' in the negative.",
    ),
    (
        "They had a test yesterday,",
        "didn't they?",
        ["hadn't they?", "did they?", "haven't they?"],
        "'had' is the main verb here (no helping verb), so the tag uses 'did'.",
    ),
]


def question_tags() -> list[Item]:
    items = []
    for index, (statement, tag, wrong, why) in enumerate(TAGS):
        items.append(
            mc(
                0.15 + 0.045 * index,
                f"Choose the correct question tag: {statement} ___",
                tag,
                wrong,
                why,
                f"So: '{statement} {tag}'",
                title="Question tags",
            )
        )
    polar = [
        ("Are you ready?", "Yes or no"),
        ("Is it raining?", "Yes or no"),
        ("Did you eat?", "Yes or no"),
        ("Where do you live?", "Information"),
        ("Who is your teacher?", "Information"),
        ("When does school close?", "Information"),
        ("Can you swim?", "Yes or no"),
        ("Why are you late?", "Information"),
    ]
    for index, (question, kind) in enumerate(polar):
        items.append(
            mc(
                0.2 + 0.04 * index,
                f"What kind of answer does this question expect? '{question}'",
                kind,
                [
                    "Yes or no" if kind == "Information" else "Information",
                    "A command",
                    "An exclamation",
                ],
                "Questions that begin with a helping verb (are, is, did, can) expect yes or no."
                if kind == "Yes or no"
                else "Questions that begin with who, what, where, when, why or how ask for information.",
                f"So: {kind.lower()}.",
                title="Yes/no and wh- questions",
            )
        )
    items.append(
        mc(
            0.1,
            "What is a question tag?",
            "A short question added to the end of a statement",
            [
                "A question that begins with 'why'",
                "A label on a parcel",
                "A full stop after a question",
            ],
            "'You are tired, aren't you?' has the tag 'aren't you?'.",
            "It asks the listener to agree.",
        )
    )
    return items


# --------------------------------------------------------- punctuation etc.

PUNCT = [
    (
        "Which sentence uses capital letters correctly?",
        "We visited Kano on Friday.",
        [
            "we visited Kano on Friday.",
            "We visited kano on Friday.",
            "We visited Kano on friday.",
        ],
        "Capitals start a sentence and begin names of places and days.",
        0.15,
    ),
    (
        "Which sentence uses capital letters correctly?",
        "My aunt lives in Port Harcourt.",
        [
            "My aunt lives in port harcourt.",
            "my Aunt lives in Port Harcourt.",
            "My aunt Lives in Port Harcourt.",
        ],
        "Both words of a place name take capitals.",
        0.2,
    ),
    (
        "Which sentence uses capital letters correctly?",
        "Mr Okafor teaches us English in January.",
        [
            "Mr okafor teaches us english in january.",
            "mr Okafor teaches us English in January.",
            "Mr Okafor teaches us english in January.",
        ],
        "Titles, names, languages and months take capitals.",
        0.3,
    ),
    (
        "Which mark ends a question?",
        "Question mark (?)",
        ["Full stop (.)", "Comma (,)", "Exclamation mark (!)"],
        "A direct question ends with a question mark.",
        0.1,
    ),
    (
        "Which mark shows strong feeling at the end of a sentence?",
        "Exclamation mark (!)",
        ["Question mark (?)", "Colon (:)", "Hyphen (-)"],
        "'What a surprise!'",
        0.15,
    ),
    (
        "Which sentence is correctly punctuated?",
        "I bought yams, beans, rice and oil.",
        [
            "I bought yams beans rice and oil.",
            "I bought, yams, beans, rice and oil.",
            "I bought yams; beans; rice; and, oil.",
        ],
        "Commas separate items in a list.",
        0.3,
    ),
    (
        "Which shows possession correctly?",
        "The boy's bag is new.",
        ["The boys bag is new.", "The boys's bag is new.", "The boy is bag is new."],
        "One boy owns the bag: boy + 's.",
        0.35,
    ),
    (
        "Which shows that the bags belong to several girls?",
        "The girls' bags",
        ["The girl's bags", "The girls's bags", "The girls bags'"],
        "For a plural ending in -s, add only the apostrophe.",
        0.5,
    ),
    (
        "Which shows possession correctly?",
        "The children's playground",
        [
            "The childrens' playground",
            "The childrens playground",
            "The children playground's",
        ],
        "'children' does not end in -s, so add 's.",
        0.55,
    ),
    (
        "What does the apostrophe in 'don't' show?",
        "That a letter has been left out",
        [
            "That something belongs to someone",
            "That the word is plural",
            "That the word is a question",
        ],
        "'don't' is short for 'do not'; the apostrophe replaces the 'o'.",
        0.3,
    ),
    (
        "Which is the correct short form of 'it is'?",
        "it's",
        ["its", "its'", "it is'"],
        "'it's' = 'it is'; 'its' (no apostrophe) shows possession.",
        0.45,
    ),
    (
        "Which sentence uses 'its' correctly?",
        "The goat hurt its leg.",
        ["The goat hurt it's leg.", "Its raining today.", "The goat hurt its' leg."],
        "'its' without an apostrophe shows possession.",
        0.55,
    ),
    (
        "Which mark introduces a list after a complete sentence?",
        "Colon (:)",
        ["Semicolon (;)", "Hyphen (-)", "Question mark (?)"],
        "'Bring three things: a pen, a ruler and an eraser.'",
        0.5,
    ),
    (
        "Which sentence uses the semicolon correctly?",
        "It was late; we went home.",
        [
            "It was late; and we went home.",
            "It was; late we went home.",
            "It was late we; went home.",
        ],
        "A semicolon joins two closely linked main clauses without 'and'.",
        0.65,
    ),
    (
        "Which word needs a hyphen?",
        "well-known",
        ["wellknown book", "well known-book", "wel-lknown"],
        "Compound adjectives before a noun take a hyphen: 'a well-known writer'.",
        0.6,
    ),
    (
        "Which sentence uses brackets correctly?",
        "Abuja (the capital of Nigeria) is in the centre of the country.",
        [
            "Abuja (the capital of Nigeria is in the centre of the country.",
            "Abuja the capital (of Nigeria) is (in the centre) of the country.",
            "(Abuja) the capital of Nigeria is in the centre of the country.",
        ],
        "Brackets enclose extra information that could be left out.",
        0.65,
    ),
    (
        "Which sentence is correctly punctuated?",
        '"Come here," said the teacher.',
        [
            '"Come here" said the teacher.',
            '"Come here," Said the teacher.',
            'Come here, "said the teacher."',
        ],
        "Put a comma inside the closing quotation marks before 'said'.",
        0.75,
    ),
    (
        "Which sentence is correctly punctuated?",
        "Where are you going, Ada?",
        [
            "Where are you going Ada.",
            "Where are you going, Ada.",
            "where are you going, Ada?",
        ],
        "Use a comma before the name of the person spoken to, and end a question with '?'.",
        0.4,
    ),
    (
        "Which sentence is correctly punctuated?",
        "Yes, I will come tomorrow.",
        [
            "Yes I will come tomorrow",
            "Yes, I will come tomorrow?",
            "yes, I will come tomorrow.",
        ],
        "Put a comma after 'Yes' or 'No' at the start.",
        0.25,
    ),
    (
        "Which sentence is correctly punctuated?",
        "After the rain stopped, we played outside.",
        [
            "After the rain stopped we played outside",
            "After, the rain stopped we played outside.",
            "After the rain, stopped we played outside.",
        ],
        "Put a comma after an opening clause.",
        0.5,
    ),
    (
        "Which word should always start with a capital letter?",
        "Monday",
        ["market", "morning", "money"],
        "Days of the week are proper nouns.",
        0.1,
    ),
    (
        "Which word should always start with a capital letter?",
        "Yoruba",
        ["language", "people", "village"],
        "Names of languages and peoples are proper nouns.",
        0.2,
    ),
    (
        "Which word should always start with a capital letter?",
        "Christmas",
        ["holiday", "festival", "season"],
        "Names of festivals are proper nouns.",
        0.25,
    ),
    (
        "What does a full stop show?",
        "The end of a statement",
        ["A pause inside a list", "A missing letter", "Strong feeling"],
        "A full stop ends a sentence that is a statement.",
        0.1,
    ),
    (
        "Which sentence is correctly punctuated?",
        "The teacher asked where I lived.",
        [
            "The teacher asked where I lived?",
            "The teacher asked, where I lived?",
            "The teacher asked where I lived!",
        ],
        "This is a reported question, which is really a statement, so it ends with a full stop.",
        0.85,
    ),
    (
        "Which sentence is correctly punctuated?",
        "My sister, who lives in Abuja, is a nurse.",
        [
            "My sister who lives in Abuja, is a nurse.",
            "My sister, who lives in Abuja is a nurse.",
            "My, sister who lives in Abuja is a nurse.",
        ],
        "Extra information in the middle of a sentence is enclosed by a pair of commas.",
        0.85,
    ),
    (
        "How many capital letters are needed in 'last december, ngozi visited enugu'? Give a number.",
        "4",
        [],
        "Capitals: 'Last' (start), 'December' (month), 'Ngozi' (name), 'Enugu' (place).",
        0.4,
    ),
    (
        "How many apostrophes does 'I cant find the boys shoes' need if the shoes belong to one boy? Give a number.",
        "2",
        [],
        "'can't' needs one for the missing letter.",
        0.7,
    ),
]


def punctuation() -> list[Item]:
    items = []
    for prompt, answer, wrong, why, d in PUNCT:
        if wrong:
            items.append(
                mc(
                    d,
                    prompt,
                    answer,
                    wrong,
                    why,
                    f"So the answer is: {answer}",
                    title="Punctuation and capitals",
                )
            )
        else:
            extra = (
                "'boy's' needs one to show possession. That makes 2."
                if "apostrophes" in prompt
                else "That makes 4."
            )
            items.append(
                short(d, prompt, answer, why, extra, title="Punctuation and capitals")
            )
    return items


SPELL = [
    ("necessary", ["neccessary", "necesary", "neccesary"]),
    ("receive", ["recieve", "receeve", "resieve"]),
    ("believe", ["beleive", "belive", "beleave"]),
    ("beginning", ["begining", "beggining", "beginnig"]),
    ("separate", ["seperate", "separete", "sepparate"]),
    ("definitely", ["definately", "definitly", "defenitely"]),
    ("environment", ["enviroment", "environmant", "envirnment"]),
    ("government", ["goverment", "governmant", "govermant"]),
    ("February", ["Febuary", "Feburary", "Febrary"]),
    ("Wednesday", ["Wensday", "Wednsday", "Wedensday"]),
    ("business", ["buisness", "bussiness", "busness"]),
    ("address", ["adress", "addres", "adddress"]),
    ("committee", ["commitee", "comittee", "committe"]),
    ("embarrass", ["embarass", "embaras", "embarras"]),
    ("occasion", ["occassion", "ocassion", "ocasion"]),
    ("accommodation", ["accomodation", "acommodation", "accommodashun"]),
    ("tomorrow", ["tommorow", "tomorow", "tommorrow"]),
    ("beautiful", ["beatiful", "beautifull", "beutiful"]),
    ("friend", ["freind", "frend", "friand"]),
    ("library", ["libary", "librery", "liberary"]),
    ("achieve", ["acheive", "achive", "atchieve"]),
    ("neighbour", ["nieghbour", "neighbor", "neibour"]),
    ("success", ["sucess", "succes", "sucsess"]),
    ("disappear", ["dissapear", "disapear", "dissappear"]),
    ("grammar", ["grammer", "gramar", "grammmar"]),
    ("calendar", ["calender", "calandar", "callendar"]),
    ("privilege", ["priviledge", "privelege", "privilage"]),
    ("argument", ["arguement", "argumant", "arguemant"]),
    ("knowledge", ["knowlege", "knowladge", "nowledge"]),
    ("restaurant", ["resturant", "restaurent", "restarant"]),
]


def spelling() -> list[Item]:
    items = []
    for index, (word, wrong) in enumerate(SPELL):
        tip = {
            "neighbour": "Nigerian schools use British spelling, so 'neighbour' keeps the 'u'.",
            "necessary": "One collar (c), two sleeves (s): necessary.",
        }.get(word, "Check each letter against the correct spelling.")
        items.append(
            mc(
                0.15 + 0.027 * index,
                "Which word is spelt correctly?",
                word,
                wrong,
                tip,
                f"The correct spelling is '{word}'.",
                title="Spelling",
            )
        )
    items += [
        tf(
            0.3,
            "True or false: 'i before e except after c' explains the spelling of 'receive'.",
            True,
            "In 'receive', 'ei' comes after 'c'.",
            "So the rule fits.",
        ),
        mc(
            0.5,
            "Which pair of words sound the same but are spelt differently?",
            "their and there",
            ["there and three", "here and hare", "where and were"],
            "Words that sound alike but differ in spelling and meaning are homophones.",
            "'their' and 'there' are both said /ðeə/.",
        ),
    ]
    return items


# -------------------------------------------------------------- vocabulary

SYN = [
    ("big", "large", ["small", "short", "thin"]),
    ("happy", "glad", ["sad", "angry", "tired"]),
    ("begin", "start", ["end", "stop", "wait"]),
    ("quick", "fast", ["slow", "late", "weak"]),
    ("tiny", "small", ["huge", "tall", "wide"]),
    ("shut", "close", ["open", "push", "break"]),
    ("brave", "courageous", ["afraid", "lazy", "shy"]),
    ("wealthy", "rich", ["poor", "kind", "busy"]),
    ("difficult", "hard", ["easy", "soft", "simple"]),
    ("reply", "answer", ["question", "shout", "forget"]),
    ("gift", "present", ["debt", "price", "loss"]),
    ("purchase", "buy", ["sell", "lend", "borrow"]),
    ("assist", "help", ["hinder", "watch", "leave"]),
    ("enormous", "huge", ["tiny", "narrow", "short"]),
    ("ancient", "very old", ["modern", "new", "young"]),
    ("timid", "shy", ["bold", "loud", "proud"]),
    ("famous", "well-known", ["unknown", "poor", "strange"]),
    ("vacant", "empty", ["full", "busy", "crowded"]),
    ("weary", "tired", ["fresh", "lively", "strong"]),
    ("commence", "begin", ["finish", "delay", "cancel"]),
    ("diligent", "hard-working", ["lazy", "careless", "slow"]),
    ("courteous", "polite", ["rude", "noisy", "greedy"]),
    ("abandon", "leave", ["keep", "protect", "collect"]),
    ("prohibit", "forbid", ["allow", "permit", "encourage"]),
    ("adequate", "enough", ["scarce", "too little", "missing"]),
    ("conceal", "hide", ["show", "reveal", "display"]),
    ("frequently", "often", ["rarely", "never", "once"]),
    ("hostile", "unfriendly", ["kind", "welcoming", "gentle"]),
]
ANT = [
    ("hot", "cold", ["warm", "boiling", "heated"]),
    ("tall", "short", ["high", "long", "huge"]),
    ("rich", "poor", ["wealthy", "famous", "kind"]),
    ("early", "late", ["soon", "first", "quick"]),
    ("buy", "sell", ["purchase", "pay", "get"]),
    ("open", "close", ["unlock", "begin", "start"]),
    ("happy", "sad", ["glad", "joyful", "pleased"]),
    ("strong", "weak", ["powerful", "hard", "tough"]),
    ("ancient", "modern", ["old", "aged", "former"]),
    ("arrive", "depart", ["reach", "come", "enter"]),
    ("accept", "refuse", ["take", "agree", "receive"]),
    ("victory", "defeat", ["win", "success", "triumph"]),
    ("generous", "mean", ["kind", "giving", "helpful"]),
    ("increase", "decrease", ["raise", "grow", "add"]),
    ("permanent", "temporary", ["lasting", "fixed", "stable"]),
    ("expand", "contract", ["enlarge", "grow", "spread"]),
    ("include", "exclude", ["contain", "add", "involve"]),
    ("brave", "cowardly", ["bold", "daring", "fearless"]),
    ("friend", "enemy", ["mate", "partner", "ally"]),
    ("guilty", "innocent", ["blamed", "wrong", "criminal"]),
    ("polite", "rude", ["kind", "gentle", "courteous"]),
    ("maximum", "minimum", ["most", "highest", "largest"]),
    ("success", "failure", ["victory", "progress", "achievement"]),
    ("artificial", "natural", ["false", "fake", "made"]),
    ("borrow", "lend", ["take", "keep", "owe"]),
    ("visible", "invisible", ["clear", "seen", "plain"]),
    ("major", "minor", ["main", "chief", "great"]),
    ("dangerous", "safe", ["risky", "harmful", "deadly"]),
]


def synonyms() -> list[Item]:
    return [
        mc(
            0.1 + 0.03 * index,
            f"Which word is closest in meaning to '{word}'?",
            answer,
            wrong,
            f"'{word}' and '{answer}' mean nearly the same.",
            "Words with the same meaning are synonyms.",
            title="Synonyms",
        )
        for index, (word, answer, wrong) in enumerate(SYN)
    ]


def antonyms() -> list[Item]:
    return [
        mc(
            0.1 + 0.03 * index,
            f"Which word is opposite in meaning to '{word}'?",
            answer,
            wrong,
            f"'{answer}' is the opposite of '{word}'.",
            "Words with opposite meanings are antonyms.",
            title="Antonyms",
        )
        for index, (word, answer, wrong) in enumerate(ANT)
    ]


PREFIX = [
    ("happy", "unhappy", "un-"),
    ("kind", "unkind", "un-"),
    ("tidy", "untidy", "un-"),
    ("agree", "disagree", "dis-"),
    ("honest", "dishonest", "dis-"),
    ("obey", "disobey", "dis-"),
    ("possible", "impossible", "im-"),
    ("polite", "impolite", "im-"),
    ("patient", "impatient", "im-"),
    ("correct", "incorrect", "in-"),
    ("complete", "incomplete", "in-"),
    ("regular", "irregular", "ir-"),
    ("responsible", "irresponsible", "ir-"),
    ("legal", "illegal", "il-"),
    ("literate", "illiterate", "il-"),
    ("behave", "misbehave", "mis-"),
    ("understand", "misunderstand", "mis-"),
]
PREFIX_MEANING = [
    ("re-", "again", ["not", "before", "too much"], "rewrite, retell"),
    ("pre-", "before", ["again", "not", "after"], "prepay, preview"),
    ("mis-", "wrongly", ["again", "before", "under"], "misspell, misuse"),
    ("over-", "too much", ["not", "again", "before"], "overeat, overload"),
    ("un-", "not", ["again", "before", "too much"], "unhappy, unkind"),
    ("ex-", "former", ["again", "under", "not"], "ex-captain, ex-wife"),
    ("sub-", "under", ["over", "again", "before"], "subway, submarine"),
    ("bi-", "two", ["three", "many", "half"], "bicycle, biweekly"),
    ("tri-", "three", ["two", "four", "many"], "tricycle, triangle"),
]


def prefixes() -> list[Item]:
    items = []
    for index, (base, opp, prefix) in enumerate(PREFIX):
        items.append(
            short(
                0.15 + 0.035 * index,
                f"Add a prefix to make the opposite of '{base}'.",
                opp,
                f"'{base}' takes the prefix {prefix}.",
                f"So the opposite is '{opp}'.",
                title="Prefixes that make opposites",
            )
        )
    for index, (prefix, meaning, wrong, examples) in enumerate(PREFIX_MEANING):
        items.append(
            mc(
                0.3 + 0.05 * index,
                f"What does the prefix '{prefix}' mean, as in {examples}?",
                meaning,
                wrong,
                f"Look at the examples: {examples}.",
                f"'{prefix}' means '{meaning}'.",
                title="Meanings of prefixes",
            )
        )
    items += [
        mc(
            0.1,
            "What is a prefix?",
            "Letters added to the beginning of a word to change its meaning",
            [
                "Letters added to the end of a word",
                "A word that joins clauses",
                "A silent letter",
            ],
            "'un-' in 'unhappy' is a prefix.",
            "It comes before the root word.",
        ),
        mc(
            0.6,
            "Which word does NOT contain a prefix?",
            "uncle",
            ["unfair", "untie", "unlock"],
            "In 'unfair', 'untie' and 'unlock', 'un-' means 'not' or reverses the action.",
            "'uncle' is a single word with no prefix.",
        ),
    ]
    return items


FIELDS = {
    "transport": "driver conductor passenger fare ticket pilot runway platform garage ferry",
    "farming": "harvest hoe cutlass fertiliser crop barn irrigation tractor seedling ridge",
    "school": "timetable principal register assembly prefect syllabus blackboard semester lesson bursar",
    "market": "trader customer bargain stall price discount change wholesale retail goods",
    "health": "nurse injection prescription ward patient clinic bandage thermometer vaccine pharmacy",
    "home and family": "cousin nephew niece in-law sibling grandmother parlour kitchen compound relative",
}
WORKERS = [
    ("A person who repairs shoes is a", "cobbler", ["butcher", "carpenter", "tailor"]),
    ("A person who sews clothes is a", "tailor", ["cobbler", "plumber", "mason"]),
    ("A person who sells meat is a", "butcher", ["baker", "tailor", "weaver"]),
    (
        "A person who makes furniture from wood is a",
        "carpenter",
        ["blacksmith", "mason", "plumber"],
    ),
    (
        "A person who fixes water pipes is a",
        "plumber",
        ["electrician", "barber", "mason"],
    ),
    (
        "A person who flies an aeroplane is a",
        "pilot",
        ["driver", "sailor", "conductor"],
    ),
    ("A person who cuts men's hair is a", "barber", ["butcher", "tailor", "cobbler"]),
    (
        "A person who builds walls with blocks is a",
        "mason",
        ["carpenter", "plumber", "tailor"],
    ),
    (
        "A doctor who treats animals is a",
        "veterinarian",
        ["dentist", "pharmacist", "surgeon"],
    ),
    ("A person who treats teeth is a", "dentist", ["optician", "pharmacist", "nurse"]),
    (
        "A person who sells medicine in a shop is a",
        "pharmacist",
        ["dentist", "surgeon", "cashier"],
    ),
    (
        "A person who travels on a bus but does not drive it is a",
        "passenger",
        ["conductor", "driver", "mechanic"],
    ),
]


def word_fields() -> list[Item]:
    rng = random.Random("fields")
    items = []
    names = list(FIELDS)
    for index, field_name in enumerate(names):
        words = FIELDS[field_name].split()
        for k, word in enumerate(words[:4]):
            wrong = [rng.choice(FIELDS[f].split()) for f in names if f != field_name][
                :3
            ]
            items.append(
                mc(
                    0.15 + 0.03 * k + 0.02 * index,
                    f"Which word belongs to the vocabulary of {field_name}?",
                    word,
                    wrong,
                    f"'{word}' is used when talking about {field_name}.",
                    "The other words belong to other subjects.",
                    title="Words for topics",
                )
            )
    for index, (stem, answer, wrong) in enumerate(WORKERS):
        items.append(
            mc(
                0.4 + 0.04 * index,
                f"Complete the sentence: {stem} ___.",
                answer,
                wrong,
                f"That job is done by a {answer}.",
                f"So the answer is '{answer}'.",
                title="People and their work",
            )
        )
    return items


GENERATORS = {
    "jss1_eng_simple_present": bank(simple_present, "Simple present tense"),
    "jss1_eng_simple_past": bank(simple_past, "Simple past tense"),
    "jss1_eng_future": bank(future, "The future"),
    "jss1_eng_continuous": bank(continuous, "Continuous tenses"),
    "jss1_eng_sentence_types": bank(sentence_types, "Kinds of sentences"),
    "jss1_eng_voice": bank(voice, "Active and passive voice"),
    "jss1_eng_question_tags": bank(question_tags, "Question tags"),
    "jss1_eng_punctuation": bank(punctuation, "Punctuation and capital letters"),
    "jss1_eng_spelling": bank(spelling, "Spelling"),
    "jss1_eng_synonyms": bank(synonyms, "Synonyms"),
    "jss1_eng_antonyms": bank(antonyms, "Antonyms"),
    "jss1_eng_prefixes": bank(prefixes, "Prefixes"),
    "jss1_eng_word_fields": bank(word_fields, "Vocabulary for everyday topics"),
}
