from datetime import date, timedelta


def easter_sunday(year: int) -> date:
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def public_holidays(year: int) -> set[date]:
    e = easter_sunday(year)
    return {
        date(year, 1, 1), e + timedelta(days=1), date(year, 5, 1), date(year, 5, 8),
        e + timedelta(days=39), e + timedelta(days=50), date(year, 7, 14), date(year, 8, 15),
        date(year, 11, 1), date(year, 11, 11), date(year, 12, 25),
    }


def closed_days(year: int) -> set[date]:
    out = set()
    for y in (year - 1, year, year + 1):
        for h in public_holidays(y):
            out.add(h)
            if h.weekday() == 1:
                out.add(h - timedelta(days=1))
            elif h.weekday() == 3:
                out.add(h + timedelta(days=1))
    return {d for d in out if d.year == year} if False else {d for d in out if d.year == year and d in public_holidays(year) or (d.year == year and d - timedelta(days=1) in public_holidays(year)) or (d.year == year and d + timedelta(days=1) in public_holidays(year))}
