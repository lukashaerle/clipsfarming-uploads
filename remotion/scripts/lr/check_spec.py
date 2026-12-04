"""Check a punch-style script before it is produced.

    python3 -I scripts/lr/check_spec.py videos/<id>/spec.json [more specs ...]

Prints "SPEC ok" or every problem; exit 1 if a spec has problems. It checks what the safe-zone check cannot see:
the length of the narration, statements that do not carry the words of their sentence (then the type cannot follow
the voice), a missing loop line at the end, numbers the voice would read as ordinals, headlines this style does not show.
Specs of other styles pass without checks.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hookcheck  # noqa: E402

MIN_CHARS, MAX_CHARS = 430, 520
MIN_SCENES, MAX_SCENES = 11, 14
# story style: a little longer, and scenes of one room flow into each other, so there may be more of them
STORY = dict(min_chars=480, max_chars=640, min_scenes=11, max_scenes=18)


def words_of(lines):
    return [w.replace("*", "") for line in lines for w in line.split()]


def check(path):
    spec = json.load(open(path, encoding="utf-8"))
    if spec.get("style") not in ("punch", "story"):
        return ["style is %r, not 'punch' or 'story' (every new script uses one of them)" % spec.get("style")] if "--strict" in sys.argv else []
    story = spec.get("style") == "story"
    sc = spec["scenes"]
    bad = []
    chars = sum(len(s["vo"]) for s in sc)
    lo, hi = (STORY["min_chars"], STORY["max_chars"]) if story else (MIN_CHARS, MAX_CHARS)
    if not lo <= chars <= hi:
        bad.append("narration has %d characters, must be %d-%d" % (chars, lo, hi))
    lo, hi = (STORY["min_scenes"], STORY["max_scenes"]) if story else (MIN_SCENES, MAX_SCENES)
    if not lo <= len(sc) <= hi:
        bad.append("%d scenes, must be %d-%d" % (len(sc), lo, hi))
    inverts, holds, rise_bars = 0, 0.0, None
    for i, s in enumerate(sc, 1):
        g, vo = s["graphic"], s["vo"]
        if s.get("head"):
            bad.append("scene %d: 'head' must be \"\" (the punch style shows no headlines)" % i)
        if len(vo) > 62:
            bad.append("scene %d: the sentence has %d characters, keep it under about 50" % (i, len(vo)))
        if re.search(r"\d\.(\s|$)", vo):
            bad.append("scene %d: a number directly before a full stop (%r) is read as an ordinal; add the unit" % (i, vo))
        holds += float(s.get("hold", 0) or 0)
        if g["kind"] == "statement":
            if words_of(g["lines"]) != vo.split():
                bad.append("scene %d: the statement lines must hold exactly the words of 'vo' (lines: %r | vo: %r)" % (i, " ".join(words_of(g["lines"])), vo))
            if not any("*" in line for line in g["lines"]):
                bad.append("scene %d: mark the key words of the statement with *...*" % i)
            for line in g["lines"]:
                n = len(line.replace("*", ""))
                if n > 20:
                    bad.append("scene %d: statement line %r has %d characters, at most 20 (it gets too small)" % (i, line, n))
            if len(g.get("chip", "")) > 28:
                bad.append("scene %d: the chip has %d characters, at most 28" % (i, len(g["chip"])))
            inverts += 1 if g.get("invert") else 0
        if g["kind"] == "room":
            if "time" in g and not re.fullmatch(r"\d{1,2}:\d{2}", g["time"]):
                bad.append("scene %d: room time must look like 08:10" % i)
            if len(g.get("chip", "")) > 36:
                bad.append("scene %d: the chip has %d characters, at most 36" % (i, len(g["chip"])))
            if len(s.get("calc", "")) > 34:
                bad.append("scene %d: the calc line has %d characters, at most 34" % (i, len(s["calc"])))
        if g["kind"] == "rise":
            if rise_bars is not None and g["bars"] != rise_bars:
                bad.append("scene %d: every 'rise' scene must carry the same 'bars'" % i)
            rise_bars = g["bars"]
            if not 1 <= g["show"] <= len(g["bars"]):
                bad.append("scene %d: 'show' must be between 1 and %d" % (i, len(g["bars"])))
            for b in g["bars"]:
                if len(b["label"]) > 11:
                    bad.append("scene %d: bar label %r has more than 11 characters" % (i, b["label"]))
    v2 = (spec.get("regeln") or 1) >= 2
    if v2:
        bad += check_v2(path, spec)
    elif sc[0]["graphic"]["kind"] not in (("statement", "room") if story else ("statement",)):
        bad.append("scene 1 must be a statement (the hook; its first frame is the cover)")
    last = sc[-1]
    if last["graphic"]["kind"] != "statement" or not last["vo"].rstrip().endswith(":") or len(last["vo"]) > 30:
        bad.append("the last scene must be a short statement that ends with ':' and leads into the first sentence (the loop), e.g. 'Und denk dran:'")
    if not any(s["graphic"].get("chip") for s in sc[-3:] if s["graphic"]["kind"] in ("statement", "room")):
        bad.append("the closing call to action (one of the last scenes) needs a statement with a 'chip' (a question for the comments)")
    if inverts > 1:
        bad.append("%d inverted statements, at most one per video" % inverts)
    if holds > 1.0:
        bad.append("'hold' adds up to %.2f s, at most 1.0 s per video" % holds)
    return bad


SERIES = {"Hochgerechnet", "Schätz mal", "Preis in Stunden"}
OBJECTS = {"flip", "tally", "counter", "rise", "grid", "clock", "countdown", "bars", "blocks", "ring", "compare"}
SELF_KEYS = ("hook", "rechnung", "bild", "bitte", "schluss", "neu", "klar", "teilen")
SELF_MIN = 32   # of 40 (8 points, 1-5 each)


def check_v2(path, spec):
    """the rules of December 2026 (lebensrechnung/SKRIPTE.md, section "Regeln v2")"""
    sc, bad = spec["scenes"], []
    # series and episode
    se = spec.get("serie") or {}
    if se.get("name") not in SERIES:
        bad.append("'serie.name' must be one of %s" % ", ".join(sorted(SERIES)))
    if not isinstance(se.get("folge"), int) or se.get("folge", 0) < 1:
        bad.append("'serie.folge' must be the episode number (1, 2, ...)")
    else:
        for other in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))), "*", "spec.json")):
            if os.path.abspath(other) == os.path.abspath(path) or os.path.basename(os.path.dirname(other)).startswith("test-"):
                continue   # test specs (videos/test-*) are never posted and do not take an episode number
            try:
                o = json.load(open(other, encoding="utf-8")).get("serie") or {}
            except Exception:
                continue
            if o.get("name") == se.get("name") and o.get("folge") == se.get("folge"):
                bad.append("episode %s #%d is already taken by %s" % (se["name"], se["folge"], os.path.basename(os.path.dirname(other))))
    # hooks: three variants, scored; the spoken first sentence is the best one and passes
    hooks = spec.get("hooks") or []
    if len(hooks) != 3:
        bad.append("'hooks' must hold 3 variants of the first sentence (written before choosing)")
    first = sc[0]["vo"].strip()
    p0, ok0, why0 = hookcheck.score(first)
    if not ok0:
        bad.append("hook %r scores %d, needs %d (%s)" % (first, p0, hookcheck.PASS, "; ".join(why0)))
    if hooks and first not in [h.strip() for h in hooks]:
        bad.append("the first sentence must be one of the 'hooks' variants")
    if hooks and max(hookcheck.score(h)[0] for h in hooks) > p0:
        bad.append("another variant in 'hooks' scores higher than the spoken one; use the best")
    # the first picture: a statement, or an object with the hook as big text (cover = object plus number)
    k0 = sc[0]["graphic"]["kind"]
    if k0 != "statement":
        if k0 not in OBJECTS:
            bad.append("scene 1 must be a statement or an object (flip, tally, counter ...)")
        if not spec.get("hookText"):
            bad.append("scene 1 shows an object: 'hookText' (the hook as 1-2 short lines on the cover) is required")
    ht = spec.get("hookText") or []
    if len(ht) > 2 or sum(len(l.replace("*", "").split()) for l in ht) > 6:
        bad.append("'hookText' has at most 2 lines and 6 words")
    # the calculation builds up in the picture
    n_obj = sum(1 for s in sc if s["graphic"]["kind"] in OBJECTS or s.get("stamp"))
    if n_obj < 3:
        bad.append("only %d scenes show the calculation as an object (flip, tally, counter, stamp ...), at least 3" % n_obj)
    for i, s in enumerate(sc, 1):
        if len(s.get("stamp", "")) > 12:
            bad.append("scene %d: the stamp has %d characters, at most 12" % (i, len(s["stamp"])))
        g = s["graphic"]
        if g["kind"] in ("flip", "tally") and len(g.get("unit", "")) > 18:
            bad.append("scene %d: the unit has more than 18 characters" % i)
    drops = [i for i, s in enumerate(sc, 1) if s.get("drop")]
    if len(drops) != 1:
        bad.append("exactly one scene carries 'drop' (the reveal after a second of silence); found %d" % len(drops))
    elif drops[0] < 3 or drops[0] > len(sc) - 1:
        bad.append("the 'drop' belongs to the reveal in the middle or late part, not scene %d" % drops[0])
    # exactly one ask: one chip on the closing statements
    chips = [i for i, s in enumerate(sc, 1) if s["graphic"].get("chip") and s["graphic"]["kind"] == "statement"]
    if len(chips) > 1:
        bad.append("%d statements carry a chip; one ask per video (scenes %s)" % (len(chips), chips))
    # self-assessment of the script, done before the voice
    b = spec.get("bewertung") or {}
    miss = [k for k in SELF_KEYS if not isinstance(b.get(k), (int, float))]
    if miss:
        bad.append("'bewertung' is missing %s (1-5 each, see SKRIPTE.md)" % ", ".join(miss))
    elif sum(b[k] for k in SELF_KEYS) < SELF_MIN or min(b[k] for k in SELF_KEYS) < 3:
        bad.append("self-assessment %d/40 (lowest %d): rewrite until at least %d and no point under 3"
                   % (sum(b[k] for k in SELF_KEYS), min(b[k] for k in SELF_KEYS), SELF_MIN))
    return bad


def main():
    rc = 0
    for path in [a for a in sys.argv[1:] if not a.startswith("--")]:
        bad = check(path)
        print("SPEC %s | %s" % (path, "ok" if not bad else "%d problem(s)" % len(bad)))
        for b in bad:
            print("  - " + b)
        rc = rc or (1 if bad else 0)
    sys.exit(rc)


if __name__ == "__main__":
    main()
