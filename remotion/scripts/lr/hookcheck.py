"""Score hook sentences (the first spoken sentence of a Lebensrechnung video). 100 points at most, 70 to pass.

    python3 -I scripts/lr/hookcheck.py "Rechne mal: 81 Tage deines Lebens putzt du Zähne." "..." "..."

What scores (after the hook rules of December 2026, see lebensrechnung/SKRIPTE.md):
  25  at most 9 words (10 words: 10)
  20  speaks to the viewer: du/dein/dich/dir, or opens with a command (Rechne, Schätz, Zähl ...)
  20  a number, number word or time word (81, drei, pro Tag, im Jahr ...)
  15  a stake: something is lost, wrong or costs (weg, verlierst, kostet, falsch, nur, schon ...)
  10  the number or the "du" comes within the first 4 words
  10  short to say: at most 44 characters (about 2.8 seconds)
Openings that lose viewers ("Warum", "Was ist", "Wusstest du", "Weißt du", "Stell dir vor") cost 40 and fail the hook;
"Wie viel / Wie oft" costs 15 (a question the viewer can scroll past).
"""
import re
import sys

PASS = 70
YOU = {"du", "dein", "deine", "deinen", "deinem", "deiner", "deines", "dich", "dir"}
COMMANDS = {"rechne", "schätz", "schätze", "zähl", "zähle", "stell", "schau", "wette", "hör", "mach", "kauf", "lies",
            "probier", "sag", "nimm", "leg", "rate", "denk", "vergiss", "merk", "guck", "überleg", "tipp", "rat"}
NUMBER_WORDS = {"null", "eins", "ein", "eine", "einen", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht",
                "neun", "zehn", "elf", "zwölf", "zwanzig", "dreißig", "vierzig", "fünfzig", "hundert", "tausend",
                "million", "millionen", "milliarde", "hälfte", "drittel", "viertel", "doppelt", "jeden", "jede", "jedes"}
TIME_WORDS = ("heute", "tag", "woche", "jahr", "monat", "uhr", "pro tag", "am tag", "im jahr", "pro jahr", "pro woche", "im monat", "jahre", "jahren", "tage",
              "tagen", "stunden", "minuten", "sekunden", "wochen", "monate", "leben", "lebens")
STAKES = ("nur", "weg", "falsch", "kostet", "kosten", "verlierst", "verliert", "verschenkst", "verschwendest", "schon",
          "sonst", "mehr als", "fehlt", "fehlen", "zu viel", "zahlst", "bezahlst", "gibst", "verpasst", "nie", "niemand",
          "alle", "eigentlich", "wirklich", "geht drauf", "draufgeht", "gestohlen", "weniger")
BANNED = ("warum", "was ist", "wusstest du", "weißt du", "weisst du", "stell dir vor")
WEAK = ("wie viel", "wieviel", "wie oft")


def words(s):
    return re.findall(r"\d+(?:[:.,]\d+)*%?|[A-Za-zäöüÄÖÜß]+", s)


def score(hook):
    h = hook.strip()
    low = h.lower()
    ws = [w.lower() for w in words(h)]
    pts, why = 0, []
    if len(ws) <= 9:
        pts += 25
    elif len(ws) == 10:
        pts += 10
        why.append("10 words (9 or fewer scores 25)")
    else:
        why.append("%d words, at most 9" % len(ws))
    you_at = next((i for i, w in enumerate(ws) if w in YOU), None)
    cmd = bool(ws) and ws[0] in COMMANDS
    if you_at is not None or cmd:
        pts += 20
    else:
        why.append("does not speak to the viewer (du/dein or a command at the start)")
    num_at = next((i for i, w in enumerate(ws) if re.search(r"\d", w) or w in NUMBER_WORDS), None)
    has_time = any(re.search(r"\b%s\b" % re.escape(t), low) for t in TIME_WORDS)
    if num_at is not None or has_time:
        pts += 20
    else:
        why.append("no number or time word")
    if any(re.search(r"\b%s\b" % re.escape(s), low) for s in STAKES):
        pts += 15
    else:
        why.append("no stake (weg, verlierst, kostet, nur, schon ...)")
    first = min([i for i in (you_at, num_at, 0 if cmd else None) if i is not None], default=99)
    if first < 4:
        pts += 10
    else:
        why.append("number or 'du' comes late")
    if len(h) <= 44:
        pts += 10
    else:
        why.append("%d characters, at most 44 (about 2.8 s)" % len(h))
    banned = next((b for b in BANNED if low.startswith(b)), None)
    if banned:
        pts -= 40
        why.append("opens with %r (banned opening)" % banned)
    elif any(low.startswith(w) for w in WEAK):
        pts -= 15
        why.append("opens with a 'Wie viel/Wie oft' question")
    pts = max(0, min(100, pts))
    return pts, (pts >= PASS and not banned), why


def main():
    hooks = [a for a in sys.argv[1:] if not a.startswith("--")]
    rc = 0
    for h in hooks:
        pts, ok, why = score(h)
        print("HOOK %3d %s | %s%s" % (pts, "ok  " if ok else "FAIL", h, ("  (" + "; ".join(why) + ")") if why else ""))
        rc = rc or (0 if ok else 1)
    sys.exit(rc)


if __name__ == "__main__":
    main()
