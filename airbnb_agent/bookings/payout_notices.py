"""Airbnb sent notices, not settlement. No mail bodies or recipient data at rest."""
from datetime import date, datetime, timezone
from hashlib import sha256
import re

SUBJECT = re.compile(r"^(?:te enviamos un cobro|we sent you a payout|(?:your )?payout (?:(?:was|has been) )?sent)\b", re.I)
MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
ENGLISH = "january february march april may june july august september october november december".split()
MONEY = r"\$((?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,9})\.[0-9]{2})"
DAY = r"([0-9]{1,2}/[0-9]{1,2}/[0-9]{4})"


def check(ok):
    if not ok:
        raise ValueError("Payout notice needs review")


def digest(value):
    return sha256(value.encode()).hexdigest()


def one(pattern, lines):
    matches = [m for line in lines if (m := re.fullmatch(pattern, line, re.I))]
    check(len(matches) == 1)
    return matches[0].groups()


def cents(amount):
    value = int(amount.replace(",", "").replace(".", ""))
    check(0 < value <= 99999999999)
    return value


def dates(lines, received, spanish):
    if spanish:
        d, m, end, month, year = one(
            r"Tu dinero se envió el (\d+) de (\w+) y debería llegarte a más tardar el *(\d+) de (\w+) de (\d{4})\.", lines)
        start_month, end_month = MONTHS.index(m.lower()) + 1, MONTHS.index(month.lower()) + 1
    else:
        m, d, month, end, year = one(
            r"Your money was sent on (\w+) (\d+) and should arrive by (\w+) (\d+), (\d{4})\.", lines)
        start_month, end_month = ENGLISH.index(m.lower()) + 1, ENGLISH.index(month.lower()) + 1
    due = date(int(year), end_month, int(end))
    sent = date(due.year - (start_month > end_month), start_month, int(d))
    check(0 <= (due - sent).days <= 31 and abs((datetime.fromtimestamp(received, timezone.utc).date() - sent).days) <= 2)
    return sent.isoformat(), due.isoformat()


def parse(text, received):
    """Accept only balanced, explicitly USD accommodation breakdowns."""
    check(0 < len(text) <= 500000)
    clean = re.sub(r"[\u200b\u200e\u200f\u2066-\u2069]", "", text)
    lines = [" ".join(s.split()) for s in clean.splitlines() if s.strip()]
    spanish = "ID de cobro" in lines
    label = "ID de cobro" if spanish else "Payout ID"
    check(lines.count(label) == 1)
    ref = lines[lines.index(label) + 1]
    check(re.fullmatch(r"[A-Za-z]-[a-zA-Z0-9]{8,48}", ref))
    sent, due = dates(lines, received, spanish)
    (total,) = one(r"(?:Total pagado|Total paid|Total payout): " + MONEY + " USD", lines)
    amount = cents(total)
    if spanish:
        (headline,) = one(r"Hoy tramitamos el pago de USD ?" + MONEY, lines)
        check(cents(headline) == amount)
    parts = []
    for i, line in enumerate(lines):
        match = re.fullmatch(r"(?:Alojamiento|Accommodation|Reservation) • " + DAY + " - " + DAY, line)
        if not match:
            continue
        check(i > 0)
        unit = re.search(r"\(([0-9]{1,22})\)$", lines[i+1])
        price = re.search(r"(?:^|[^():\-] )" + MONEY + " USD$", lines[i-1])
        code = lines[i+2]
        check(unit and price and re.fullmatch(r"HM[A-Z0-9]{8}", code))
        a, b = [datetime.strptime(s, "%d/%m/%Y" if spanish else "%m/%d/%Y").date() for s in match.groups()]
        check(a < b)
        parts.append(dict(key="host-" + digest(code), span=[unit[1], a.isoformat(), b.isoformat()],
                          cents=cents(price[1])))
    check(len(set(p["key"] for p in parts)) == len(parts) > 0 and sum(p["cents"] for p in parts) == amount)
    check(sum(bool(re.search(r"\$[\d,.]+ USD$", s)) for s in lines) == len(parts)+1)
    return digest(ref), dict(sent=sent, expected=due, usd_cents=amount, parts=sorted(parts, key=lambda p: p["key"]))


def ingest(records, reference, text, received):
    try:
        key, transfer = parse(text, received)
    except (IndexError, ValueError, OverflowError):
        records.setdefault("review-" + reference, {"review": True})
        return
    prior = records.setdefault(key, transfer)
    if prior != transfer:
        prior["review"] = True


def matches(record, stays, held):
    return not record.get("review") and all(
        p["key"] not in held and stays.get(tuple(p["span"])) == p["key"] for p in record["parts"]
    )
