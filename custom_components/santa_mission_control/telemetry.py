"""Deterministic story counters, not measurements or Google statistics."""

from math import sin

DURATION = 25 * 3600
LIQUIDS = frozenset({"milk", "beer", "wine", "port"})
TARGETS = {
    "homes": 91_826_428,
    "chimneys": 18_365_284,
    "pies": 3_443_491,
    "carrots": 173_880,
    "cookies": 918_264,
    "milk": 22_957,
    "beer": 9_183,
    "wine": 1_721,
    "port": 3_443,
    "laughs": 135_000,
    "distance": round(168_125 * 1.609344),  # Nominal tour in km, not route GPS.
}


def calculate(phase, real_seconds, speed):
    elapsed = max(0, min(DURATION - 1, int(real_seconds * speed)))
    if phase == "pre_flight":
        elapsed = 0
    if phase == "landed":
        elapsed = DURATION
    flying = phase == "flying"
    counters = {
        key: round(total * elapsed / DURATION, 1)
        if key in LIQUIDS
        else total * elapsed // DURATION
        for key, total in TARGETS.items()
    }
    return counters | {
        "elapsed": elapsed,
        "progress": (1000 * elapsed // DURATION) / 10,
        "weight": 350000 - 330000 * elapsed // DURATION,
        "speed": round(10800 + 350 * sin(elapsed / 90)) if flying else 0,
        "altitude": round(18300 + 150 * sin(elapsed / 120)) if flying else 0,
    }
