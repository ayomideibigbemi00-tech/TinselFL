"""JSS1 English Studies: speech work (organs of speech, vowels, diphthongs,
consonants, clusters, syllables and stress).

Sounds use the British (RP) symbols taught in Nigerian schools. Every word in
a vowel list is a one-syllable word, so "the same vowel sound" is never in
doubt. Words marked tricky are spelt in a way that hides their sound; those
items are rated harder.
"""

from __future__ import annotations

import random

from .english_lib import Item, bank, mc, short, tf

# sound -> (plain words, tricky words)
VOWELS = {
    "/iː/": (
        "seat feet sheep meat team green leave cheap beat week",
        "key field piece these quay",
    ),
    "/ɪ/": (
        "sit fit ship bit pin fish milk hill lip big",
        "hymn build myth sieve guilt",
    ),
    "/e/": (
        "set bed pen ten egg net bell red step west",
        "said says head bread friend",
    ),
    "/æ/": ("sat cat man hat map bag lamp hand black cap", "plait"),
    "/ɑː/": (
        "car star farm card park bar hard dark march arm",
        "heart half calm palm clerk",
    ),
    "/ɒ/": ("pot hot dog shop rock box top lot cost long", "want what wash swan cough"),
    "/ɔː/": (
        "saw law door floor board fork short sport horse corn",
        "caught thought warm walk four",
    ),
    "/ʊ/": (
        "put book good foot cook wood look full pull push",
        "could should would wolf",
    ),
    "/uː/": (
        "food school moon spoon blue room tool boot cool noon",
        "shoe two fruit juice move soup lose",
    ),
    "/ʌ/": (
        "cut cup but sun bus run jump drum mud gum",
        "blood flood son come does love",
    ),
    "/ɜː/": (
        "bird girl turn burn nurse hurt first shirt term fern",
        "word work heard earth world",
    ),
    "/eɪ/": (
        "day pay rain gate face late play make cake train",
        "eight great they weigh break",
    ),
    "/aɪ/": (
        "my fly time bike rice kite fine nine side life",
        "buy eye high guide height",
    ),
    "/ɔɪ/": ("boy toy coin voice oil noise joy point soil boil", "buoy"),
    "/əʊ/": (
        "go boat home road coat note rope bone stone hope",
        "know though sew toe soul",
    ),
    "/aʊ/": ("cow how now town house mouth loud cloud shout count", "bough"),
    "/ɪə/": ("here ear near dear fear clear year beard hear cheer", "pier"),
    "/eə/": (
        "hair care chair fair stair air pair dare share rare",
        "where bear wear their there",
    ),
    "/ʊə/": ("tour cure pure moor lure", "sure"),
}
LONG = ["/iː/", "/ɑː/", "/ɔː/", "/uː/", "/ɜː/"]
SHORT = ["/ɪ/", "/e/", "/æ/", "/ɒ/", "/ʊ/", "/ʌ/", "/ə/"]
DIPH = ["/eɪ/", "/aɪ/", "/ɔɪ/", "/əʊ/", "/aʊ/", "/ɪə/", "/eə/", "/ʊə/"]

# which sounds make good wrong answers for each sound
CONTRAST = {
    "/iː/": ["/ɪ/", "/e/", "/eɪ/", "/aɪ/"],
    "/ɪ/": ["/iː/", "/e/", "/æ/", "/aɪ/"],
    "/e/": ["/æ/", "/ɪ/", "/eɪ/", "/ɜː/"],
    "/æ/": ["/e/", "/ɑː/", "/ʌ/", "/eɪ/"],
    "/ɑː/": ["/æ/", "/ʌ/", "/ɔː/", "/ɜː/"],
    "/ɒ/": ["/ɔː/", "/ʌ/", "/əʊ/", "/ɑː/"],
    "/ɔː/": ["/ɒ/", "/əʊ/", "/ɑː/", "/ɜː/"],
    "/ʊ/": ["/uː/", "/ʌ/", "/ɒ/", "/əʊ/"],
    "/uː/": ["/ʊ/", "/əʊ/", "/ɔː/", "/ʌ/"],
    "/ʌ/": ["/ɒ/", "/æ/", "/ɑː/", "/ʊ/"],
    "/ɜː/": ["/ɑː/", "/e/", "/ɔː/", "/ʌ/"],
    "/eɪ/": ["/e/", "/aɪ/", "/iː/", "/eə/"],
    "/aɪ/": ["/eɪ/", "/ɔɪ/", "/ɪ/", "/aʊ/"],
    "/ɔɪ/": ["/aɪ/", "/ɔː/", "/əʊ/", "/aʊ/"],
    "/əʊ/": ["/ɔː/", "/aʊ/", "/ɒ/", "/uː/"],
    "/aʊ/": ["/əʊ/", "/aɪ/", "/ɔː/", "/ʌ/"],
    "/ɪə/": ["/eə/", "/iː/", "/ɜː/", "/aɪ/"],
    "/eə/": ["/ɪə/", "/eɪ/", "/ɜː/", "/ɑː/"],
    "/ʊə/": ["/ɔː/", "/uː/", "/əʊ/", "/ɜː/"],
}


def _words(sound: str) -> tuple[list[str], list[str]]:
    plain, tricky = VOWELS[sound]
    return plain.split(), tricky.split()


def _sound_items(sounds: list[str], seed: str, kind: str = "vowel sound") -> list[Item]:
    """Items about which word has which sound, built from the lists above."""

    rng = random.Random(seed)
    items: list[Item] = []

    for sound in sounds:
        plain, tricky = _words(sound)
        others = CONTRAST[sound]

        def wrong_words(
            avoid: str, others: list[str] = others
        ) -> tuple[list[str], list[str]]:
            picks = rng.sample(others, 3)
            return [rng.choice(_words(s)[0]) for s in picks if s != avoid], picks

        # same sound as a key word
        for index, word in enumerate(plain[:6] + tricky):
            key = plain[(index + 3) % len(plain)]
            wrong, picks = wrong_words(sound)
            hidden = word in tricky
            items.append(
                mc(
                    0.6 + 0.04 * (index % 5) if hidden else 0.15 + 0.05 * (index % 6),
                    f"Which word has the same {kind} as '{key}'?",
                    word,
                    wrong,
                    f"'{key}' has the {kind} {sound}.",
                    f"'{word}' has {sound} too"
                    + (", even though its spelling hides it." if hidden else "."),
                    f"The others have {', '.join(picks[:-1])} and {picks[-1]}.",
                    title="Matching vowel sounds",
                )
            )

        # which word contains the sound (symbol given)
        for index, word in enumerate(plain[6:9]):
            wrong, picks = wrong_words(sound)
            items.append(
                mc(
                    0.35 + 0.05 * index,
                    f"Which word contains the {kind} {sound}?",
                    word,
                    wrong,
                    f"Say each word slowly and listen to its {kind}.",
                    f"'{word}' has {sound}; the others have {', '.join(picks[:-1])} and {picks[-1]}.",
                    title="Finding a sound",
                )
            )

        # odd one out
        for index in range(2):
            same = rng.sample(plain, 2) + [tricky[index % len(tricky)]]
            odd_sound = others[index]
            odd = rng.choice(_words(odd_sound)[0])
            items.append(
                mc(
                    0.75 + 0.08 * index,
                    f"Three of these words share one {kind}. Which word does NOT?",
                    odd,
                    same,
                    f"{', '.join(repr(w) for w in same)} all have {sound}.",
                    f"'{odd}' has {odd_sound} instead.",
                    title="Odd one out",
                )
            )

    return items


# ---------------------------------------------------------------- organs


def speech_organs() -> list[Item]:
    items = [
        mc(
            0.1,
            "Where does the air we use for speaking come from?",
            "The lungs",
            ["The stomach", "The heart", "The nose only"],
            "We speak on air breathed out.",
            "It is pushed up from the lungs.",
        ),
        mc(
            0.15,
            "Which part of the body vibrates to make voiced sounds?",
            "The vocal cords",
            ["The teeth", "The lips", "The hard palate"],
            "Voiced sounds are made while the vocal cords vibrate.",
            "Touch your throat while saying 'zzz' to feel them.",
        ),
        mc(
            0.2,
            "Which organ of speech moves the most when we talk?",
            "The tongue",
            ["The teeth", "The hard palate", "The nose"],
            "The tongue changes shape and position for almost every sound.",
            "Teeth, palate and nose do not move.",
        ),
        mc(
            0.2,
            "Which sounds are made with both lips?",
            "/p/, /b/ and /m/",
            ["/t/, /d/ and /n/", "/k/, /g/ and /ŋ/", "/f/, /v/ and /s/"],
            "Press your lips together and release them for /p/ and /b/.",
            "/m/ also closes both lips, with air going out through the nose.",
        ),
        mc(
            0.25,
            "Which organs make /f/ and /v/?",
            "The lower lip and the upper teeth",
            [
                "Both lips",
                "The tongue and the soft palate",
                "The tongue and the teeth ridge",
            ],
            "Rest your top teeth on your lower lip and blow.",
            "That makes /f/; add voice and it becomes /v/.",
        ),
        mc(
            0.3,
            "Where is the tongue when you say /θ/ as in 'thin'?",
            "Between the teeth",
            ["On the soft palate", "Behind the lower teeth", "Touching both lips"],
            "Put the tip of the tongue lightly between the upper and lower teeth.",
            "Blow air out: that is /θ/.",
        ),
        mc(
            0.35,
            "The bony ridge just behind the upper front teeth is called the...",
            "Alveolar ridge",
            ["Soft palate", "Hard palate", "Uvula"],
            "Feel it with the tip of your tongue.",
            "/t/, /d/, /n/, /s/ and /z/ are all made there.",
        ),
        mc(
            0.4,
            "For /k/ and /g/, the back of the tongue presses against the...",
            "Soft palate",
            ["Alveolar ridge", "Upper teeth", "Lips"],
            "Say 'cake' and feel where the tongue stops the air.",
            "It is far back in the mouth, at the soft palate (velum).",
        ),
        mc(
            0.45,
            "For which sounds does air go out through the nose?",
            "/m/, /n/ and /ŋ/",
            ["/p/, /t/ and /k/", "/f/, /s/ and /ʃ/", "/l/, /r/ and /w/"],
            "These are the nasal sounds.",
            "Hold your nose while saying 'mmm' and the sound stops.",
        ),
        mc(
            0.5,
            "What is the main difference between a vowel and a consonant?",
            "Air flows freely for a vowel but is blocked or narrowed for a consonant",
            [
                "A vowel is always long and a consonant is always short",
                "A consonant uses the voice but a vowel does not",
                "Vowels are written with capital letters",
            ],
            "For a vowel the mouth stays open and nothing blocks the air.",
            "For a consonant the lips, teeth or tongue stop or squeeze the air.",
        ),
        short(
            0.55,
            "How many vowel sounds does British English (RP) have? Give a number.",
            "20",
            "There are 12 pure vowels (monophthongs).",
            "There are 8 diphthongs.",
            "12 + 8 = 20.",
        ),
        short(
            0.55,
            "How many consonant sounds does British English (RP) have? Give a number.",
            "24",
            "Count the consonant symbols: p b t d k g f v θ ð s z ʃ ʒ h tʃ dʒ m n ŋ l r j w.",
            "There are 24.",
        ),
        short(
            0.6,
            "How many long pure vowels does English have? Give a number.",
            "5",
            "The long vowels carry the length mark ː.",
            "They are /iː/, /ɑː/, /ɔː/, /uː/ and /ɜː/: five.",
        ),
        short(
            0.6,
            "How many short pure vowels does English have? Give a number.",
            "7",
            "The short vowels are /ɪ/, /e/, /æ/, /ɒ/, /ʊ/, /ʌ/ and /ə/.",
            "That is seven.",
        ),
        mc(
            0.65,
            "What does the mark ː in /iː/ show?",
            "That the vowel is long",
            [
                "That the vowel is stressed",
                "That the sound is voiceless",
                "That two vowels join",
            ],
            "ː is the length mark.",
            "/iː/ in 'seat' is held longer than /ɪ/ in 'sit'.",
        ),
        mc(
            0.7,
            "Which consonant is made in the throat with no other organ blocking the air?",
            "/h/",
            ["/k/", "/g/", "/ŋ/"],
            "For /h/ air passes through the open vocal cords.",
            "Nothing else in the mouth blocks it.",
        ),
        tf(
            0.3,
            "True or false: the teeth move when we make speech sounds.",
            False,
            "The teeth are fixed organs of speech.",
            "The tongue and lips move against them.",
        ),
        tf(
            0.35,
            "True or false: /z/ is a voiced sound.",
            True,
            "Say 'zzz' with a hand on your throat.",
            "You feel the vocal cords vibrate, so it is voiced.",
        ),
        tf(
            0.4,
            "True or false: /s/ is a voiced sound.",
            False,
            "Say 'sss' with a hand on your throat.",
            "Nothing vibrates, so /s/ is voiceless.",
        ),
    ]
    pairs = [
        ("/p/", "/b/"),
        ("/t/", "/d/"),
        ("/k/", "/g/"),
        ("/f/", "/v/"),
        ("/s/", "/z/"),
        ("/θ/", "/ð/"),
        ("/ʃ/", "/ʒ/"),
        ("/tʃ/", "/dʒ/"),
    ]
    for index, (unvoiced, voiced) in enumerate(pairs):
        others = [v for _, v in pairs if v != voiced][index % 4 : index % 4 + 3]
        items.append(
            mc(
                0.45 + 0.04 * index,
                f"{unvoiced} is voiceless. Which sound is made in the same place but with the voice on?",
                voiced,
                others,
                f"{unvoiced} and {voiced} are made with the organs in the same position.",
                f"{voiced} adds vibration of the vocal cords.",
                title="Voiced and voiceless pairs",
            )
        )
    return items


def front_vowels() -> list[Item]:
    items = _sound_items(["/iː/", "/ɪ/", "/e/", "/æ/"], "front")
    items += [
        mc(
            0.1,
            "Which pair shows a long vowel and its short partner?",
            "seat and sit",
            ["sat and set", "bed and bad", "pin and pen"],
            "'seat' has the long /iː/.",
            "'sit' has the short /ɪ/, the same vowel said shorter and looser.",
        ),
        tf(
            0.2,
            "True or false: 'ship' and 'sheep' have the same vowel sound.",
            False,
            "'ship' has short /ɪ/.",
            "'sheep' has long /iː/.",
        ),
        tf(
            0.25,
            "True or false: 'bed' and 'bread' have the same vowel sound.",
            True,
            "Both words have /e/.",
            "'bread' is spelt with 'ea' but still says /e/.",
        ),
    ]
    return items


def back_vowels() -> list[Item]:
    items = _sound_items(["/ɑː/", "/ɒ/", "/ɔː/", "/ʊ/", "/uː/"], "back")
    items += [
        tf(
            0.2,
            "True or false: 'pull' and 'pool' have the same vowel sound.",
            False,
            "'pull' has short /ʊ/.",
            "'pool' has long /uː/.",
        ),
        tf(
            0.3,
            "True or false: 'cot' and 'caught' have the same vowel sound.",
            False,
            "'cot' has short /ɒ/.",
            "'caught' has long /ɔː/.",
        ),
    ]
    return items


def central_vowels() -> list[Item]:
    items = _sound_items(["/ʌ/", "/ɜː/"], "central")
    weak = [
        ("about", "a", "the first"),
        ("ago", "a", "the first"),
        ("sofa", "a", "the last"),
        ("doctor", "or", "the last"),
        ("teacher", "er", "the last"),
        ("banana", "a", "the first"),
        ("today", "o", "the first"),
        ("mother", "er", "the last"),
        ("police", "o", "the first"),
        ("collect", "o", "the first"),
    ]
    for index, (word, letters, where) in enumerate(weak):
        items.append(
            mc(
                0.4 + 0.04 * index,
                f"In '{word}', what sound do the letters '{letters}' in {where} syllable make?",
                "/ə/",
                ["/æ/", "/ɒ/", "/ɜː/"] if letters != "er" else ["/ɜː/", "/e/", "/ɑː/"],
                f"That syllable of '{word}' is not stressed.",
                "Unstressed syllables in English often weaken to the schwa, /ə/.",
                title="The weak vowel /ə/",
            )
        )
    items += [
        mc(
            0.3,
            "What is the sound /ə/ called?",
            "Schwa",
            ["Diphthong", "Plosive", "Long vowel"],
            "/ə/ is the most common vowel in English.",
            "Its name is schwa.",
        ),
        tf(
            0.35,
            "True or false: /ə/ is only found in syllables that are not stressed.",
            True,
            "/ə/ is a weak vowel.",
            "It appears in unstressed syllables, like the 'a' in 'about'.",
        ),
        tf(
            0.2,
            "True or false: 'cut' and 'cart' have the same vowel sound.",
            False,
            "'cut' has short /ʌ/.",
            "'cart' has long /ɑː/.",
        ),
    ]
    return items


def diphthongs() -> list[Item]:
    items = _sound_items(DIPH, "diphthong", kind="vowel sound")
    items += [
        mc(
            0.1,
            "What is a diphthong?",
            "A vowel that glides from one vowel sound to another",
            ["Two consonants together", "A long pure vowel", "A silent letter"],
            "'di' means two.",
            "In a diphthong the tongue moves from one vowel position to another, as in 'boy'.",
        ),
        short(
            0.2,
            "How many diphthongs does British English (RP) have? Give a number.",
            "8",
            "They are /eɪ/, /aɪ/, /ɔɪ/, /əʊ/, /aʊ/, /ɪə/, /eə/ and /ʊə/.",
            "That is eight.",
        ),
        mc(
            0.5,
            "Which diphthongs are called closing diphthongs because they glide towards /ɪ/ or /ʊ/?",
            "/eɪ/, /aɪ/, /ɔɪ/, /əʊ/ and /aʊ/",
            ["/ɪə/, /eə/ and /ʊə/", "/iː/, /uː/ and /ɔː/", "/eɪ/, /ɪə/ and /ʊə/"],
            "Look at where each diphthong ends.",
            "/eɪ/, /aɪ/, /ɔɪ/ end in /ɪ/ and /əʊ/, /aʊ/ end in /ʊ/.",
        ),
        mc(
            0.55,
            "Which diphthongs are called centring diphthongs because they glide towards /ə/?",
            "/ɪə/, /eə/ and /ʊə/",
            ["/eɪ/, /aɪ/ and /ɔɪ/", "/əʊ/ and /aʊ/", "/aɪ/, /aʊ/ and /eə/"],
            "Look at where each diphthong ends.",
            "/ɪə/, /eə/ and /ʊə/ all end in /ə/, the central vowel.",
        ),
    ]
    return items


# ------------------------------------------------------------- consonants

PAIRS = {
    (
        "/p/",
        "/b/",
    ): "pin/bin pat/bat cap/cab pea/bee rope/robe pack/back pull/bull pie/buy",
    (
        "/t/",
        "/d/",
    ): "tie/die ten/den town/down tip/dip try/dry write/ride bat/bad cart/card",
    (
        "/k/",
        "/g/",
    ): "cot/got cap/gap coat/goat back/bag cold/gold lock/log class/glass curl/girl",
    (
        "/f/",
        "/v/",
    ): "fan/van fine/vine safe/save leaf/leave fail/veil few/view fast/vast feel/veal",
    (
        "/s/",
        "/z/",
    ): "sip/zip sue/zoo bus/buzz price/prize race/raise ice/eyes sink/zinc place/plays",
    (
        "/θ/",
        "/t/",
    ): "thin/tin three/tree thank/tank thick/tick thigh/tie bath/bat both/boat path/part",
    (
        "/ð/",
        "/d/",
    ): "they/day then/den those/doze there/dare though/dough breathe/breed",
    (
        "/ʃ/",
        "/tʃ/",
    ): "ship/chip share/chair wash/watch shoes/choose cash/catch sheep/cheap shop/chop wish/witch",
    (
        "/tʃ/",
        "/dʒ/",
    ): "chin/gin cheap/jeep rich/ridge choke/joke chain/Jane batch/badge cheer/jeer",
    (
        "/l/",
        "/r/",
    ): "light/right lane/rain glass/grass fly/fry long/wrong lice/rice play/pray lock/rock",
    (
        "/n/",
        "/ŋ/",
    ): "sin/sing thin/thing ban/bang win/wing ran/rang ton/tongue kin/king son/sung",
}
GROUPS = {
    "plosive": ["/p/", "/b/", "/t/", "/d/", "/k/", "/g/"],
    "fricative": ["/f/", "/v/", "/θ/", "/ð/", "/s/", "/z/", "/ʃ/", "/ʒ/", "/h/"],
    "affricate": ["/tʃ/", "/dʒ/"],
    "nasal": ["/m/", "/n/", "/ŋ/"],
}


def _pair_items(keys, seed: str, low: float) -> list[Item]:
    rng = random.Random(seed)
    items = []
    for a, b in keys:
        pairs = [p.split("/") for p in PAIRS[(a, b)].split()]
        for index, (wa, wb) in enumerate(pairs):
            others = [p for p in pairs if p != [wa, wb]]
            # ask for the word with sound b among words with sound a
            wrong = [o[0] for o in rng.sample(others, 3)]
            items.append(
                mc(
                    low + 0.04 * (index % 6),
                    f"Which word begins or ends with {b}, not {a}?"
                    if index % 2
                    else f"Which of these words has the sound {b}?",
                    wb,
                    wrong,
                    f"'{wb}' has {b}.",
                    f"The others have {a} in the same place, as in '{wa}'.",
                    title=f"{a} and {b}",
                )
            )
            if index < 3:
                items.append(
                    mc(
                        low + 0.25 + 0.04 * index,
                        f"'{wa}' and which word differ only in {a} and {b}?",
                        wb,
                        [o[1] for o in rng.sample(others, 3)],
                        f"'{wa}' has {a}.",
                        f"Change {a} to {b} and nothing else, and you get '{wb}'.",
                        title="Minimal pairs",
                    )
                )
    return items


def plosives() -> list[Item]:
    items = _pair_items(
        [("/p/", "/b/"), ("/t/", "/d/"), ("/k/", "/g/")], "plosives", 0.15
    )
    items += [
        mc(
            0.5,
            "What do /p/, /b/, /t/, /d/, /k/ and /g/ have in common?",
            "The air is stopped completely and then released",
            [
                "The air goes out through the nose",
                "The air is squeezed through a narrow gap for a long time",
                "The voice is always off",
            ],
            "These sounds are called plosives.",
            "The air is blocked, pressure builds, then it bursts out.",
        ),
        mc(
            0.55,
            "Which of these is a plosive?",
            "/g/",
            ["/s/", "/m/", "/l/"],
            "Plosives stop the air completely.",
            "Of these, only /g/ does.",
        ),
        mc(
            0.6,
            "In which word is the letter 'b' silent?",
            "lamb",
            ["table", "rubber", "bring"],
            "In 'lamb', 'mb' at the end is said /m/.",
            "The 'b' is not pronounced.",
        ),
        mc(
            0.65,
            "In which word is the letter 't' silent?",
            "castle",
            ["water", "tent", "after"],
            "'castle' is said /ˈkɑːsəl/.",
            "The 't' is not pronounced.",
        ),
        mc(
            0.7,
            "In which word is the letter 'k' silent?",
            "knife",
            ["kite", "bake", "basket"],
            "Initial 'kn' is said /n/.",
            "So the 'k' in 'knife' is silent.",
        ),
        mc(
            0.75,
            "The 'ed' in 'jumped' is pronounced...",
            "/t/",
            ["/d/", "/ɪd/", "/e/"],
            "After a voiceless sound like /p/, '-ed' is said /t/.",
            "'jumped' ends in /pt/.",
        ),
        mc(
            0.8,
            "The 'ed' in 'begged' is pronounced...",
            "/d/",
            ["/t/", "/ɪd/", "/e/"],
            "After a voiced sound like /g/, '-ed' is said /d/.",
            "'begged' ends in /gd/.",
        ),
        mc(
            0.85,
            "The 'ed' in 'wanted' is pronounced...",
            "/ɪd/",
            ["/t/", "/d/", "/e/"],
            "After /t/ or /d/, '-ed' adds a syllable /ɪd/.",
            "'wanted' is said /ˈwɒntɪd/.",
        ),
    ]
    return items


def fricatives() -> list[Item]:
    items = _pair_items(
        [
            ("/f/", "/v/"),
            ("/s/", "/z/"),
            ("/θ/", "/t/"),
            ("/ð/", "/d/"),
            ("/ʃ/", "/tʃ/"),
            ("/tʃ/", "/dʒ/"),
        ],
        "fricatives",
        0.15,
    )
    zh = [
        ("measure", "/ʒ/"),
        ("pleasure", "/ʒ/"),
        ("vision", "/ʒ/"),
        ("treasure", "/ʒ/"),
        ("usual", "/ʒ/"),
        ("television", "/ʒ/"),
    ]
    for index, (word, sound) in enumerate(zh):
        items.append(
            mc(
                0.55 + 0.04 * index,
                f"Which sound do the letters 's' in '{word}' make?",
                sound,
                ["/s/", "/z/", "/ʃ/"],
                f"In '{word}' the 's' is said with the lips rounded and the voice on.",
                "That is /ʒ/, the sound in the middle of 'measure'.",
                title="The sound /ʒ/",
            )
        )
    items += [
        mc(
            0.5,
            "What do /f/, /s/ and /ʃ/ have in common?",
            "The air is squeezed through a narrow gap",
            [
                "The air is stopped completely",
                "The air goes through the nose",
                "They are all voiced",
            ],
            "These sounds are fricatives.",
            "You can make them last: 'fff', 'sss', 'shhh'.",
        ),
        mc(
            0.6,
            "/tʃ/ as in 'church' starts like which sound and ends like which?",
            "Like /t/, then like /ʃ/",
            [
                "Like /s/, then like /t/",
                "Like /k/, then like /ʃ/",
                "Like /ʃ/, then like /t/",
            ],
            "/tʃ/ is an affricate: a stop that opens into a fricative.",
            "It begins as /t/ and releases as /ʃ/.",
        ),
        mc(
            0.65,
            "In which word is the 'h' silent?",
            "honest",
            ["house", "behind", "hotel"],
            "'honest' begins with the vowel /ɒ/.",
            "The 'h' is not said.",
        ),
        mc(
            0.7,
            "Which word begins with the sound /dʒ/?",
            "giant",
            ["girl", "game", "goat"],
            "'g' before 'i' or 'e' is often said /dʒ/.",
            "'giant' begins with /dʒ/; the others begin with /g/.",
        ),
    ]
    return items


def nasals_approximants() -> list[Item]:
    items = _pair_items([("/l/", "/r/"), ("/n/", "/ŋ/")], "nasals", 0.15)
    yw = [
        ("yes", "/j/"),
        ("year", "/j/"),
        ("use", "/j/"),
        ("young", "/j/"),
        ("wet", "/w/"),
        ("one", "/w/"),
        ("quick", "/w/"),
        ("why", "/w/"),
    ]
    for index, (word, sound) in enumerate(yw):
        other = "/w/" if sound == "/j/" else "/j/"
        items.append(
            mc(
                0.4 + 0.05 * (index % 4),
                f"Which sound does '{word}' have near its start?",
                sound,
                [other, "/v/", "/dʒ/"],
                f"Say '{word}' slowly.",
                f"It has {sound}"
                + (
                    ", though the spelling does not show it."
                    if word in ("use", "one", "quick")
                    else "."
                ),
                title="/j/ and /w/",
            )
        )
    items += [
        mc(
            0.3,
            "Which three sounds are nasal sounds?",
            "/m/, /n/ and /ŋ/",
            ["/l/, /r/ and /w/", "/p/, /b/ and /m/", "/n/, /l/ and /j/"],
            "For nasal sounds the soft palate lowers.",
            "Air goes out through the nose for /m/, /n/ and /ŋ/.",
        ),
        mc(
            0.45,
            "How is 'ng' at the end of 'sing' pronounced?",
            "/ŋ/",
            ["/n/ then /g/", "/n/", "/g/"],
            "In 'sing' the 'ng' is one sound.",
            "That sound is /ŋ/.",
        ),
        mc(
            0.6,
            "Which word has the sound /ŋ/ followed by /g/?",
            "finger",
            ["singer", "sing", "thing"],
            "In 'finger' you hear /ŋg/.",
            "In 'singer', 'sing' and 'thing' there is only /ŋ/.",
        ),
        mc(
            0.65,
            "Which sound is a lateral, with air passing along the sides of the tongue?",
            "/l/",
            ["/r/", "/n/", "/w/"],
            "Say 'lll' and breathe in.",
            "You feel the air at the sides of the tongue for /l/.",
        ),
    ]
    return items


CLUSTERS = [
    ("street", 3, "s t r"),
    ("spring", 3, "s p r"),
    ("splash", 3, "s p l"),
    ("scream", 3, "s k r"),
    ("squeeze", 3, "s k w"),
    ("strong", 3, "s t r"),
    ("blue", 2, "b l"),
    ("tree", 2, "t r"),
    ("sweet", 2, "s w"),
    ("school", 2, "s k"),
    ("three", 2, "θ r"),
    ("shrimp", 2, "ʃ r"),
    ("plant", 2, "p l"),
    ("grass", 2, "g r"),
    ("clock", 2, "k l"),
    ("fly", 2, "f l"),
    ("dream", 2, "d r"),
    ("snake", 2, "s n"),
]
FINAL = [
    ("asks", 3, "s k s"),
    ("texts", 4, "k s t s"),
    ("hand", 2, "n d"),
    ("desk", 2, "s k"),
    ("lamps", 3, "m p s"),
    ("first", 2, "s t"),
    ("helped", 3, "l p t"),
    ("months", 3, "n θ s"),
    ("sixth", 3, "k s θ"),
    ("milk", 2, "l k"),
    ("belts", 3, "l t s"),
    ("jumped", 3, "m p t"),
]


def clusters() -> list[Item]:
    items = []
    for index, (word, count, sounds) in enumerate(CLUSTERS):
        items.append(
            short(
                0.2 + 0.03 * (index % 10) if count == 2 else 0.4 + 0.04 * (index % 6),
                f"How many consonant sounds are in the cluster at the start of '{word}'? Give a number.",
                str(count),
                "Listen to the start of the word, before the first vowel.",
                f"The cluster is {sounds}: {count} sounds."
                + (
                    " Count sounds, not letters."
                    if word in ("school", "three", "shrimp", "squeeze")
                    else ""
                ),
                title="Counting a cluster",
            )
        )
    for index, (word, count, sounds) in enumerate(FINAL):
        items.append(
            short(
                0.5 + 0.04 * (index % 8),
                f"How many consonant sounds are in the cluster at the end of '{word}'? Give a number.",
                str(count),
                "Listen to the end of the word, after the last vowel.",
                f"The cluster is {sounds}: {count} sounds.",
                title="Clusters at the end",
            )
        )
    threes = [w for w, n, _ in CLUSTERS if n == 3]
    twos = [w for w, n, _ in CLUSTERS if n == 2]
    rng = random.Random("clusters")
    for index, word in enumerate(threes):
        items.append(
            mc(
                0.35 + 0.04 * index,
                "Which word begins with three consonant sounds?",
                word,
                rng.sample(twos, 3),
                f"'{word}' begins with three consonant sounds before its vowel.",
                "The others begin with two.",
                title="Three-sound clusters",
            )
        )
    items += [
        mc(
            0.1,
            "What is a consonant cluster?",
            "Two or more consonant sounds together with no vowel between them",
            ["A group of vowels", "A word with a silent letter", "A long vowel"],
            "'str' in 'street' is a cluster.",
            "There is no vowel between /s/, /t/ and /r/.",
        ),
        tf(
            0.25,
            "True or false: 'ship' begins with a consonant cluster.",
            False,
            "'sh' is two letters but one sound, /ʃ/.",
            "One sound is not a cluster.",
        ),
    ]
    return items


SYLLABLES = [
    ("pen", 1),
    ("book", 1),
    ("school", 1),
    ("teacher", 2),
    ("water", 2),
    ("market", 2),
    ("Lagos", 2),
    ("pencil", 2),
    ("banana", 3),
    ("potato", 3),
    ("umbrella", 3),
    ("elephant", 3),
    ("hospital", 3),
    ("beautiful", 3),
    ("everything", 3),
    ("animal", 3),
    ("Nigeria", 4),
    ("television", 4),
    ("mathematics", 4),
    ("information", 4),
    ("independence", 4),
    ("education", 4),
    ("calculator", 4),
    ("examination", 5),
    ("university", 5),
    ("refrigerator", 5),
    ("communication", 5),
    ("opportunity", 5),
    ("responsibility", 6),
]
SPLIT = {
    "teacher": "teach-er",
    "water": "wa-ter",
    "market": "mar-ket",
    "Lagos": "La-gos",
    "pencil": "pen-cil",
    "banana": "ba-na-na",
    "potato": "po-ta-to",
    "umbrella": "um-brel-la",
    "elephant": "el-e-phant",
    "hospital": "hos-pi-tal",
    "beautiful": "beau-ti-ful",
    "everything": "ev-ery-thing",
    "animal": "an-i-mal",
    "Nigeria": "Ni-ge-ri-a",
    "television": "tel-e-vi-sion",
    "mathematics": "math-e-mat-ics",
    "information": "in-for-ma-tion",
    "independence": "in-de-pen-dence",
    "education": "ed-u-ca-tion",
    "calculator": "cal-cu-la-tor",
    "examination": "ex-am-i-na-tion",
    "university": "u-ni-ver-si-ty",
    "refrigerator": "re-frig-er-a-tor",
    "communication": "com-mu-ni-ca-tion",
    "opportunity": "op-por-tu-ni-ty",
    "responsibility": "re-spon-si-bil-i-ty",
    "pen": "pen",
    "book": "book",
    "school": "school",
}


def syllables() -> list[Item]:
    items = []
    for index, (word, count) in enumerate(SYLLABLES):
        items.append(
            short(
                0.1 + 0.03 * index,
                f"How many syllables are in '{word}'? Give a number.",
                str(count),
                "Each syllable has one vowel sound. Clap as you say the word.",
                f"{SPLIT[word]}: {count} syllable{'s' if count > 1 else ''}.",
                title="Counting syllables",
            )
        )
    items += [
        mc(
            0.1,
            "What must every syllable contain?",
            "A vowel sound",
            ["A consonant cluster", "A silent letter", "At least three letters"],
            "A syllable is a beat of a word.",
            "Each beat is built around one vowel sound.",
        ),
        mc(
            0.5,
            "Which word has one syllable?",
            "strength",
            ["open", "idea", "even"],
            "'strength' has a single vowel sound, /e/.",
            "'o-pen', 'i-de-a' and 'e-ven' have more than one.",
        ),
    ]
    return items


STRESS1 = [
    "table",
    "teacher",
    "water",
    "mother",
    "doctor",
    "market",
    "pencil",
    "garden",
    "happy",
    "village",
    "picture",
    "window",
]
STRESS2 = [
    "begin",
    "forget",
    "relax",
    "enjoy",
    "decide",
    "allow",
    "believe",
    "explain",
    "arrive",
    "complete",
    "repeat",
    "prepare",
]
PAIRS_STRESS = [
    (
        "record",
        "REcord",
        "reCORD",
        "Ada broke the school record.",
        "We will record the song today.",
    ),
    (
        "present",
        "PREsent",
        "preSENT",
        "She gave me a present.",
        "The governor will present the prizes.",
    ),
    (
        "object",
        "OBject",
        "obJECT",
        "That object on the table is heavy.",
        "Did anyone object to the plan?",
    ),
    (
        "conduct",
        "CONduct",
        "conDUCT",
        "His conduct in class was good.",
        "Who will conduct the choir?",
    ),
    (
        "permit",
        "PERmit",
        "perMIT",
        "You need a permit to fish here.",
        "The rules do not permit phones in class.",
    ),
    (
        "export",
        "EXport",
        "exPORT",
        "Cocoa is an important export.",
        "Farmers export cocoa to Europe.",
    ),
    (
        "increase",
        "INcrease",
        "inCREASE",
        "There was an increase in the price of rice.",
        "Prices increase every year.",
    ),
    (
        "protest",
        "PROtest",
        "proTEST",
        "The protest ended at noon.",
        "The traders protest against the new tax.",
    ),
]
COMPOUNDS = [
    "blackboard",
    "classroom",
    "football",
    "bedroom",
    "handbag",
    "airport",
    "sunshine",
    "newspaper",
    "toothbrush",
    "birthday",
]
THREE = [
    ("banana", 2),
    ("potato", 2),
    ("computer", 2),
    ("umbrella", 2),
    ("important", 2),
    ("tomato", 2),
    ("beautiful", 1),
    ("hospital", 1),
    ("elephant", 1),
    ("animal", 1),
    ("cinema", 1),
    ("family", 1),
]


def stress() -> list[Item]:
    rng = random.Random("stress")
    items = []
    for index, word in enumerate(STRESS2):
        items.append(
            mc(
                0.2 + 0.03 * (index % 6),
                "Which word is stressed on the second syllable?",
                word,
                rng.sample(STRESS1, 3),
                f"'{word}' is said with the stress on its second syllable.",
                "The other words are stressed on the first syllable.",
                title="Two-syllable words",
            )
        )
    for index, word in enumerate(STRESS1[:8]):
        items.append(
            mc(
                0.25 + 0.03 * (index % 6),
                "Which word is stressed on the first syllable?",
                word,
                rng.sample(STRESS2, 3),
                f"'{word}' is stressed on its first syllable.",
                "The others are stressed on the second.",
                title="Two-syllable words",
            )
        )
    for index, (word, n_form, v_form, noun_s, verb_s) in enumerate(PAIRS_STRESS):
        for verb, sentence in ((False, noun_s), (True, verb_s)):
            items.append(
                short(
                    0.6 + 0.04 * (index % 5) + (0.05 if verb else 0),
                    f"In '{sentence}', is '{word}' stressed on the first or the second syllable? Answer first or second.",
                    "second" if verb else "first",
                    f"Here '{word}' is a {'verb' if verb else 'noun'}.",
                    "Many two-syllable words are stressed on the first syllable as nouns and on the second as verbs.",
                    f"So it is said {v_form if verb else n_form}.",
                    title="Nouns and verbs",
                )
            )
    for index, word in enumerate(COMPOUNDS):
        items.append(
            short(
                0.4 + 0.03 * (index % 8),
                f"Which part of the compound noun '{word}' takes the stress, the first or the second? Answer first or second.",
                "first",
                "Compound nouns are usually stressed on their first part.",
                f"So '{word}' is stressed on its first part.",
                title="Compound words",
            )
        )
    for index, (word, place) in enumerate(THREE):
        items.append(
            short(
                0.5 + 0.03 * (index % 10),
                f"Which syllable of '{word}' is stressed? Answer 1, 2 or 3.",
                str(place),
                f"Say '{word}' and listen for the strongest beat.",
                f"It falls on syllable {place}.",
                title="Three-syllable words",
            )
        )
    return items


GENERATORS = {
    "jss1_eng_speech_organs": bank(speech_organs, "Organs of speech"),
    "jss1_eng_front_vowels": bank(front_vowels, "Vowels /iː/, /ɪ/, /e/, /æ/"),
    "jss1_eng_back_vowels": bank(back_vowels, "Vowels /ɑː/, /ɒ/, /ɔː/, /ʊ/, /uː/"),
    "jss1_eng_central_vowels": bank(central_vowels, "Vowels /ʌ/, /ɜː/, /ə/"),
    "jss1_eng_diphthongs": bank(diphthongs, "Diphthongs"),
    "jss1_eng_plosives": bank(plosives, "Plosives"),
    "jss1_eng_fricatives": bank(fricatives, "Fricatives and affricates"),
    "jss1_eng_nasals_approximants": bank(
        nasals_approximants, "Nasals, /l/, /r/, /j/ and /w/"
    ),
    "jss1_eng_clusters": bank(clusters, "Consonant clusters"),
    "jss1_eng_syllables": bank(syllables, "Syllables"),
    "jss1_eng_stress": bank(stress, "Word stress"),
}
