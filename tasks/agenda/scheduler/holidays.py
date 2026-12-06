"""French public holidays and closed days. See README.md."""
from datetime import date


def easter_sunday(year: int) -> date:
    raise NotImplementedError


def public_holidays(year: int) -> set[date]:
    raise NotImplementedError


def closed_days(year: int) -> set[date]:
    raise NotImplementedError
