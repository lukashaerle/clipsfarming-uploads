"""Turn one narration take into the finished sound of a Lebensrechnung video, and work out its timing.

    python -I build_audio.py <spec.json> <take.mp3> <out_dir> [--words words.json] [--public public/lr]

1. Find every scene's sentences in the take: word times from --words (ElevenLabs Scribe, in the cloud) or from
   a local Whisper run, matched to the script.
2. Cut the scenes only where the take is truly silent (the cutting of scripts/motiv/vo_mix.py) and lay them one
   after another with a natural pause; the scenes of the video follow the voice, not a fixed grid.
3. Music: the ambient bed stretched to the length. Sound effects: chosen from the graphic of every scene.
4. Mix (voice about 14 dB over the music), write <public>/<id>.mp3 and the timeline the video reads.
Also writes the files scripts/voicetest/listen.py needs: <out>/mix.json, <out>/voice.wav, <out>/align.json.
"""
import difflib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for sub in ("motiv", "voicetest", "music"):
    sys.path.insert(0, os.path.join(HERE, "..", sub))

import numpy as np  # noqa: E402

import darkbeat  # noqa: E402
import tighten  # noqa: E402
import vo_mix as vm  # noqa: E402
import voice_profile as vp  # noqa: E402
import vtlib  # noqa: E402

SR = vm.SR
LEAD_IN = 0.55       # first word after the video starts
GAP_MAX = 0.60       # longest pause between two scenes
GAP_MIN = 0.35       # shortest pause between two scenes
SCENE_EARLY = 0.25   # a scene's picture starts this long before its first word
TAIL = 1.7           # picture after the last word
MUSIC_BED, MUSIC_DUCK, MUSIC_OPEN = 0.52, 0.42, 0.80

# How a style changes the sound. 'action' (spec["style"]): the voice a little faster (pitch kept), short pauses,
# every cut on the eighth-note grid of the beat (120 BPM), a driving beat instead of the ambient bed, louder effects.
STYLES = {
    None: dict(lead_in=LEAD_IN, gap_min=GAP_MIN, gap_max=GAP_MAX, early=SCENE_EARLY, tail=TAIL, tempo=1.0, grid=0.0, music="ambient"),
    "action": dict(lead_in=0.15, gap_min=0.10, gap_max=0.22, early=0.06, tail=1.1, tempo=1.10, grid=0.25, music="beat"),
    # 'punch': the action sound, but the video loops: no fade at the end, the length is a whole number of bars (2 s), so
    # the beat runs on when the app starts the video again; a scene may ask for a breath after it ("hold" in the spec);
    # the sounds follow the key word of every scene instead of a fixed time after the cut (cues_punch)
    "punch": dict(lead_in=0.15, gap_min=0.10, gap_max=0.22, early=0.06, tail=0.30, tempo=1.10, grid=0.25, music="beat", loop=2.0),
    # 'story': the punch sound for videos told as a story: `room` scenes flow into each other, so a cut is only heard
    # where the picture really cuts, and what happens in the room (clock, phone, number) gets its own sound
    "story": dict(lead_in=0.15, gap_min=0.12, gap_max=0.26, early=0.06, tail=0.30, tempo=1.10, grid=0.25, music="beat", loop=2.0),
}


def norm(w):
    w = w.lower().replace("%", "prozent")
    w = re.sub(r"\d+", lambda m: vp.zahl(int(m.group(0))), w)
    return re.sub(r"[^a-zäöüß]", "", w)


def whisper_words(path):
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=False)
    segs, _ = model.transcribe(path, language="de", beam_size=5, word_timestamps=True)
    return [{"w": w.word.strip(), "s": float(w.start), "e": float(w.end)} for s in segs for w in (s.words or [])]


def align(spec, words):
    """Every scene gets start, end and its words in the take."""
    heard = [norm(w["w"]) for w in words]
    toks, owner, raw = [], [], []
    for i, sc in enumerate(spec["scenes"]):
        for tok in sc["vo"].split():
            n = norm(tok)
            if n:
                toks.append(n)
                owner.append(i)
                raw.append(tok)
    sm = difflib.SequenceMatcher(None, toks, heard, autojunk=False)
    pos = [None] * len(toks)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                pos[i1 + k] = j1 + k
        elif tag == "replace":
            for k in range(i2 - i1):
                pos[i1 + k] = min(j2 - 1, j1 + int(k * (j2 - j1) / max(1, i2 - i1)))
    last = 0
    for k in range(len(pos)):
        if pos[k] is None:
            pos[k] = last
        last = pos[k]
    out = []
    for i, sc in enumerate(spec["scenes"]):
        ks = [k for k in range(len(owner)) if owner[k] == i]
        idx = [pos[k] for k in ks]
        a, b = min(idx), max(idx)
        out.append({"id": "s%02d" % (i + 1), "vo": sc["vo"], "start": words[a]["s"], "end": words[b]["e"],
                    "heard": " ".join(w["w"] for w in words[a:b + 1]), "words": words[a:b + 1],
                    "tok": [{"t": raw[k], "s": words[pos[k]]["s"], "e": words[pos[k]]["e"]} for k in ks]})
    # quality: compare the letters, not the word boundaries (Whisper writes "37-fachen" as two words, "1 %" as "1 Prozent" ...)
    a, b = "".join(toks), "".join(heard)
    return out, difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def cues_for(spec):
    """Sound effects that fit each graphic (times in seconds after the scene starts)."""
    cues = {}
    for i, sc in enumerate(spec["scenes"]):
        g, ev = sc["graphic"], []
        k = g["kind"]
        if k == "statement":
            ev.append({"k": "impulse", "at": 0.25, "v": 1.1 if i in (0, len(spec["scenes"]) - 1) else 0.8})
        elif k == "counter":
            ev += [{"k": "bloom", "at": 0.25, "d": 1.2, "v": 0.7}, {"k": "impulse", "at": 1.65}]
            ev += [{"k": "click", "at": 1.3 + j * 0.45 + 0.2, "x": 540, "p": j} for j in range(len(g.get("chips", [])))]
        elif k == "bars":
            ev += [{"k": "click", "at": 0.3 + j * 0.35 + 0.2, "x": 300, "p": j} for j in range(len(g["bars"]))]
        elif k == "grid":
            ev += [{"k": "click", "v": 0.6, "roll": {"n": min(8, max(3, g["hi"])), "at": 0.55, "step": 0.18, "x": 300, "dx": 60}}]
        elif k == "ring":
            ev += [{"k": "bloom", "at": 0.35, "d": 1.5, "v": 0.7}, {"k": "impulse", "at": 2.0, "v": 0.8}]
        elif k == "clock":
            ev += [{"k": "tok", "at": 0.3 + j * 0.6, "x": 540, "p": j} for j in range(len(g["times"]))]
        elif k == "blocks":
            ev += [{"k": "click", "v": 0.7, "roll": {"n": min(g["n"], 8), "at": 0.3, "step": 0.15, "x": 200, "dx": 90}}]
        elif k == "timeline":
            ev += [{"k": "click", "at": 0.55 + j * 0.3, "x": 540, "p": j} for j in range(len(g["marks"]))]
        elif k == "compare":
            ev += [{"k": "tok", "at": 0.35, "x": 315}, {"k": "impulse", "at": 1.05, "v": 0.8}]
        elif k == "chips":
            ev += [{"k": "click", "at": 0.5 + j * 0.45, "x": 540, "p": j} for j in range(len(g["items"]))]
        elif k == "curve":
            ev += [{"k": "slide", "at": 0.3, "d": 2.2, "x": 150, "x2": 950, "v": 0.8}, {"k": "impulse", "at": 2.5, "v": 0.8}]
        cues["s%02d" % (i + 1)] = ev
    out = {"whoosh": {"default": 1.0}, "slots": cues}
    if spec.get("style") == "action":
        # the graphics build 1.5 times as fast there (src/lr/Video.tsx), so do their sounds, and all a bit louder
        for ev in cues.values():
            for e in ev:
                if "at" in e:
                    e["at"] = round(max(0.03, (e["at"] - 0.22) / 1.5), 3)
                if "d" in e:
                    e["d"] = round(e["d"] / 1.5, 3)
                if "roll" in e:
                    e["roll"]["at"] = round(max(0.03, (e["roll"]["at"] - 0.22) / 1.5), 3)
                    e["roll"]["step"] = round(e["roll"]["step"] / 1.5, 3)
                e["v"] = round(e.get("v", 1.0) * 1.3, 2)
        out["whoosh"]["default"] = 1.6
    return out


def to_key_time(u, kt):
    """when the progress smooth(seg(t, 0.1, max(0.55, kt))) of toKey in src/lr/scenes.tsx reaches u"""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        m = (lo + hi) / 2
        if m * m * m * (m * (m * 6 - 15) + 10) < u:
            lo = m
        else:
            hi = m
    return round(0.1 + (max(0.55, kt) - 0.1) * hi, 3)


def key_time(sc, tl):
    """When the picture of a scene punches in (the same rule as timesOf in src/lr/Punch.tsx), in seconds of the video."""
    tok, s, e = tl.get("tok") or [], tl["start"], tl["end"]
    k = None
    if sc.get("key"):
        k = next((w["s"] for w in tok if w["t"].lower().startswith(sc["key"].lower())), None)
    g = sc["graphic"]
    if k is None and g["kind"] == "statement":
        words, hi, first = [], False, None
        for line in g["lines"]:
            for raw in line.split():
                if raw.startswith("*"):
                    hi = True
                if hi and first is None:
                    first = len(words)
                words.append(raw)
                if raw.endswith("*") and len(raw) > 1:
                    hi = False
        if first is not None and len(words) == len(tok):
            k = tok[first]["s"]
    if k is None:
        d = [w for w in tok if re.search(r"\d", w["t"])]
        k = d[-1]["s"] if d else None
    if k is None:
        k = s + (e - s) * 0.45
    return min(max(k - 0.06, s + 0.2), max(s + 0.2, e - 0.35))   # a moment before the word: the hit must not cover its first sound


def cues_punch(spec, scenes):
    """Sounds of the punch style: a thump on every cut, the sound of the graphic on the key word, a riser and a boom
    for the big reveals (a statement's accent words, a bar that breaks its limit)."""
    cues = {}
    n = len(spec["scenes"])
    off, room, prev_kind = [], {}, None
    for i, (sc, tl) in enumerate(zip(spec["scenes"], scenes)):
        g, ev = sc["graphic"], []
        k = g["kind"]
        kt = round(key_time(sc, tl) - tl["start"], 3)
        # the cover object (scene 1 with hookText) stands finished from frame 0: no build-up sounds
        cover = i == 0 and bool(spec.get("hookText")) and sc["graphic"]["kind"] not in ("statement", "room")
        joined = k == "room" and prev_kind == "room"
        prev_kind = k
        if joined:
            off.append("s%02d" % (i + 1))      # one continuous take: no whoosh, no thump
        elif i > 0:
            ev.append({"k": "impulse", "at": 0.0, "v": 0.45})
        if k == "room":
            # when the time of day is spoken the clock hand starts (the first number of the sentence), as in Punch.tsx
            nums = [w for w in (tl.get("tok") or []) if re.search(r"\d", w["t"])]
            ct = round(max(0.05, nums[0]["s"] - 0.03 - tl["start"]), 3) if nums else kt
            first = i == 0
            if g.get("time") and g["time"] != room.get("time") and not first:
                ev.append({"k": "tok", "at": ct, "x": 800, "p": 0, "v": 1.0})
            marks = g.get("marks", room.get("marks", []))
            for j, m in enumerate([m for m in marks if m not in room.get("marks", [])][:6]):
                if not first:
                    ev.append({"k": "click", "at": round(ct + 0.14 + j * 0.09, 3), "x": 800, "p": j, "v": 0.9})
            if g.get("wedge") and not first:
                ev.append({"k": "impulse", "at": kt, "v": 0.7})
            num = g.get("num")
            if num and num != room.get("num") and not first:
                big = num["to"] >= 10000
                ev.append({"k": "bloom", "at": round(max(0.05, kt - 0.9), 3), "d": 0.8, "x": 300, "v": 0.9})
                if big:
                    ev.append({"k": "riser", "at": round(kt - 0.8, 3), "d": 0.8, "v": 1.0})
                ev.append({"k": "boom" if big else "impulse", "at": kt, "v": 0.85 if big else 0.9})
            ph, before = g.get("phone", room.get("phone", "dark")), room.get("phone", "dark")
            if ph == "lit" and (before != "lit" or first):
                ev.append({"k": "ping", "at": 0.15 if first else round(max(0.03, kt - 0.05), 3), "x": 690, "v": 1.0})
            if ph == "hand" and (before != "hand" or g.get("regrab")):
                ev.append({"k": "ping", "at": round(max(0.03, kt - 0.32), 3), "x": 690, "v": 0.9})
                ev.append({"k": "tok", "at": kt, "x": 600, "p": 2, "v": 0.9})
            if ph in ("down", "dark") and before == "hand":
                ev.append({"k": "tok", "at": kt, "x": 690, "p": -4, "v": 0.9})
            if ph == "screen":
                ev.append({"k": "click", "at": kt, "x": 690, "v": 1.0})
            if joined and g.get("cam", "wide") != room.get("cam", "wide"):
                ev.append({"k": "slide", "at": 0.0, "d": 0.7, "x": 300, "x2": 800, "v": 0.9})
            if g.get("light", room.get("light", 0.6)) > room.get("light", 0.6) + 0.1:
                ev.append({"k": "bloom", "at": 0.1, "d": 1.2, "x": 540, "v": 1.1})
            if g.get("chip"):
                ev.append({"k": "click", "at": round(kt + 0.3, 3), "x": 540, "v": 1.0})
            for f in ("time", "marks", "phone", "light"):
                if f in g:
                    room[f] = g[f]
            if "num" in g:
                room["num"] = g["num"]
            room["cam"] = g.get("cam", "wide")
        if k == "statement":
            big = i in (0, 1) or g.get("invert")
            if big and i > 0:
                ev.append({"k": "riser", "at": round(kt - 0.7, 3), "d": 0.7, "v": 1.0})
            ev.append({"k": "boom" if big and i > 0 else "impulse", "at": kt, "v": 0.85 if big else 0.75})
        elif k == "rise":
            last = g["bars"][min(len(g["bars"]), max(1, g["show"])) - 1]
            broke = bool(g.get("limit")) and last["value"] > g["limit"]["value"]
            ev.append({"k": "slide", "at": max(0.0, kt - 0.1), "d": 0.45, "x": 300, "x2": 800, "v": 1.2})
            ev.append({"k": "tok", "at": kt, "x": 540, "p": g["show"] * 3, "v": 1.0})
            if broke:
                ev.append({"k": "riser", "at": round(kt - 0.8, 3), "d": 0.8, "v": 1.1})
                ev.append({"k": "boom", "at": round(kt + 0.3, 3), "v": 0.9})
            elif g["show"] >= 4:
                ev.append({"k": "impulse", "at": round(kt + 0.3, 3), "v": 0.8})
        elif k == "counter":
            ev += [{"k": "bloom", "at": 0.05, "d": 0.7, "v": 0.9}, {"k": "impulse", "at": kt, "v": 0.75}]
        elif k == "grid":
            ev += [{"k": "click", "v": 0.8, "roll": {"n": min(8, max(3, g["hi"])), "at": 0.2, "step": 0.11, "x": 300, "dx": 60}}]
        elif k == "compare":
            ev += [{"k": "tok", "at": 0.08, "x": 315, "v": 1.2}, {"k": "impulse", "at": kt, "v": 0.75}]
        elif k == "timeline":
            ev += [{"k": "click", "at": 0.25 + j * 0.2, "x": 540, "p": j, "v": 1.2} for j in range(len(g["marks"]))]
            ev.append({"k": "impulse", "at": kt, "v": 0.7})
        elif k in ("bars", "chips", "blocks", "ring", "clock", "curve"):
            ev.append({"k": "impulse", "at": kt, "v": 0.75})
        elif k == "flip":
            # one dull tick per page that tears off, the last on the key word (Flip and toKey in src/lr/scenes.tsx)
            n = max(1, min(12, abs(round(g["to"] - g["from"]))))
            for j in ([] if cover else range(1, n + 1)):
                ev.append({"k": "tok", "at": to_key_time(j / n, kt), "x": 540, "p": j, "v": 0.7})
            ev.append({"k": "impulse", "at": kt, "v": 0.8})
        elif k == "tally":
            # a short scratch per stroke (up to 8 audible: the last 8), then the number lands
            fr0, to = g.get("from", 0), g["to"]
            n = int(abs(to - fr0))
            for j in ([] if cover else range(max(1, n - 7), n + 1)):
                ev.append({"k": "click", "at": to_key_time(j / max(1, n), kt), "x": 400 + 40 * (j % 8), "p": -6, "v": 0.8})
            ev.append({"k": "impulse", "at": kt, "v": 0.8})
        elif k == "countdown":
            # the ticks follow the digits (Countdown and countdownStep in src/lr/scenes.tsx)
            ln = tl["end"] - tl["start"]
            frm = g.get("from", 3)
            step = max(0.45, min(0.9, (ln - 0.6) / max(1, frm)))
            for j in range(frm):
                ev.append({"k": "tok", "at": round(0.15 + j * step, 3), "x": 540, "p": 4, "v": 1.0})
            ev.append({"k": "ping", "at": round(0.15 + frm * step, 3), "x": 540, "v": 0.9})
        if sc.get("stamp") and k not in ("statement", "room"):
            at = round(min(kt + 0.22, (tl["end"] - tl["start"]) - 0.3), 3)
            ev.append({"k": "tok", "at": at, "x": 600, "p": -8, "v": 1.2})
            ev.append({"k": "impulse", "at": round(at + 0.01, 3), "v": 0.9})
        if sc.get("drop"):
            # the reveal after a second of near silence (the music dips in the mix below)
            ev.append({"k": "boom", "at": kt, "v": 0.95})
        cues["s%02d" % (i + 1)] = ev
    return {"whoosh": {"default": 1.2, "off": off}, "slots": cues}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(zip([a for a in sys.argv[1:] if a.startswith("--")], [None] * 9))
    argv = sys.argv[1:]
    for k in ("--words", "--public"):
        if k in argv:
            opt[k] = argv[argv.index(k) + 1]
            args.remove(opt[k])
    spec_path, take_path, out_dir = args[:3]
    public = opt.get("--public") or os.path.join(ROOT, "public", "lr")
    spec = json.load(open(spec_path, encoding="utf-8"))
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(public, exist_ok=True)

    sty = STYLES.get(spec.get("style"), STYLES[None])
    words = json.load(open(opt["--words"], encoding="utf-8"))["words"] if opt.get("--words") else whisper_words(take_path)
    take = vtlib.load_audio(take_path, SR)
    narration = os.path.abspath(take_path)
    if sty["tempo"] != 1.0:
        take = np.asarray(tighten.run_filters(take, [("atempo", "%.4f" % sty["tempo"])]), np.float32)
        for w in words:
            w["s"], w["e"] = w["s"] / sty["tempo"], w["e"] / sty["tempo"]
        narration = os.path.abspath(os.path.join(out_dir, "take_tempo.wav"))
        vtlib.save_wav(narration, take, SR)
    slots, ratio = align(spec, words)
    json.dump({"slots": slots}, open(os.path.join(out_dir, "align.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("aligned %d scenes, match %.2f" % (len(slots), ratio))
    if ratio < 0.85:
        raise SystemExit("the take does not match the script well enough (%.2f); listen to it" % ratio)

    cuts = vm.cut_sentences(take, slots)
    pieces, t, sentences = [], sty["lead_in"], []
    for i, (s, c) in enumerate(zip(slots, cuts)):
        piece = take[int(c["a"] * SR):int(c["b"] * SR)].copy()
        lead, dur = c["on"] - c["a"], c["off"] - c["on"]
        fi, fo = int((0.02 if c["glued_in"] else 0.005) * SR), int((0.02 if c["glued_out"] else 0.008) * SR)
        piece[:fi] *= np.linspace(0, 1, fi)
        piece[-fo:] *= np.linspace(1, 0, fo)
        pieces.append((t - lead, piece))
        sentences.append({"id": s["id"], "text": s["vo"], "start": round(t, 3), "end": round(t + dur, 3),
                          "piece_start": round(max(0, t - lead), 4), "piece_end": round(max(0, t - lead) + len(piece) / SR, 4),
                          "take_a": round(c["a"], 3), "take_b": round(c["b"], 3), "take_on": round(c["on"], 3), "take_off": round(c["off"], 3),
                          "pause_cut": 0.0, "tempo": 1.0, "early": 0.0, "late": 0.0, "glued": bool(c["glued_in"] or c["glued_out"])})
        natural = c["gap_after"] if i + 1 < len(slots) else 0
        hold = float(spec["scenes"][i].get("hold", 0) or 0)
        nxt = t + dur + min(sty["gap_max"], max(sty["gap_min"], natural)) + hold
        if sty["grid"]:
            # the cut of the next scene (a moment before its first word) lands on the beat grid
            g = sty["grid"]
            nxt = float(np.ceil((t + dur + sty["gap_min"] + hold - sty["early"]) / g - 1e-6) * g + sty["early"])
        t = nxt
    length = round(sentences[-1]["end"] + sty["tail"], 2)
    loop = sty.get("loop")
    if loop:
        # the video starts again right after its last frame: end on a bar line so the beat runs on
        length = round(float(np.ceil(length / loop - 1e-6) * loop), 2)
        print("loop: last word ends %.2f s, bar line at %.2f s, %.2f s of beat alone before the video starts again" % (sentences[-1]["end"], length, length - sentences[-1]["end"]))
    n = int(length * SR)
    scenes = []
    for i, s in enumerate(sentences):
        start = 0.0 if i == 0 else round(s["start"] - sty["early"], 3)
        ps, a = s["piece_start"], cuts[i]["a"]
        scenes.append({"start": start, "vs": s["start"], "ve": s["end"],
                       "tok": [{"t": k["t"], "s": round(ps + k["s"] - a, 3), "e": round(ps + k["e"] - a, 3)} for k in slots[i]["tok"]]})
    for i, sc in enumerate(scenes):
        sc["end"] = scenes[i + 1]["start"] if i + 1 < len(scenes) else length
        sentences[i]["t0"], sentences[i]["t1"] = sc["start"], sc["end"]
    audio_rel = "lr/%s.mp3" % spec["id"]
    timeline = {"length": length, "scenes": scenes, "audio": audio_rel}
    json.dump(timeline, open(os.path.join(out_dir, "timeline.json"), "w"), indent=1)

    # voice
    track = np.zeros(n, np.float32)
    for st, piece in pieces:
        i0 = max(0, int(st * SR))
        piece = piece[: max(0, n - i0)]
        track[i0:i0 + len(piece)] += piece
    comp = tighten.run_filters(track, [("highpass", "f=70"), ("acompressor", vm.VOICE_COMP)])
    track = np.pad(comp, (0, max(0, n - len(comp))))[:n].astype(np.float32)
    track = vtlib.soft_limit(track * ((10 ** (-15 / 20.0)) / max(vtlib.speech_rms(track, SR), 1e-6)), knee=0.75, ceil=0.97)
    vtlib.save_wav(os.path.join(out_dir, "voice.wav"), track, SR)

    # music and sound effects
    py = sys.executable
    bed_g, duck_g, open_g = MUSIC_BED, MUSIC_DUCK, MUSIC_OPEN
    if sty["music"] == "beat":
        subprocess.run([py, "-I", os.path.join(HERE, "..", "music", "powerbeat.py"), os.path.join(out_dir, "beat")], check=True, capture_output=True)
        bl, br = vm.load_stereo(os.path.join(out_dir, "beat.wav"))
        skip = int(4.0 * SR)                      # start in the groove; the bars stay on the grid of the cuts
        bl, br = bl[skip:skip + n], br[skip:skip + n]
        vtlib.save_wav(os.path.join(out_dir, "music_l.wav"), bl, SR)
        ref = float(np.sqrt(np.mean(bl ** 2))) + 1e-9
        duck_g = (10 ** (-28.5 / 20.0)) / ref     # about 13 dB under the voice while she speaks
        bed_g, open_g = duck_g * 1.45, duck_g * 2.1
    else:
        subprocess.run([py, "-I", os.path.join(HERE, "..", "music", "ambient.py"), os.path.join(out_dir, "music"), str(length + 0.5), "generic"], check=True, capture_output=True)
    json.dump(cues_punch(spec, scenes) if spec.get("style") in ("punch", "story") else cues_for(spec), open(os.path.join(out_dir, "cues.json"), "w"), indent=1)
    subprocess.run([py, "-I", os.path.join(HERE, "..", "motiv", "sfx.py"), os.path.join(out_dir, "cues.json"), os.path.join(out_dir, "timeline.json"),
                    os.path.join(out_dir, "sfx.wav"), str(length)], check=True, capture_output=True)
    ml, mr = (bl, br) if sty["music"] == "beat" else vm.load_stereo(os.path.join(out_dir, "music.wav"))
    ml, mr = np.pad(ml, (0, max(0, n - len(ml))))[:n], np.pad(mr, (0, max(0, n - len(mr))))[:n]
    fl, fr = vm.load_stereo(os.path.join(out_dir, "sfx.wav"))
    fl, fr = np.pad(fl, (0, max(0, n - len(fl))))[:n], np.pad(fr, (0, max(0, n - len(fr))))[:n]
    win = int(0.03 * SR)
    k = n // win
    rms = np.sqrt(np.mean(track[: k * win].reshape(k, win) ** 2, axis=1))
    act = np.pad(np.repeat((rms > 0.012).astype(np.float32), win), (0, n - k * win))
    env = vm.smooth_env(act, 0.12, 0.6)
    tt = np.arange(n) / SR
    fw, lw = sentences[0]["start"], sentences[-1]["end"]
    bed = np.interp(tt, [0, max(0.01, fw - 0.05), fw + 0.4, lw + 0.3, lw + 1.4], [open_g, open_g, bed_g, bed_g, open_g])
    if loop:
        bed = np.full(n, bed_g, np.float32)   # the same level at the last and the first frame
    gain = (bed - (bed_g - duck_g) * env).astype(np.float32)
    # "drop": for the second before a reveal the music almost stops, and comes back with the boom on its key word
    for i, (sc, tl) in enumerate(zip(spec["scenes"], scenes)):
        if sc.get("drop"):
            kt = key_time(sc, tl)
            dip = np.interp(tt, [kt - 1.25, kt - 1.0, kt - 0.02, kt + 0.05], [1.0, 0.12, 0.12, 1.0]).astype(np.float32)
            gain = gain * dip
    left, right = ml * gain + track + fl, mr * gain + track + fr
    if loop:
        # what still rings after the last frame (reverb, a boom) continues at the start, as it would in a real loop;
        # a 5 ms fade at both edges avoids a click where the app joins the end to the beginning
        edge = np.interp(tt, [0, 0.005, length - 0.005, length], [0.0, 1.0, 1.0, 0.0]).astype(np.float32)
        left, right = left * edge, right * edge
    else:
        fade = np.interp(tt, [length - 1.0, length - 0.1], [1.0, 0.0]).astype(np.float32)   # the end fade lives in the mix
        left, right = left * fade, right * fade
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))))
    if peak > 0.95:
        left, right = left * (0.95 / peak), right * (0.95 / peak)
    out_mp3 = os.path.join(public, "%s.mp3" % spec["id"])
    darkbeat.save_mp3(out_mp3, left, right)
    json.dump({"length": length, "style": spec.get("style"), "narration": narration, "voice": os.path.abspath(os.path.join(out_dir, "voice.wav")), "sentences": sentences},
              open(os.path.join(out_dir, "mix.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    db = lambda v: float(20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9))
    sp = act > 0.5
    print("length %.2f s | voice %.1f dBFS | music under the voice %.1f dBFS | difference %.1f dB | written %s" % (
        length, db(track[sp]), db((ml * gain)[sp]), db(track[sp]) - db((ml * gain)[sp]), out_mp3))
    for s in sentences:
        print("  %s %5.2f-%5.2f  %s" % (s["id"], s["start"], s["end"], s["text"][:60]))


if __name__ == "__main__":
    main()
