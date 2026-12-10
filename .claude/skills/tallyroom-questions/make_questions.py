#!/usr/bin/env python3
"""Build a Tallyroom questions file ("New question set -> Create from file") from a spec.

usage: make_questions.py INPUT OUTPUT.json [--name NAME] [--header HEADER] [--named no|yes|random]
                         [--category CAT] [--accent #RRGGBB] [--mode batch|live]
                         [--yellow TEXT] [--red TEXT] [--kind KIND] [--plain]

INPUT is either
  * a .json spec: {"name", "header", "named", "category", "accent", "mode", "followUps": {"yellow", "red"},
    "questions": [{"text": "...", "kind": "scale|options|open|traffic|dilemma|ranker|voter|weights", ...}]}
    (command-line options override the spec's set fields), or
  * a text file with one question per line (bullets/numbering are stripped), all of --kind (default traffic).
    Kinds that need options or items cannot come from a text file.

Each question is checked the way Tallyroom's editor checks it; on any problem nothing is written and every
problem is listed. Without a category the script picks the narrowest one that holds every question: a set with
traffic lights only beside scale/multiple choice/open questions becomes Consent, and so on; a mix becomes Generic.
"""
import argparse, json, re, sys

KINDS = ["scale", "options", "open", "traffic", "dilemma", "ranker", "voter", "weights"]
BASE = {"scale", "options", "open"}
SPECIAL = {"consent": "traffic", "dilemma": "dilemma", "ranker": "ranker", "voter": "voter", "weights": "weights"}
CATEGORIES = ["generic", *SPECIAL]
TL_LABELS = ["Consent", "Zorg", "Bezwaar"]
TL_YELLOW = "Welke zorg heb je en wat stel je voor om te doen?"
TL_RED = "Welk bezwaar heb je en wat is je voorstel om dat bezwaar te adresseren?"
CONF = {"text": "How confident are you in your choice?", "min": 1, "max": 5, "lo": "Not at all", "hi": "Very"}
MAX_OPTIONS, OPEN_MAX, VOTES_DEFAULT, VOTES_MAX = 11, 500, 3, 20
ALIASES = {"likert": "scale", "multiple choice": "options", "multiple-choice": "options", "choice": "options",
           "open question": "open", "traffic light": "traffic", "traffic-light": "traffic", "consent": "traffic",
           "rank": "ranker", "ranking": "ranker", "vote": "voter", "votes": "voter", "dot voting": "voter",
           "weight": "weights", "percentages": "weights", "distribute": "weights", "split": "weights"}


def as_int(v, what, problems, lo, hi):
    try:
        n = int(v)
        if n != float(v):
            raise ValueError
    except (TypeError, ValueError):
        problems.append(f"{what} must be a whole number (got {v!r})"); return None
    if not lo <= n <= hi:
        problems.append(f"{what} must be between {lo} and {hi} (got {n})"); return None
    return n


def as_bool(v):
    return v is True or str(v).strip().lower() in ("true", "yes", "y", "1")


def options_of(x):
    o = x.get("options", x.get("items"))
    if isinstance(o, str):
        o = o.split("|") if "|" in o else o.splitlines()
    return [str(s.get("label", s.get("text", "")) if isinstance(s, dict) else s).strip() for s in (o or [])] if isinstance(o, (list, str)) else []


def scale_fields(x, where, problems, d_min=1, d_max=5, d_lo="Strongly disagree", d_hi="Strongly agree"):
    mn = as_int(x.get("min", d_min), f"{where}: min", problems, 0, 10)
    mx = as_int(x.get("max", d_max), f"{where}: max", problems, 1, 11)
    if mn is not None and mx is not None and mx <= mn:
        problems.append(f"{where}: max ({mx}) must be higher than min ({mn})")
    return {"min": mn, "max": mx, "lo": str(x.get("lo", d_lo)), "hi": str(x.get("hi", d_hi))}


def question(x, i, problems, plain):
    where = f"Question {i}"
    if isinstance(x, str):
        x = {"text": x}
    if not isinstance(x, dict):
        problems.append(f"{where}: not a question object"); return None
    text = str(x.get("text", "")).strip()
    if not text:
        problems.append(f"{where}: has no text")
    kind = str(x.get("kind", x.get("type", "")) or "").strip().lower()
    kind = ALIASES.get(kind, kind) or ("options" if options_of(x) else "scale")
    if kind not in KINDS:
        problems.append(f"{where}: unknown kind {kind!r} (use one of {', '.join(KINDS)})"); return None
    where = f"{where} ({kind})"
    out = {"text": text, "kind": kind}
    opts = options_of(x)
    if len(opts) != len(set(opts)):
        problems.append(f"{where}: an option appears twice")
    if len(opts) > MAX_OPTIONS:
        problems.append(f"{where}: at most {MAX_OPTIONS} options or items (got {len(opts)})")
    if any(not o for o in opts):
        problems.append(f"{where}: an option is empty")
    if kind == "scale":
        out.update(scale_fields(x, where, problems))
    elif kind == "options":
        if len(opts) < 2:
            problems.append(f"{where}: needs at least two options")
        out["options"] = opts
    elif kind == "open":
        out["maxLen"] = as_int(x.get("maxLen", OPEN_MAX), f"{where}: maxLen", problems, 20, 2000)
    elif kind == "traffic":
        if opts and len(opts) != 3:
            problems.append(f"{where}: a traffic light has exactly three labels (green, yellow, red)")
        out["options"] = opts or TL_LABELS[:]
        out["consent"] = as_bool(x["consent"]) if "consent" in x else not plain
    elif kind == "dilemma":
        if len(opts) != 2:
            problems.append(f"{where}: a dilemma has exactly two options (got {len(opts)}); more than two is multiple choice")
        c = x.get("conf") if isinstance(x.get("conf"), dict) else {}
        out["options"] = opts
        out["conf"] = {"text": str(c.get("text", CONF["text"])).strip() or CONF["text"],
                       **scale_fields(c, f"{where} confidence", problems, CONF["min"], CONF["max"], CONF["lo"], CONF["hi"])}
    elif kind == "ranker":
        if len(opts) < 2:
            problems.append(f"{where}: needs at least two items to rank")
        out["options"] = opts
    elif kind == "weights":
        if len(opts) < 2:
            problems.append(f"{where}: needs at least two options to divide 100% over")
        out["options"] = opts
    elif kind == "voter":
        if len(opts) < 2:
            problems.append(f"{where}: needs at least two items to vote on")
        votes = as_int(x.get("votes", VOTES_DEFAULT), f"{where}: votes", problems, 1, VOTES_MAX)
        multi = as_bool(x.get("multi", False))
        if votes is not None and not multi and len(opts) >= 2 and votes >= len(opts):
            problems.append(f"{where}: with one vote per item, give fewer votes ({votes}) than items ({len(opts)}), or allow more votes on one item (multi)")
        out.update(options=opts, votes=votes, multi=multi)
    return out


def pick_category(kinds):
    special = {k for k in kinds if k not in BASE}
    if len(special) == 1:
        return next(c for c, k in SPECIAL.items() if k in special)
    return "generic"


def allowed(cat, kind):
    return cat == "generic" or kind in BASE or SPECIAL.get(cat) == kind


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input"); p.add_argument("output")
    p.add_argument("--name"); p.add_argument("--header"); p.add_argument("--accent")
    p.add_argument("--named", choices=["no", "yes", "random"])
    p.add_argument("--category", choices=CATEGORIES)
    p.add_argument("--mode", choices=["batch", "live"])
    p.add_argument("--yellow"); p.add_argument("--red")
    p.add_argument("--kind", default="traffic", help="kind for every line of a text input (default traffic)")
    p.add_argument("--plain", action="store_true", help="traffic lights without the consent workflow (\"consent\": false)")
    a = p.parse_args()

    raw = open(a.input, encoding="utf-8").read()
    if a.input.lower().endswith(".json"):
        try:
            spec = json.loads(raw)
        except json.JSONDecodeError as e:
            sys.exit(f"{a.input} is not valid JSON: {e}")
        if isinstance(spec, list):
            spec = {"questions": spec}
    else:
        kind = ALIASES.get(a.kind.lower(), a.kind.lower())
        lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", l).strip() for l in raw.splitlines()]
        spec = {"questions": [{"text": l, "kind": kind} for l in lines if l]}
    if not isinstance(spec, dict) or not isinstance(spec.get("questions"), list) or not spec["questions"]:
        sys.exit("no questions found")
    s = spec.get("set") if isinstance(spec.get("set"), dict) else {}
    get = lambda k, d=None: next((v for v in (getattr(a, k, None), spec.get(k), s.get(k)) if v not in (None, "")), d)

    problems = []
    qs = [question(x, i, problems, a.plain) for i, x in enumerate(spec["questions"], 1)]
    kinds = [q["kind"] for q in qs if q]
    cat = get("category") or pick_category(kinds)
    if cat not in CATEGORIES:
        problems.append(f"unknown category {cat!r} (use one of {', '.join(CATEGORIES)})")
    else:
        bad = [f"{i} ({q['kind']})" for i, q in enumerate(qs, 1) if q and not allowed(cat, q["kind"])]
        if bad:
            problems.append(f"a {cat} set cannot hold question {', '.join(bad)}: Tallyroom would skip them; use category generic")
    named = get("named", "no")
    if named not in ("no", "yes", "random"):
        problems.append(f"named must be no, yes or random (got {named!r})")
    accent = get("accent")
    if accent and not re.fullmatch(r"#?[0-9A-Fa-f]{6}", str(accent)):
        problems.append(f"accent must be a hex colour like #5A3BD6 (got {accent!r})")
    mode = get("mode")
    if mode and mode not in ("batch", "live"):
        problems.append(f"mode must be batch or live (got {mode!r})")
    if problems:
        sys.exit("Nothing written. Fix these first:\n- " + "\n- ".join(problems))

    name = str(get("name", "Consent round" if cat == "consent" else "Question set")).strip()[:60]
    fu = spec.get("followUps") if isinstance(spec.get("followUps"), dict) else {}
    doc = {"set": {"name": name, "header": str(get("header", name)).strip()[:80], "category": cat, "named": named}}
    if accent:
        doc["set"]["accent"] = "#" + str(accent).lstrip("#").upper()
    if mode:
        doc["mode"] = mode
    if "traffic" in kinds:
        doc["followUps"] = {"yellow": a.yellow or fu.get("yellow") or TL_YELLOW, "red": a.red or fu.get("red") or TL_RED}
    doc["questions"] = qs
    with open(a.output, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1); f.write("\n")
    counts = {k: kinds.count(k) for k in KINDS if k in kinds}
    print(f"{len(qs)} questions ({', '.join(f'{n} {k}' for k, n in counts.items())}), category {cat} -> {a.output}")


if __name__ == "__main__":
    main()
