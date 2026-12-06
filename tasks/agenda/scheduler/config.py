"""Business configuration for Atelier Roux. See README.md (the specification)."""
from datetime import time

TIMEZONE = "Europe/Paris"
WORKSHOP_ZONE = "C"
SLOT_STEP_MINUTES = 15

# date.weekday() -> list of (start, end) working blocks in local time
WORKING_BLOCKS = {
    0: [(time(8, 0), time(12, 0)), (time(13, 30), time(18, 0))],
    1: [(time(8, 0), time(12, 0)), (time(13, 30), time(18, 0))],
    2: [(time(8, 0), time(12, 0)), (time(13, 30), time(18, 0))],
    3: [(time(8, 0), time(12, 0)), (time(13, 30), time(18, 0))],
    4: [(time(8, 0), time(12, 0)), (time(13, 30), time(17, 0))],
    5: [(time(9, 0), time(12, 0))],
    6: [],
}

JOB_DURATIONS = {"quote": 60, "repair": 120, "install": 240}
SATURDAY_JOBS = {"quote"}
MAX_APPOINTMENTS_PER_DAY = 3
MAX_INSTALLS_PER_DAY = 1

ZONES = ("C", "N", "S", "E")
TRAVEL_MINUTES = {
    ("C", "C"): 0, ("C", "N"): 20, ("C", "S"): 25, ("C", "E"): 30,
    ("N", "C"): 20, ("N", "N"): 0, ("N", "S"): 40, ("N", "E"): 35,
    ("S", "C"): 25, ("S", "N"): 40, ("S", "S"): 0, ("S", "E"): 30,
    ("E", "C"): 30, ("E", "N"): 53, ("E", "S"): 30, ("E", "E"): 0,
}


def travel_minutes(origin: str, destination: str) -> int:
    return TRAVEL_MINUTES[(origin, destination)]
