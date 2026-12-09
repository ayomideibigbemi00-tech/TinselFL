"""JSS1 English Studies: parts of speech (nouns, plurals, pronouns,
adjectives, verbs, agreement, adverbs, prepositions, conjunctions, articles,
quantities and intensifiers).

Identification items come from a hand-tagged sentence bank: each option is a
word from the sentence, and only one option belongs to the class asked for.
Determiners (the, a, my, his, every...) are never offered as options except in
the article questions, because pupils meet "my" as a pronoun in some books.
"""

from __future__ import annotations

import random

from .english_lib import Item, bank, mc, short, tf

# Tags: N noun, PN proper noun, PR pronoun, V verb, AUX helping verb,
# ADJ adjective, ADV adverb, P preposition, C conjunction, D determiner,
# INT intensifier.
TAGGED = """
Ada/PN bought/V a/D red/ADJ bag/N at/P the/D market/N
The/D old/ADJ farmer/N walked/V slowly/ADV to/P his/D farm/N
We/PR played/V football/N in/P the/D rain/N yesterday/ADV
She/PR sings/V well/ADV but/C her/D brother/N sings/V badly/ADV
The/D children/N ran/V quickly/ADV across/P the/D busy/ADJ road/N
Musa/PN and/C Bola/PN are/V very/INT good/ADJ friends/N
My/D mother/N cooked/V delicious/ADJ rice/N for/P us/PR
The/D tall/ADJ boy/N kicked/V the/D ball/N over/P the/D fence/N
They/PR always/ADV visit/V their/D grandparents/N at/P Christmas/PN
I/PR was/AUX reading/V an/D interesting/ADJ story/N when/C the/D bell/N rang/V
The/D teacher/N spoke/V loudly/ADV because/C the/D class/N was/V noisy/ADJ
Chidi/PN is/AUX writing/V a/D letter/N to/P his/D uncle/N
The/D weather/N is/V extremely/INT hot/ADJ today/ADV
He/PR put/V the/D keys/N under/P the/D mat/N
Kemi/PN or/C Tunde/PN will/AUX lead/V the/D choir/N
The/D small/ADJ dog/N barked/V at/P the/D stranger/N
We/PR waited/V patiently/ADV for/P the/D doctor/N
The/D women/N sell/V fresh/ADJ tomatoes/N every/D morning/N
Our/D school/N has/V a/D large/ADJ library/N
Emeka/PN ate/V the/D bread/N quickly/ADV and/C left/V
The/D baby/N slept/V peacefully/ADV in/P her/D cot/N
These/D mangoes/N are/V too/INT sour/ADJ
Grace/PN sat/V between/P Ngozi/PN and/C Halima/PN
You/PR should/AUX drink/V clean/ADJ water/N
It/PR rained/V heavily/ADV during/P the/D night/N
The/D pupils/N clapped/V happily/ADV after/P the/D song/N
My/D father/N bought/V a/D new/ADJ car/N in/P December/PN
She/PR quietly/ADV opened/V the/D door/N
Ade/PN looked/V tired/ADJ after/P the/D race/N
Amina/PN found/V her/D pen/N under/P the/D chair/N
He/PR was/V so/INT tired/ADJ that/C he/PR slept/V early/ADV
The/D girls/N danced/V gracefully/ADV at/P the/D party/N
Tolu/PN reads/V her/D books/N carefully/ADV
The/D lazy/ADJ cat/N slept/V on/P the/D warm/ADJ mat/N
Uche/PN came/V early/ADV but/C the/D shop/N was/V empty/ADJ
They/PR have/AUX finished/V their/D homework/N
The/D river/N flows/V gently/ADV through/P the/D village/N
Bayo/PN gave/V me/PR a/D beautiful/ADJ shirt/N
"""
SENTENCES = [
    [tuple(token.split("/")) for token in line.split()]
    for line in TAGGED.strip().splitlines()
]
CLASS = {
    "noun": {"N", "PN"},
    "pronoun": {"PR"},
    "verb": {"V", "AUX"},
    "adjective": {"ADJ"},
    "adverb": {"ADV"},
    "preposition": {"P"},
    "conjunction": {"C"},
    "intensifier": {"INT"},
}
OFFERED = {"N", "PN", "PR", "V", "AUX", "ADJ", "ADV", "P", "C", "INT"}
NAME = {
    "N": "a noun",
    "PN": "a proper noun",
    "PR": "a pronoun",
    "V": "a verb",
    "AUX": "a helping verb",
    "ADJ": "an adjective",
    "ADV": "an adverb",
    "P": "a preposition",
    "C": "a conjunction",
    "INT": "an intensifier",
}


def identify(word_class: str, low: float, high: float, seed: str) -> list[Item]:
    rng = random.Random(seed)
    tags = CLASS[word_class]
    items = []
    for sentence in SENTENCES:
        targets = [w for w, t in sentence if t in tags]
        others = list(
            dict.fromkeys(
                w
                for w, t in sentence
                if t in OFFERED and t not in tags and w not in targets
            )
        )
        if not targets or len(others) < 3:
            continue
        answer = rng.choice(targets)
        wrong = rng.sample(others, 3)
        text = " ".join(w for w, _ in sentence) + "."
        tag_of = {w: t for w, t in sentence}
        difficulty = low + (high - low) * rng.random()
        items.append(
            mc(
                round(difficulty, 2),
                f"Which word in this sentence is {NAME[next(iter(sorted(tags)))] if len(tags) == 1 else 'a ' + word_class}? '{text}'",
                answer,
                wrong,
                f"'{answer}' is {NAME[tag_of[answer]]}.",
                "; ".join(f"'{w}' is {NAME[tag_of[w]]}" for w in wrong) + ".",
                title=f"Finding {'an' if word_class[0] in 'aeiou' else 'a'} {word_class}",
            )
        )
    return items


# ------------------------------------------------------------------ nouns

NOUN_KINDS = {
    "proper": "Lagos Abuja Monday December Niger Zuma Ibadan Christmas Nigeria Olumo",
    "common": "table goat chair teacher bucket road mango book farmer river",
    "collective": "team flock crowd herd choir army class family committee swarm",
    "abstract": "honesty joy courage anger freedom kindness love truth fear wisdom",
}
COUNT = {
    "countable": "chair book orange car pencil bottle egg boy",
    "uncountable": "water rice sand furniture information advice money sugar",
}


def nouns() -> list[Item]:
    rng = random.Random("nouns")
    items = identify("noun", 0.1, 0.35, "nouns-id")
    kinds = list(NOUN_KINDS)
    for kind in kinds:
        words = NOUN_KINDS[kind].split()
        for index, word in enumerate(words[:6]):
            wrong_kinds = [k for k in kinds if k != kind]
            wrong = [rng.choice(NOUN_KINDS[k].split()) for k in wrong_kinds]
            items.append(
                mc(
                    0.35 + 0.05 * kinds.index(kind) + 0.02 * index,
                    f"Which of these is {'an' if kind[0] in 'aeiou' else 'a'} {kind} noun?",
                    word,
                    wrong,
                    f"'{word}' is {'an' if kind[0] in 'aeiou' else 'a'} {kind} noun.",
                    " ".join(
                        f"'{w}' is {'an' if k[0] in 'aeiou' else 'a'} {k} noun."
                        for w, k in zip(wrong, wrong_kinds, strict=True)
                    ),
                    title="Kinds of nouns",
                )
            )
    for kind, words in COUNT.items():
        for index, word in enumerate(words.split()[:4]):
            items.append(
                short(
                    0.55 + 0.03 * index,
                    f"Is '{word}' a countable or an uncountable noun? Answer countable or uncountable.",
                    kind,
                    f"Can you say 'two {word}s'?"
                    if kind == "countable"
                    else f"We do not say 'two {word}s'.",
                    f"So '{word}' is {kind}.",
                    title="Countable and uncountable",
                )
            )
    items += [
        mc(
            0.1,
            "What is a noun?",
            "A word that names a person, place, thing or idea",
            [
                "A word that shows action",
                "A word that describes a noun",
                "A word that joins sentences",
            ],
            "Nouns are naming words.",
            "'Ada', 'Lagos', 'chair' and 'joy' are all nouns.",
        ),
        mc(
            0.3,
            "Which noun should begin with a capital letter?",
            "kano",
            ["city", "river", "market"],
            "Kano is the name of one particular city.",
            "Proper nouns always begin with a capital: Kano.",
        ),
    ]
    return items


PLURALS = [
    ("book", "books", "add -s", ["bookes", "book", "bookies"], 0.1),
    ("bus", "buses", "add -es after s", ["buss", "busies", "bus"], 0.2),
    ("box", "boxes", "add -es after x", ["boxs", "boxen", "boxies"], 0.2),
    (
        "church",
        "churches",
        "add -es after ch",
        ["churchs", "churchies", "church"],
        0.25,
    ),
    ("dish", "dishes", "add -es after sh", ["dishs", "dishies", "dish"], 0.25),
    (
        "baby",
        "babies",
        "consonant + y: change y to i and add -es",
        ["babys", "babyes", "babie"],
        0.35,
    ),
    (
        "lady",
        "ladies",
        "consonant + y: change y to i and add -es",
        ["ladys", "ladyes", "ladie"],
        0.35,
    ),
    ("boy", "boys", "vowel + y: just add -s", ["boies", "boyes", "boyies"], 0.4),
    ("key", "keys", "vowel + y: just add -s", ["kies", "keyes", "keies"], 0.4),
    ("knife", "knives", "-fe becomes -ves", ["knifes", "knifs", "knive"], 0.5),
    ("leaf", "leaves", "-f becomes -ves", ["leafs", "leafes", "leavs"], 0.5),
    ("wife", "wives", "-fe becomes -ves", ["wifes", "wifs", "wivs"], 0.5),
    (
        "potato",
        "potatoes",
        "some words ending in -o add -es",
        ["potatos", "potatoe", "potatoss"],
        0.55,
    ),
    (
        "tomato",
        "tomatoes",
        "some words ending in -o add -es",
        ["tomatos", "tomatoe", "tomatose"],
        0.55,
    ),
    ("radio", "radios", "vowel + o: add -s", ["radioes", "radioz", "radies"], 0.6),
    ("child", "children", "irregular plural", ["childs", "childrens", "childes"], 0.6),
    ("man", "men", "irregular plural", ["mans", "mens", "manes"], 0.6),
    ("woman", "women", "irregular plural", ["womans", "womens", "womanes"], 0.62),
    ("foot", "feet", "irregular plural", ["foots", "feets", "footes"], 0.65),
    ("tooth", "teeth", "irregular plural", ["tooths", "teeths", "toothes"], 0.65),
    ("mouse", "mice", "irregular plural", ["mouses", "mices", "mousen"], 0.7),
    ("ox", "oxen", "irregular plural", ["oxes", "oxs", "oxens"], 0.75),
    (
        "sheep",
        "sheep",
        "same form for one and many",
        ["sheeps", "sheepes", "shoop"],
        0.75,
    ),
    ("deer", "deer", "same form for one and many", ["deers", "deeres", "dear"], 0.8),
    ("goose", "geese", "irregular plural", ["gooses", "geeses", "goosen"], 0.8),
    (
        "mother-in-law",
        "mothers-in-law",
        "add -s to the main word",
        ["mother-in-laws", "mothers-in-laws", "mother-ins-law"],
        0.9,
    ),
    (
        "passer-by",
        "passers-by",
        "add -s to the main word",
        ["passer-bys", "passers-bys", "passer-bies"],
        0.9,
    ),
]


def plurals() -> list[Item]:
    items = []
    for index, (one, many, rule, wrong, difficulty) in enumerate(PLURALS):
        why = [f"Rule: {rule}.", f"So the plural of '{one}' is '{many}'."]
        if index % 2:
            items.append(
                short(
                    difficulty,
                    f"Write the plural of '{one}'.",
                    many,
                    *why,
                    title="Forming plurals",
                )
            )
        else:
            items.append(
                mc(
                    difficulty,
                    f"What is the plural of '{one}'?",
                    many,
                    wrong,
                    *why,
                    title="Forming plurals",
                )
            )
    items += [
        mc(
            0.7,
            "Which noun has no plural form in ordinary use?",
            "furniture",
            ["chair", "table", "bed"],
            "'furniture' is uncountable.",
            "We say 'pieces of furniture', not 'furnitures'.",
        ),
        mc(
            0.75,
            "Which sentence is correct?",
            "She gave me some good advice.",
            [
                "She gave me some good advices.",
                "She gave me an advice.",
                "She gave me many advices.",
            ],
            "'advice' is uncountable.",
            "It takes no -s and no 'an'.",
        ),
        tf(
            0.3,
            "True or false: the plural of 'roof' is 'rooves'.",
            False,
            "'roof' simply adds -s.",
            "The plural is 'roofs'.",
        ),
    ]
    return items


# --------------------------------------------------------------- pronouns

PRON_SUBJ = ["I", "you", "he", "she", "it", "we", "they"]
PRON_FORMS = {
    "I": ("I", "me", "my", "mine"),
    "he": ("he", "him", "his", "his"),
    "she": ("she", "her", "her", "hers"),
    "we": ("we", "us", "our", "ours"),
    "they": ("they", "them", "their", "theirs"),
}
PRON_SENTENCES = [
    ("___ went to the market. (Ada)", "She", ["Her", "Hers", "Herself"], "subject"),
    (
        "Mr Bello called ___ to his office. (Tunde)",
        "him",
        ["he", "his", "himself"],
        "object",
    ),
    ("The teacher praised ___. (Kemi and I)", "us", ["we", "our", "ours"], "object"),
    (
        "___ are going to the stadium. (Musa and I)",
        "We",
        ["Us", "Our", "Ours"],
        "subject",
    ),
    ("This bag is ___. (belongs to me)", "mine", ["my", "me", "I"], "possessive"),
    (
        "That house is ___. (belongs to them)",
        "theirs",
        ["their", "them", "they"],
        "possessive",
    ),
    ("Give the pen to ___. (Ngozi)", "her", ["she", "hers", "herself"], "object"),
    ("___ is my best friend. (Chidi)", "He", ["Him", "His", "Himself"], "subject"),
    ("The red car is ___. (belongs to us)", "ours", ["our", "us", "we"], "possessive"),
    (
        "Between you and ___, the test was easy.",
        "me",
        ["I", "my", "mine"],
        "object after a preposition",
    ),
    ("Bisi and ___ will sweep the class.", "I", ["me", "my", "mine"], "subject"),
    (
        "The goat hurt ___ on the fence. (the goat)",
        "itself",
        ["it", "its", "it's"],
        "reflexive",
    ),
    (
        "We enjoyed ___ at the party.",
        "ourselves",
        ["us", "ours", "ourself"],
        "reflexive",
    ),
    ("The dog wagged ___ tail.", "its", ["it's", "it", "itself"], "possessive"),
    (
        "Who did you see? I saw ___. (Emeka and Bayo)",
        "them",
        ["they", "their", "theirs"],
        "object",
    ),
    (
        "The book on the desk is ___. (belongs to Halima)",
        "hers",
        ["her", "she", "her's"],
        "possessive",
    ),
    (
        "They did the work ___; nobody helped them.",
        "themselves",
        ["theirselves", "themself", "them"],
        "reflexive",
    ),
    ("Let ___ go now. (you and me)", "us", ["we", "our", "ours"], "object"),
    (
        "It was ___ who broke the window, not his brother. (Ola)",
        "he",
        ["him", "his", "himself"],
        "subject (formal English)",
    ),
    (
        "Is this your pen or ___? (belongs to me)",
        "mine",
        ["my", "me", "myself"],
        "possessive",
    ),
]


def pronouns() -> list[Item]:
    items = identify("pronoun", 0.1, 0.3, "pron-id")
    for index, (sentence, answer, wrong, role) in enumerate(PRON_SENTENCES):
        items.append(
            mc(
                0.3 + 0.03 * index,
                f"Choose the right pronoun: {sentence}",
                answer,
                wrong,
                f"The gap needs a pronoun in the {role} position.",
                f"So the answer is '{answer}'.",
                title="Choosing pronouns",
            )
        )
    items += [
        mc(
            0.1,
            "What does a pronoun do?",
            "It takes the place of a noun",
            ["It describes a verb", "It joins two clauses", "It names an action"],
            "Pronouns stand in for nouns.",
            "'Ada is late' becomes 'She is late'.",
        ),
        mc(
            0.5,
            "Which pronoun is in the object form?",
            "them",
            ["they", "we", "she"],
            "Object pronouns receive the action: me, him, her, us, them.",
            "'them' is the object form of 'they'.",
        ),
        mc(
            0.55,
            "Which is a possessive pronoun that stands alone?",
            "yours",
            ["your", "you", "you're"],
            "'yours' replaces a whole noun phrase: 'This is yours.'",
            "'your' needs a noun after it.",
        ),
    ]
    return items


# ------------------------------------------------------------- adjectives

COMPARE = [
    ("tall", "taller", "tallest", "add -er / -est"),
    ("short", "shorter", "shortest", "add -er / -est"),
    ("big", "bigger", "biggest", "double the last letter"),
    ("hot", "hotter", "hottest", "double the last letter"),
    ("thin", "thinner", "thinnest", "double the last letter"),
    ("happy", "happier", "happiest", "y becomes i"),
    ("easy", "easier", "easiest", "y becomes i"),
    ("large", "larger", "largest", "just add -r / -st"),
    ("good", "better", "best", "irregular"),
    ("bad", "worse", "worst", "irregular"),
    ("many", "more", "most", "irregular"),
    ("little", "less", "least", "irregular"),
    (
        "beautiful",
        "more beautiful",
        "most beautiful",
        "long adjectives use more / most",
    ),
    (
        "expensive",
        "more expensive",
        "most expensive",
        "long adjectives use more / most",
    ),
    ("careful", "more careful", "most careful", "long adjectives use more / most"),
    ("wet", "wetter", "wettest", "double the last letter"),
]


def adjectives() -> list[Item]:
    items = identify("adjective", 0.1, 0.35, "adj-id")
    for index, (base, comp, sup, rule) in enumerate(COMPARE):
        hard = rule in ("irregular", "long adjectives use more / most") or index > 7
        items.append(
            short(
                0.4 + 0.03 * (index % 10) + (0.1 if hard else 0),
                f"Write the comparative form of '{base}' (as in 'Ada is ___ than Bola').",
                comp,
                f"Rule: {rule}.",
                f"'{base}' becomes '{comp}'.",
                title="Comparing with adjectives",
            )
        )
        if index % 2 == 0:
            items.append(
                mc(
                    0.45 + 0.03 * (index % 10) + (0.1 if hard else 0),
                    f"Which is the superlative form of '{base}'?",
                    sup,
                    [
                        comp,
                        f"most {base}" if " " not in sup else f"{base}est",
                        f"more {sup}" if " " not in sup else f"{base}er",
                    ],
                    f"Rule: {rule}.",
                    f"The superlative is '{sup}', used when comparing three or more.",
                    title="Comparing with adjectives",
                )
            )
    items += [
        mc(
            0.1,
            "What does an adjective do?",
            "It describes a noun or pronoun",
            [
                "It shows an action",
                "It joins two words",
                "It tells how an action is done",
            ],
            "Adjectives tell us more about nouns.",
            "In 'a red bag', 'red' describes 'bag'.",
        ),
        mc(
            0.65,
            "Which sentence is correct?",
            "Bola is the tallest girl in the class.",
            [
                "Bola is the taller girl in the class.",
                "Bola is the most tallest girl in the class.",
                "Bola is the tallerest girl in the class.",
            ],
            "When comparing one with a whole group, use the superlative.",
            "Never add 'most' to a word that already ends in -est.",
        ),
    ]
    return items


# ------------------------------------------------------------------ verbs


def verbs() -> list[Item]:
    items = identify("verb", 0.1, 0.35, "verb-id")
    helping = [
        ("Chidi is writing a letter.", "is"),
        ("They have finished their homework.", "have"),
        ("You should drink clean water.", "should"),
        ("Kemi will lead the choir.", "will"),
        ("I was reading a story.", "was"),
        ("We can swim very well.", "can"),
        ("The pupils were singing in the hall.", "were"),
        ("She has eaten her lunch.", "has"),
        ("You must obey the rules.", "must"),
        ("He does not like okra.", "does"),
    ]
    for index, (sentence, aux) in enumerate(helping):
        words = [w.strip(".") for w in sentence.split()]
        main = {
            "writing",
            "finished",
            "drink",
            "lead",
            "reading",
            "swim",
            "singing",
            "eaten",
            "obey",
            "like",
        } & set(words)
        main_word = next(iter(main))
        nouns_etc = [w for w in words if w not in (aux, main_word, "not")]
        items.append(
            mc(
                0.4 + 0.03 * index,
                f"Which word is the helping (auxiliary) verb in '{sentence}'?",
                aux,
                [main_word, *nouns_etc[:2]],
                f"'{main_word}' is the main verb: it carries the meaning.",
                f"'{aux}' helps it, so '{aux}' is the helping verb.",
                title="Helping verbs",
            )
        )
        items.append(
            mc(
                0.5 + 0.03 * index,
                f"Which word is the main verb in '{sentence}'?",
                main_word,
                [aux, *nouns_etc[:2]],
                f"'{aux}' is a helping verb.",
                f"'{main_word}' tells us the action, so it is the main verb.",
                title="Main verbs",
            )
        )
    items += [
        mc(
            0.1,
            "What is a verb?",
            "A word that shows an action or a state of being",
            [
                "A word that names a place",
                "A word that describes a noun",
                "A word that joins two ideas",
            ],
            "Verbs are doing or being words.",
            "'run', 'eat' and 'is' are verbs.",
        ),
        tf(
            0.3,
            "True or false: in 'She is happy', the word 'is' is a verb.",
            True,
            "'is' is a form of the verb 'be'.",
            "Here it links 'She' to 'happy'.",
        ),
    ]
    return items


AGREE = [
    (
        "The boy ___ to school every day.",
        "walks",
        ["walk", "walking", "have walk"],
        "'The boy' is singular, so the verb takes -s.",
    ),
    (
        "The boys ___ football every evening.",
        "play",
        ["plays", "playing", "has play"],
        "'The boys' is plural, so no -s.",
    ),
    (
        "My mother ___ in a bank.",
        "works",
        ["work", "working", "are work"],
        "'My mother' is singular.",
    ),
    (
        "Ada and Bola ___ sisters.",
        "are",
        ["is", "was", "be"],
        "Two people joined by 'and' make a plural subject.",
    ),
    (
        "Each of the pupils ___ a book.",
        "has",
        ["have", "are having", "having"],
        "'Each' is singular, whatever follows 'of'.",
    ),
    (
        "Neither Musa nor his friends ___ here.",
        "are",
        ["is", "was", "be"],
        "With 'neither ... nor', the verb agrees with the nearer subject: 'friends'.",
    ),
    (
        "The list of names ___ on the board.",
        "is",
        ["are", "were", "be"],
        "The subject is 'list', not 'names'.",
    ),
    (
        "Everybody ___ the national anthem.",
        "knows",
        ["know", "are knowing", "have know"],
        "'Everybody' is singular.",
    ),
    (
        "Mathematics ___ my favourite subject.",
        "is",
        ["are", "were", "have"],
        "'Mathematics' ends in -s but is singular.",
    ),
    (
        "The news ___ very good today.",
        "is",
        ["are", "were", "have"],
        "'news' is uncountable and singular.",
    ),
    (
        "Two of my friends ___ in JSS 2.",
        "are",
        ["is", "was", "has"],
        "'Two of my friends' is plural.",
    ),
    (
        "She ___ not like pepper soup.",
        "does",
        ["do", "doing", "have"],
        "'She' takes 'does'.",
    ),
    (
        "They ___ their homework every night.",
        "do",
        ["does", "doing", "is do"],
        "'They' takes 'do'.",
    ),
    (
        "There ___ many people at the market.",
        "were",
        ["was", "is", "has"],
        "The real subject is 'many people', which is plural.",
    ),
    (
        "There ___ a goat in the compound.",
        "is",
        ["are", "were", "have"],
        "The real subject is 'a goat', which is singular.",
    ),
    (
        "The scissors ___ on the table.",
        "are",
        ["is", "was", "has"],
        "'scissors' is always plural.",
    ),
    (
        "One of the girls ___ sick.",
        "is",
        ["are", "were", "have"],
        "The subject is 'One', which is singular.",
    ),
    (
        "Bread and butter ___ my favourite breakfast.",
        "is",
        ["are", "were", "have"],
        "'Bread and butter' is one dish, so it is singular.",
    ),
    (
        "The teacher, with her pupils, ___ going on an excursion.",
        "is",
        ["are", "were", "have"],
        "Words after 'with' do not change the subject 'teacher'.",
    ),
    (
        "He ___ to church on Sundays.",
        "goes",
        ["go", "going", "gone"],
        "'He' takes -s or -es: 'goes'.",
    ),
    (
        "The dogs ___ loudly at night.",
        "bark",
        ["barks", "barking", "has bark"],
        "'The dogs' is plural.",
    ),
    (
        "My brother ___ a new bicycle.",
        "has",
        ["have", "having", "are"],
        "'My brother' is singular, so 'has'.",
    ),
    (
        "Twenty naira ___ not enough for the bus fare.",
        "is",
        ["are", "were", "have"],
        "An amount of money is treated as one sum.",
    ),
    (
        "The cattle ___ grazing in the field.",
        "are",
        ["is", "was", "has"],
        "'cattle' is always plural.",
    ),
    (
        "Either Ngozi or Halima ___ the prize.",
        "has won",
        ["have won", "are winning", "were won"],
        "With 'either ... or', the verb agrees with the nearer subject, 'Halima'.",
    ),
]


def agreement() -> list[Item]:
    items = []
    for index, (sentence, answer, wrong, why) in enumerate(AGREE):
        items.append(
            mc(
                0.1 + 0.03 * index,
                f"Choose the verb that agrees with the subject: {sentence}",
                answer,
                wrong,
                why,
                f"So the answer is '{answer}'.",
                title="Subject and verb agreement",
            )
        )
    items += [
        tf(
            0.2,
            "True or false: 'The girls is happy' is correct.",
            False,
            "'The girls' is plural.",
            "It should be 'The girls are happy'.",
        ),
        tf(
            0.25,
            "True or false: 'He go to school' is correct.",
            False,
            "'He' is singular.",
            "It should be 'He goes to school'.",
        ),
    ]
    return items


# ---------------------------------------------------------------- adverbs

ADV_KIND = [
    ("quickly", "manner"),
    ("slowly", "manner"),
    ("carefully", "manner"),
    ("loudly", "manner"),
    ("well", "manner"),
    ("yesterday", "time"),
    ("today", "time"),
    ("soon", "time"),
    ("now", "time"),
    ("tomorrow", "time"),
    ("here", "place"),
    ("there", "place"),
    ("everywhere", "place"),
    ("outside", "place"),
    ("upstairs", "place"),
    ("always", "frequency"),
    ("often", "frequency"),
    ("never", "frequency"),
    ("sometimes", "frequency"),
    ("usually", "frequency"),
]
ASK = {"manner": "how", "time": "when", "place": "where", "frequency": "how often"}


def adverbs() -> list[Item]:
    rng = random.Random("adverbs")
    items = identify("adverb", 0.1, 0.35, "adv-id")
    kinds = list(ASK)
    for index, (word, kind) in enumerate(ADV_KIND):
        items.append(
            mc(
                0.35 + 0.02 * index,
                f"What kind of adverb is '{word}'?",
                f"Adverb of {kind}",
                [f"Adverb of {k}" for k in kinds if k != kind],
                f"'{word}' answers the question '{ASK[kind]}?'.",
                f"So it is an adverb of {kind}.",
                title="Kinds of adverbs",
            )
        )
    forms = [
        ("quick", "quickly"),
        ("happy", "happily"),
        ("careful", "carefully"),
        ("gentle", "gently"),
        ("easy", "easily"),
        ("good", "well"),
        ("true", "truly"),
        ("noisy", "noisily"),
    ]
    for index, (adj, adv) in enumerate(forms):
        items.append(
            short(
                0.5 + 0.04 * index,
                f"Change the adjective '{adj}' into an adverb of manner.",
                adv,
                "Most adverbs of manner add -ly to the adjective, with spelling changes for -y, -le and -ue."
                if adj != "good"
                else "'good' is irregular.",
                f"'{adj}' becomes '{adv}'.",
                title="Making adverbs",
            )
        )
    del rng
    return items


# ----------------------------------------------------------- prepositions

PREP = [
    ("We have English ___ Monday.", "on", ["in", "at", "by"], "Use 'on' with days."),
    (
        "School starts ___ 8 o'clock.",
        "at",
        ["on", "in", "by"],
        "Use 'at' with clock times.",
    ),
    ("My birthday is ___ March.", "in", ["on", "at", "by"], "Use 'in' with months."),
    (
        "Nigeria became independent ___ 1960.",
        "in",
        ["on", "at", "by"],
        "Use 'in' with years.",
    ),
    (
        "Independence Day is ___ 1st October.",
        "on",
        ["in", "at", "by"],
        "Use 'on' with dates.",
    ),
    ("We rest ___ night.", "at", ["in", "on", "by"], "We say 'at night'."),
    (
        "The farmers work ___ the morning.",
        "in",
        ["on", "at", "by"],
        "We say 'in the morning'.",
    ),
    (
        "Ada is good ___ Mathematics.",
        "at",
        ["in", "on", "for"],
        "We say 'good at' a subject or skill.",
    ),
    ("He is afraid ___ snakes.", "of", ["from", "with", "for"], "We say 'afraid of'."),
    (
        "The pupils listened ___ the teacher.",
        "to",
        ["at", "for", "on"],
        "We say 'listen to'.",
    ),
    (
        "She is married ___ a doctor.",
        "to",
        ["with", "by", "for"],
        "We say 'married to'.",
    ),
    (
        "This gift is different ___ that one.",
        "from",
        ["than", "with", "of"],
        "We say 'different from'.",
    ),
    (
        "The cat jumped ___ the wall.",
        "over",
        ["between", "among", "since"],
        "'over' shows movement from one side to the other above something.",
    ),
    (
        "Share the sweets ___ the three children.",
        "among",
        ["between", "beside", "since"],
        "Use 'among' for more than two.",
    ),
    (
        "Share the orange ___ the two boys.",
        "between",
        ["among", "beside", "since"],
        "Use 'between' for two.",
    ),
    (
        "I have lived here ___ 2020.",
        "since",
        ["for", "from", "at"],
        "Use 'since' with a starting point in time.",
    ),
    (
        "I have lived here ___ five years.",
        "for",
        ["since", "from", "at"],
        "Use 'for' with a length of time.",
    ),
    (
        "The book fell ___ the floor.",
        "onto",
        ["into", "since", "among"],
        "'onto' shows movement to a surface.",
    ),
    (
        "She poured the water ___ the bucket.",
        "into",
        ["onto", "since", "among"],
        "'into' shows movement to the inside of something.",
    ),
    (
        "He travelled to Kano ___ bus.",
        "by",
        ["on", "with", "in"],
        "We say 'by bus', 'by car', 'by air'.",
    ),
    (
        "The ball rolled ___ the table and stopped there.",
        "under",
        ["since", "among", "during"],
        "'under' gives a position below something.",
    ),
    (
        "We stayed indoors ___ the storm.",
        "during",
        ["since", "among", "between"],
        "'during' means at some time within a period.",
    ),
    (
        "The school is ___ the church and the market.",
        "between",
        ["among", "since", "during"],
        "'between' places something with one thing on each side.",
    ),
    (
        "I congratulated her ___ her success.",
        "on",
        ["for", "at", "with"],
        "We say 'congratulate someone on' something.",
    ),
    (
        "He apologised ___ coming late.",
        "for",
        ["on", "at", "of"],
        "We say 'apologise for'.",
    ),
    ("Ngozi is fond ___ music.", "of", ["at", "with", "in"], "We say 'fond of'."),
]


def prepositions() -> list[Item]:
    items = identify("preposition", 0.1, 0.3, "prep-id")
    for index, (sentence, answer, wrong, why) in enumerate(PREP):
        items.append(
            mc(
                0.25 + 0.025 * index,
                f"Choose the right preposition: {sentence}",
                answer,
                wrong,
                why,
                f"So the answer is '{answer}'.",
                title="Using prepositions",
            )
        )
    return items


# ----------------------------------------------------------- conjunctions

CONJ = [
    (
        "I was hungry, ___ I ate some bread.",
        "so",
        ["but", "or", "although"],
        "The second part is a result of the first.",
    ),
    (
        "She is poor, ___ she is very happy.",
        "but",
        ["so", "because", "or"],
        "The two parts contrast.",
    ),
    (
        "Do you want tea ___ coffee?",
        "or",
        ["but", "so", "because"],
        "'or' gives a choice.",
    ),
    (
        "We stayed at home ___ it was raining.",
        "because",
        ["so", "but", "or"],
        "The second part gives the reason.",
    ),
    (
        "Bola ___ Musa are classmates.",
        "and",
        ["but", "or", "so"],
        "'and' joins two people doing the same thing.",
    ),
    (
        "___ it was late, the shop was still open.",
        "Although",
        ["Because", "So", "Or"],
        "'Although' introduces a contrast.",
    ),
    (
        "Wait here ___ I come back.",
        "until",
        ["because", "although", "or"],
        "'until' means up to the time that.",
    ),
    (
        "You will pass ___ you study hard.",
        "if",
        ["but", "or", "although"],
        "'if' gives a condition.",
    ),
    (
        "He ran fast ___ he could catch the bus.",
        "so that",
        ["but", "although", "or"],
        "'so that' gives a purpose.",
    ),
    (
        "She sang ___ she was washing the plates.",
        "while",
        ["but", "or", "so"],
        "'while' means at the same time as.",
    ),
    (
        "Neither Ade ___ his brother came to the party.",
        "nor",
        ["or", "and", "but"],
        "'neither' pairs with 'nor'.",
    ),
    (
        "Either you sweep the floor ___ you wash the plates.",
        "or",
        ["nor", "and", "but"],
        "'either' pairs with 'or'.",
    ),
    (
        "___ you work hard, you will not succeed.",
        "Unless",
        ["If", "Because", "So"],
        "'Unless' means 'if not'.",
    ),
    (
        "Not only is she clever, ___ she is also kind.",
        "but",
        ["and", "or", "so"],
        "'not only' pairs with 'but (also)'.",
    ),
    (
        "I will call you ___ I reach Abuja.",
        "when",
        ["but", "or", "although"],
        "'when' tells the time of the second action.",
    ),
    (
        "He is both tall ___ strong.",
        "and",
        ["or", "nor", "but"],
        "'both' pairs with 'and'.",
    ),
    (
        "We left early ___ we would not miss the bus.",
        "so that",
        ["although", "unless", "or"],
        "'so that' gives the purpose.",
    ),
    (
        "She did not go to school, ___ she was sick.",
        "for",
        ["so", "or", "nor"],
        "'for' can mean 'because' in formal writing.",
    ),
]


def conjunctions() -> list[Item]:
    items = identify("conjunction", 0.1, 0.3, "conj-id")
    for index, (sentence, answer, wrong, why) in enumerate(CONJ):
        items.append(
            mc(
                0.25 + 0.035 * index,
                f"Choose the best conjunction: {sentence}",
                answer,
                wrong,
                why,
                f"So the answer is '{answer}'.",
                title="Using conjunctions",
            )
        )
    items.append(
        mc(
            0.1,
            "What does a conjunction do?",
            "It joins words, phrases or clauses",
            ["It names a person", "It describes an action", "It shows position"],
            "Conjunctions are joining words.",
            "'and', 'but' and 'because' are conjunctions.",
        )
    )
    return items


# ---------------------------------------------------- articles, determiners

A_AN = [
    ("orange", "an", "a vowel sound"),
    ("egg", "an", "a vowel sound"),
    ("pen", "a", "a consonant sound"),
    ("umbrella", "an", "a vowel sound"),
    ("hour", "an", "a vowel sound, because the 'h' is silent"),
    ("honest man", "an", "a vowel sound, because the 'h' is silent"),
    ("university", "a", "the consonant sound /j/"),
    ("uniform", "a", "the consonant sound /j/"),
    ("European", "a", "the consonant sound /j/"),
    ("one-way road", "a", "the consonant sound /w/"),
    ("X-ray", "an", "a vowel sound: 'ex'"),
    ("MP", "an", "a vowel sound: 'em'"),
    ("house", "a", "a consonant sound"),
    ("NYSC member", "an", "a vowel sound: 'en'"),
    ("useful tool", "a", "the consonant sound /j/"),
    ("heir", "an", "a vowel sound, because the 'h' is silent"),
    ("eagle", "an", "a vowel sound"),
]
THE = [
    (
        "___ sun rises in the east.",
        "The",
        ["A", "An", "No article"],
        "There is only one sun, so we use 'the'.",
    ),
    (
        "She plays ___ piano very well.",
        "the",
        ["a", "an", "no article"],
        "We use 'the' with musical instruments we play.",
    ),
    (
        "We play ___ football after school.",
        "no article",
        ["the", "a", "an"],
        "Games and sports take no article.",
    ),
    (
        "___ Niger is the longest river in West Africa.",
        "The",
        ["A", "An", "No article"],
        "Rivers take 'the'.",
    ),
    (
        "I saw a dog. ___ dog was black.",
        "The",
        ["A", "An", "No article"],
        "The second time we mention the same dog, we use 'the'.",
    ),
    (
        "Ada wants to be ___ engineer.",
        "an",
        ["a", "the", "no article"],
        "A job, mentioned for the first time, with a vowel sound: 'an engineer'.",
    ),
    (
        "___ Lagos is a busy city.",
        "No article",
        ["The", "A", "An"],
        "Names of cities take no article.",
    ),
    (
        "He is ___ best player in the team.",
        "the",
        ["a", "an", "no article"],
        "Superlatives take 'the'.",
    ),
]
PARTITIVES = [
    ("a ___ of bread", "loaf", ["flock", "pair", "bunch"]),
    ("a ___ of shoes", "pair", ["loaf", "flock", "bar"]),
    ("a ___ of bananas", "bunch", ["pair", "loaf", "bar"]),
    ("a ___ of soap", "bar", ["flock", "pair", "bunch"]),
    ("a ___ of paper", "sheet", ["flock", "loaf", "bunch"]),
    ("a ___ of advice", "piece", ["loaf", "flock", "pair"]),
    ("a ___ of sheep", "flock", ["pair", "loaf", "bar"]),
    ("a ___ of cattle", "herd", ["loaf", "bar", "sheet"]),
    ("a ___ of bees", "swarm", ["loaf", "bar", "pair"]),
    ("a ___ of trousers", "pair", ["sheet", "loaf", "herd"]),
    ("a ___ of sugar", "cube", ["flock", "herd", "pair"]),
    ("a ___ of keys", "bunch", ["loaf", "herd", "sheet"]),
    ("a ___ of water", "glass", ["flock", "herd", "pair"]),
    ("a ___ of tea", "cup", ["herd", "swarm", "pair"]),
    ("a ___ of rice", "bag", ["flock", "swarm", "pair"]),
    ("a ___ of cake", "slice", ["flock", "herd", "pair"]),
    ("a ___ of players", "team", ["loaf", "bar", "sheet"]),
    ("a ___ of people", "crowd", ["loaf", "bar", "pair"]),
    ("a ___ of sand", "heap", ["flock", "swarm", "pair"]),
    ("a ___ of rain", "drop", ["flock", "herd", "bunch"]),
    ("a ___ of fish", "school", ["loaf", "bar", "pair"]),
    ("a ___ of grapes", "bunch", ["loaf", "herd", "sheet"]),
    ("a ___ of news", "piece", ["loaf", "flock", "pair"]),
    ("a ___ of furniture", "piece", ["herd", "flock", "pair"]),
    ("a ___ of milk", "carton", ["flock", "swarm", "pair"]),
    ("a ___ of singers", "choir", ["loaf", "bar", "sheet"]),
]
MUCH_MANY = [
    (
        "How ___ water is in the bucket?",
        "much",
        ["many", "few", "a few"],
        "'water' is uncountable, so 'much'.",
    ),
    (
        "How ___ pupils are in your class?",
        "many",
        ["much", "little", "a little"],
        "'pupils' is countable, so 'many'.",
    ),
    (
        "There is only a ___ rice left.",
        "little",
        ["few", "many", "several"],
        "'rice' is uncountable, so 'a little'.",
    ),
    (
        "Only a ___ people came to the meeting.",
        "few",
        ["little", "much", "less"],
        "'people' is countable, so 'a few'.",
    ),
    (
        "We do not have ___ time.",
        "much",
        ["many", "few", "several"],
        "'time' here is uncountable.",
    ),
    (
        "She has ___ friends in her new school.",
        "many",
        ["much", "little", "less"],
        "'friends' is countable.",
    ),
    (
        "I need ___ information about the trip.",
        "some",
        ["many", "a few", "several"],
        "'information' is uncountable; 'some' fits.",
    ),
    (
        "___ of the boys passed the test.",
        "All",
        ["Much", "Little", "Every"],
        "Before 'of the boys' we can use 'all'; 'every' cannot be followed by 'of'.",
    ),
]


def articles() -> list[Item]:
    items = []
    for index, (noun, art, why) in enumerate(A_AN):
        hard = "silent" in why or "/j/" in why or "/w/" in why or ":" in why
        items.append(
            short(
                0.15 + 0.02 * index + (0.3 if hard else 0),
                f"Write a or an before '{noun}'.",
                art,
                f"'{noun}' begins with {why}.",
                f"So we write '{art} {noun}'.",
                title="a or an",
            )
        )
    for index, (sentence, answer, wrong, why) in enumerate(THE):
        items.append(
            mc(
                0.4 + 0.05 * index,
                f"Choose the right article: {sentence}",
                answer,
                wrong,
                why,
                f"So the answer is '{answer}'.",
                title="Using 'the'",
            )
        )
    for index, (phrase, answer, wrong, why) in enumerate(MUCH_MANY):
        items.append(
            mc(
                0.45 + 0.04 * index,
                f"Choose the right word: {phrase}",
                answer,
                wrong,
                why,
                f"So the answer is '{answer}'.",
                title="Quantifiers",
            )
        )
    return items


def partitives() -> list[Item]:
    items = []
    for index, (phrase, answer, wrong) in enumerate(PARTITIVES):
        items.append(
            mc(
                0.2 + 0.04 * index,
                f"Complete the phrase: {phrase}",
                answer,
                wrong,
                f"'{phrase.split('of ')[1]}' is measured or grouped as a {answer}.",
                f"So we say '{phrase.replace('___', answer)}'.",
                title="Partitives and collectives",
            )
        )
    items += [
        mc(
            0.1,
            "What is a partitive?",
            "A phrase that names a part or amount of something",
            [
                "A word that shows action",
                "A joining word",
                "A describing word for verbs",
            ],
            "Partitives let us count things we cannot count on their own.",
            "'a loaf of bread', 'a piece of advice'.",
        ),
        mc(
            0.6,
            "Which sentence is correct?",
            "Please give me two pieces of advice.",
            [
                "Please give me two advices.",
                "Please give me an advices.",
                "Please give me two advice.",
            ],
            "'advice' is uncountable.",
            "We count it with a partitive: 'pieces of advice'.",
        ),
        mc(
            0.7,
            "Which sentence is correct?",
            "He bought three loaves of bread.",
            [
                "He bought three loafs of bread.",
                "He bought three breads.",
                "He bought three loaves of breads.",
            ],
            "'loaf' becomes 'loaves'.",
            "'bread' stays uncountable.",
        ),
        tf(
            0.4,
            "True or false: 'a sheet of paper' is a partitive phrase.",
            True,
            "'a sheet of' tells us how much paper.",
            "So it is a partitive.",
        ),
        tf(
            0.45,
            "True or false: we can say 'a luggage'.",
            False,
            "'luggage' is uncountable.",
            "We say 'a piece of luggage'.",
        ),
        tf(
            0.5,
            "True or false: we can say 'some furniture'.",
            True,
            "'some' goes with uncountable nouns.",
            "So 'some furniture' is correct.",
        ),
    ]
    return items


INTENS = [
    (
        "The tea is ___ hot to drink.",
        "too",
        ["very", "so", "enough"],
        "'too ... to' means more than is good or possible.",
    ),
    (
        "She is ___ clever that she won every prize.",
        "so",
        ["too", "very", "enough"],
        "'so ... that' gives a result.",
    ),
    (
        "He is not tall ___ to reach the shelf.",
        "enough",
        ["too", "so", "very"],
        "'enough' comes after the adjective and means 'as much as needed'.",
    ),
    (
        "The film was ___ interesting.",
        "very",
        ["too", "enough", "such"],
        "'very' simply makes the adjective stronger.",
    ),
    (
        "It was ___ a good match that everyone cheered.",
        "such",
        ["so", "too", "very"],
        "'such' comes before 'a' + adjective + noun.",
    ),
    (
        "The box is ___ heavy for a child to carry.",
        "too",
        ["so", "enough", "such"],
        "'too heavy for a child to carry' means the child cannot carry it.",
    ),
    (
        "The road was ___ bad that the bus could not pass.",
        "so",
        ["too", "such", "enough"],
        "'so + adjective + that' gives a result.",
    ),
    (
        "Is the water warm ___ for a bath?",
        "enough",
        ["too", "so", "very"],
        "'enough' follows the adjective.",
    ),
    (
        "It is ___ cold this morning.",
        "rather",
        ["enough", "such", "too much"],
        "'rather' softens or slightly strengthens an adjective.",
    ),
    (
        "The exam was ___ difficult; nobody finished it.",
        "extremely",
        ["enough", "such", "too much"],
        "'extremely' makes the adjective much stronger.",
    ),
    (
        "The shirt is ___ small for me; I cannot wear it.",
        "too",
        ["very", "enough", "such"],
        "'too small for me' means it does not fit.",
    ),
    (
        "She was ___ tired that she slept in the bus.",
        "so",
        ["too", "such", "enough"],
        "'so + adjective + that' gives a result.",
    ),
    (
        "He spoke ___ quickly that nobody understood him.",
        "so",
        ["too", "such", "enough"],
        "'so + adverb + that' gives a result.",
    ),
    (
        "They are ___ kind people.",
        "such",
        ["so", "too", "enough"],
        "'such' comes before adjective + plural noun.",
    ),
    (
        "You are old ___ to wash your own clothes.",
        "enough",
        ["too", "so", "very"],
        "'old enough to' means as old as needed.",
    ),
    (
        "The soup is ___ salty; please add some water.",
        "too",
        ["enough", "such", "so that"],
        "'too salty' means more salt than is good.",
    ),
]


def intensifiers() -> list[Item]:
    items = identify("intensifier", 0.1, 0.3, "int-id")
    for index, (sentence, answer, wrong, why) in enumerate(INTENS):
        items.append(
            mc(
                0.25 + 0.05 * index,
                f"Choose the best word: {sentence}",
                answer,
                wrong,
                why,
                f"So the answer is '{answer}'.",
                title="Using intensifiers",
            )
        )
    words = ["very", "too", "so", "quite", "rather", "extremely", "really", "fairly"]
    for index, word in enumerate(words):
        pool = [
            "table",
            "jump",
            "under",
            "quickly",
            "and",
            "river",
            "sing",
            "beside",
            "they",
            "slowly",
        ]
        items.append(
            mc(
                0.2 + 0.03 * index,
                "Which of these words is an intensifier?",
                word,
                [pool[(index * 3 + k) % len(pool)] for k in range(3)],
                f"'{word}' makes an adjective or adverb stronger or weaker.",
                "So it is an intensifier.",
                title="Spotting intensifiers",
            )
        )
    items.append(
        mc(
            0.1,
            "What does an intensifier do?",
            "It makes an adjective or adverb stronger or weaker",
            ["It names a thing", "It joins two clauses", "It replaces a noun"],
            "Intensifiers change how strong a describing word is.",
            "'very hot', 'too slowly'.",
        )
    )
    return items


GENERATORS = {
    "jss1_eng_nouns": bank(nouns, "Nouns"),
    "jss1_eng_plurals": bank(plurals, "Plural nouns"),
    "jss1_eng_pronouns": bank(pronouns, "Pronouns"),
    "jss1_eng_adjectives": bank(adjectives, "Adjectives"),
    "jss1_eng_verbs": bank(verbs, "Verbs"),
    "jss1_eng_agreement": bank(agreement, "Subject and verb agreement"),
    "jss1_eng_adverbs": bank(adverbs, "Adverbs"),
    "jss1_eng_prepositions": bank(prepositions, "Prepositions"),
    "jss1_eng_conjunctions": bank(conjunctions, "Conjunctions"),
    "jss1_eng_articles": bank(articles, "Articles and quantifiers"),
    "jss1_eng_partitives": bank(partitives, "Partitives"),
    "jss1_eng_intensifiers": bank(intensifiers, "Intensifiers"),
}
