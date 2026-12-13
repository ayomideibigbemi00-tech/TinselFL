"""Write the demo video's background tune as a WAV file.

    python tools/demo-video/music.py <out.wav> <seconds>

The tune is made here from plain sine waves, so it is Tinsel's own: no
recording, sample or licence is involved. It is a slow, calm loop in C major
(Cmaj7, Am7, Fmaj7, G) at 84 beats a minute: a soft pad and bass from the
start, and a quiet plucked arpeggio from the second time round. It fades in
and out. Standard library only, so it runs anywhere the project does.
"""

import array
import math
import sys
import wave

RATE = 22_050
BPM = 84
BEAT = 60 / BPM
BAR = 4 * BEAT

# Each chord lasts two bars: (bass note, pad notes), as MIDI note numbers.
CHORDS = [
    (36, (60, 64, 67, 71)),  # Cmaj7
    (45, (60, 64, 67, 69)),  # Am7
    (41, (60, 65, 69, 72)),  # Fmaj7
    (43, (62, 67, 71, 74)),  # G (add 9)
]
CHORD_LENGTH = 2 * BAR
LOOP = CHORD_LENGTH * len(CHORDS)


def frequency(note: int) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def add_tone(
    out: list[float],
    start: float,
    length: float,
    note: int,
    level: float,
    attack: float,
    release: float,
    harmonics: tuple[float, ...] = (1.0,),
    decay: float = 0.0,
) -> None:
    """Mix one note into ``out``: a few harmonics under a soft envelope."""

    first = int(start * RATE)
    count = int((length + release) * RATE)
    step = 2 * math.pi * frequency(note) / RATE

    for index in range(count):
        position = first + index

        if position >= len(out):
            break

        t = index / RATE

        if t < attack:
            envelope = t / attack
        elif t < length:
            envelope = 1.0
        else:
            envelope = max(0.0, 1 - (t - length) / release)

        if decay:
            envelope *= math.exp(-t * decay)

        phase = step * index
        sample = sum(
            weight * math.sin(phase * (number + 1))
            for number, weight in enumerate(harmonics)
        )
        out[position] += level * envelope * sample


def compose(seconds: float) -> list[float]:
    out = [0.0] * int(seconds * RATE)
    start = 0.0
    loop_number = 0

    while start < seconds:
        for chord_number, (bass, pad) in enumerate(CHORDS):
            at = start + chord_number * CHORD_LENGTH

            if at >= seconds:
                break

            for note in pad:
                add_tone(out, at, CHORD_LENGTH, note, 0.05, 1.2, 1.5, (1.0, 0.25))

            for beat in (0, 2, 4, 6):
                add_tone(
                    out,
                    at + beat * BEAT,
                    2 * BEAT,
                    bass,
                    0.12,
                    0.02,
                    0.4,
                    (1.0, 0.3),
                    decay=0.9,
                )

            if loop_number >= 1:
                arpeggio = [*pad, pad[2] + 12, *reversed(pad[1:])]

                for eighth in range(16):
                    note = arpeggio[eighth % len(arpeggio)] + 12
                    add_tone(
                        out,
                        at + eighth * BEAT / 2,
                        BEAT / 2,
                        note,
                        0.035,
                        0.005,
                        0.6,
                        (1.0, 0.35, 0.12),
                        decay=3.5,
                    )

        start += LOOP
        loop_number += 1

    echo(out, 0.36, 0.28)
    fade(out, 2.0, 3.5)
    normalise(out, 0.5)
    return out


def echo(out: list[float], delay: float, gain: float) -> None:
    shift = int(delay * RATE)

    for index in range(len(out) - 1, shift - 1, -1):
        out[index] += gain * out[index - shift]


def fade(out: list[float], fade_in: float, fade_out: float) -> None:
    for index in range(min(len(out), int(fade_in * RATE))):
        out[index] *= index / (fade_in * RATE)

    tail = int(fade_out * RATE)

    for offset in range(min(len(out), tail)):
        out[-1 - offset] *= offset / tail


def normalise(out: list[float], peak: float) -> None:
    loudest = max(abs(sample) for sample in out) or 1.0

    for index, sample in enumerate(out):
        out[index] = sample * peak / loudest


def write(path: str, samples: list[float]) -> None:
    pcm = array.array("h", (int(sample * 32767) for sample in samples))

    with wave.open(path, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(pcm.tobytes())


if __name__ == "__main__":
    write(sys.argv[1], compose(float(sys.argv[2])))
