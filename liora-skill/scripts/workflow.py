"""Plan evidence collection and delivery with explicitly available capabilities."""
import argparse
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import media, suggest
else:
    import media, suggest


HOSTS = {
    "generic": "Map each capability to an enabled tool in this session.",
    "codex": "Check workspace access and permitted tools before using local paths.",
    "claude": "Check which attachments and tools are exposed in this conversation.",
    "gemini": "Check attached parts and enabled tools for the active model.",
    "grok": "Check file access and search settings in this session.",
}
LOCATORS = {
    "image": "region and exact visible detail",
    "audio": "time range and exact words or sound",
    "video": "time range, frame detail and any separately checked sound",
    "document": "page or heading and short passage",
    "table": "sheet, row key, column and units",
    "text": "line or heading and short passage",
    "unknown": "confirmed format and stable location",
}
FALLBACK = {
    "image": "a crop or region-labelled description",
    "audio": "a timestamped transcript or sound log",
    "video": "timestamped frames and a transcript for speech",
    "document": "page-labelled excerpts",
    "table": "CSV rows with headers and units",
    "text": "a readable text excerpt",
    "unknown": "a readable export in a known format",
}
FORMATS = {
    "image": r"images?|pictures?|photos?|illustrations?|posters?|logos?|thumbnails?|charts?|diagrams?|screenshots?|graphs?|png|jpe?g",
    "audio": r"audio|music|songs?|recordings?|voice[ -]?overs?|soundtracks?|podcasts?|mp3|wav",
    "video": r"videos?|clips?|movies?|animations?|footage|mp4|webm|gifs?",
    "document": r"pdfs?|documents?|docx|slides?|presentations?|decks?|pptx",
    "table": r"tables?|spreadsheets?|workbooks?|csv|xlsx",
    "text": r"text|summar(?:y|ies)|transcripts?|emails?|prompts?|scripts?|descriptions?|plans?|storyboards?|captions?|outlines?|reports?|briefs?",
}
OPERATIONS = ("generate", "edit", "review")
CAPS = sorted(set(LOCATORS) - {"unknown"} | {"search", "browse", "delegate"}
              | set(OPERATIONS) | {op + "-" + k for op in OPERATIONS for k in FORMATS})
CHECKS = {
    "image": "Inspect the rendered image for composition, lettering and unwanted changes.",
    "audio": "Play the start, transitions and end. Check timing and clipping.",
    "video": "Play the export. Check cuts, timing, captions and any audio sync.",
    "document": "Open the export and inspect pagination, overflow and missing content.",
    "table": "Reopen the export and reconcile row keys, units and totals.",
    "text": "Check the answer against the request and trace factual claims to evidence.",
}


EDIT = "edit modify crop trim retouch resize cut remove replace blur enhance add rewrite revise".split()
CREATE = ("create generate make produce render design draw build write compose record export draft "
          "turn convert transform save deliver provide prepare return extract").split()
VERB = re.compile(r"\b(?:" + "|".join(EDIT + CREATE) + r")\b")
OUTPUTS = ["inspect-text"] + [op + "-" + k for op in ("generate", "edit") for k in FORMATS]
LIST = r"\s*(?:,|\+|&|\b(?:and|plus|as well as)\b)\s*"
CLAUSE = re.compile(r"(?:,|\b(?:then|and|also|but|plus)\b)\s*(?:then |please )?(?=" + VERB.pattern + r")")
HOW = r"\b(?:how (?:to|can i|do i|should i|would i)|explain how|tell me how|instructions for)\b"
DENY = r"(?:do not|don't|never|without|avoid|no|not)"
EXCLUDE = re.compile(r"\b(?:ignore|exclude|skip|except|disregard|"
                     + DENY + r" (?:read|use|open|inspect|review|analyze|process))\b")


def _target(phrase):
    if re.search(r"\b(?:video|image|audio|photo|film|music|poster|logo|animation|podcast|movie|"
                 r"slide|presentation) (?:script|prompt|description|storyboard|caption|brief|outline|plan)s?\b", phrase):
        return "text"
    hits = [(match.start(), kind) for kind, pattern in FORMATS.items()
            if (match := re.search(r"\b(?:" + pattern + r")\b", phrase))]
    return min(hits)[1] if hits else None


def _clauses(task):
    # Scope each verb to its own request. Keep conjunctions between nouns.
    for sentence in re.split(r"[.!?;\n]+", task):
        if re.search(HOW, sentence):
            continue
        for clause in CLAUSE.split(sentence):
            verb = VERB.search(clause)
            if verb and not re.search(r"\b" + DENY + r" (?:ever |actually |to )?$", clause[:verb.start()]):
                yield verb[0], clause[verb.end():].strip()


def _intents(task, inputs):
    for verb, phrase in _clauses(task):
        if verb in EDIT:
            if verb in ("add", "remove", "replace"):
                parts = re.split(r"\b(?:from|to|in|on)\b", phrase, 1)
                kind = _target(parts[-1]) if len(parts) == 2 else None
                kind = kind or next((i["kind"] for i in inputs if i["kind"] in FORMATS), None)
                yield "edit", kind or _target(phrase) or "text"
                continue
            action = "edit"
        else:
            action = "generate"
            if verb in ("turn", "convert", "transform", "export", "save", "render", "make",
                        "create", "deliver", "provide", "return"):
                dest = re.split(r"\b(?:into|as|to)\b", phrase, 1)
                if len(dest) == 2 and _target(dest[1]):
                    phrase = dest[1]
        direct = re.split(r"\b(?:about|from|using|based on|of|for|explaining|on|with|without|"
                          r"not|instead of|rather than|but|describing|showing|covering)\b", phrase, 1)[0]
        defaults = {"draw": "image", "record": "audio", "crop": "image", "retouch": "image"}
        for n, part in enumerate(re.split(LIST, direct)):
            kind = _target(part)
            if n and not kind:
                continue
            if not kind and action == "edit":
                kind = next((i["kind"] for i in inputs if i["kind"] in FORMATS), None)
            yield action, kind or defaults.get(verb, "text")


def _outputs(task, inputs, outputs):
    if isinstance(outputs, str):
        outputs = [outputs]
    chosen = []
    for spec in outputs:
        if spec not in OUTPUTS:
            raise ValueError("Choose inspect-text, generate-KIND or edit-KIND")
        chosen.append(tuple(spec.split("-")))
    return chosen or list(_intents(task, inputs)) or [("inspect", "text")]


def _inputs(files, kinds):
    seen = set()
    for path in files:
        try:
            key = Path(path).resolve()
            if key in seen:
                continue
            seen.add(key)
            meta = media.inspect_file(path, probe=False)
        except (OSError, ValueError, RuntimeError):
            meta = {"errors": ["unreadable"]}
        kind = meta.get("kind", "unknown")
        yield {"source": "file", "kind": kind if kind in LOCATORS else "unknown",
               "errors": len(meta.get("errors") or []), "warnings": len(meta.get("warnings") or [])}
    for kind in kinds:
        if kind not in LOCATORS:
            raise ValueError("Unrecognized input kind")
        yield {"source": "declared", "kind": kind}


def _tool(op, kind, caps):
    specific = op + "-" + kind
    return specific if specific in caps else op if op in caps else None


WEB_DENIAL = (r"\b" + DENY + r"[ -](?:use |using )?(?:any |the )?(?:web|internet|network|online|"
              r"external (?:tools|sources)|brows\w*|search\w*|look(?:ing)? up|go(?:ing)? online)\b"
              r"(?: (?:or|and) (?:brows\w*|search\w*|look up))?")


def _constraints(task, caps):
    limits = []
    if re.search(r"\b(?:work (?:alone|solo|by yourself)|(?:one|single)[ -](?:reviewer|person|agent|worker|session)|"
                 r"solo only|by yourself|" + DENY + r" (?:us\w* |involv\w* )?(?:any |other |external )?"
                 r"(?:delegat\w*|(?:sub[ -]?)?agents?|workers?|reviewers?|parallel\w*|shar\w*|outsourc\w*))\b", task):
        caps.discard("delegate")
        limits.append("Keep the work in one session.")
    if re.search(WEB_DENIAL + r"|\b(?:offline|local[ -](?:tools )?only|"
                 r"(?:use|rely on|based on) only (?:the |my |these )?(?:files|attachments|sources|provided|"
                 r"supplied|attached|uploaded)|(?:attachments|files|sources) only)\b", task):
        caps.difference_update(("search", "browse"))
        limits.append("Use local evidence only.")
    if re.search(r"\b(?:local[ -](?:tools )?only|offline|no external tools|"
                 r"keep (?:it|this|everything) (?:local|private)|do (?:it|this) yourself)\b", task):
        caps.discard("delegate")
        if "Keep the work in one session." not in limits:
            limits.append("Keep the work in one session.")
    return limits


SOURCE = re.compile(
    r"\b(?:attached|uploaded|supplied|provided|existing|original|this|these|my|our|above|below|"
    r"from|using|use|based on|convert|turn|transform|compare|review|inspect|transcribe|summarize|"
    r"read|describe|check|analyze|watch|listen to|extract from|about the|of the|in the|with the|"
    r"export the|save the|summarise|check out|audit|examine|reviewing|verify)\b")
COUNTS = {"both": 2, "two": 2, "three": 3, "four": 4, "five": 5}


def _requirements(task, intents):
    # Take the maximum across mentions so repeated references can reuse a source.
    needs = {}
    for action, kind in intents:
        if action == "edit":
            needs[kind] = 1
    for sentence in re.split(r"[.!?;\n]+", task):
        if re.search(HOW, sentence):
            continue
        sentence = re.sub(r"\b(?:audio|sound|music|speech|dialogue) (?:from|in|of|on) "
                          r"(?=(?:the |this |my |attached )*(?:video|clip|footage)\b)", "from ", sentence)
        sentence = CLAUSE.sub(" then ", sentence)
        sentence = EXCLUDE.split(sentence, 1)[0]
        for fragment in re.split(r"\b(?:to|into|as|then|for|without|not|instead)\b", sentence):
            match = SOURCE.search(fragment)
            if not match and intents == [("inspect", "text")] and not VERB.search(fragment):
                match = re.search(r"\bthe\b", fragment)
            if not match:
                continue
            tail = fragment[match.end():]
            counts = {}
            for part in re.split(LIST + r"|\b(?:with|against|versus)\b", tail):
                if VERB.search(part):
                    continue
                kind = _target(part)
                if not kind and re.search(r"\b(?:files?|attachments?|sources?)\b", part):
                    kind = "any"
                if not kind:
                    continue
                number = re.search(r"\b(both|two|three|four|five|[1-9]\d{0,3})\s+(?!the\b)", part)
                token = number[1] if number else "1"
                quantity = int(token) if token.isdigit() else COUNTS[token]
                counts[kind] = counts.get(kind, 0) + quantity
            for kind, count in counts.items():
                needs[kind] = max(needs.get(kind, 0), count)
        if re.search(r"\b(?:attached|uploaded|attachments?|supplied files?|provided files?)\b", sentence):
            needs["any"] = max(1, needs.get("any", 0))
    return needs


def _excluded(task):
    denied = set()
    for match in EXCLUDE.finditer(task):
        phrase = re.split(r"[.!?;]|\b(?:but|then|instead)\b|(?:\band\b|,)\s*(?=(?:use|read|inspect|open|compare|review|check|summarize|create|make|draft|analyze)\b)",
                          task[match.end():], 1)[0]
        for part in re.split(LIST, phrase):
            if not VERB.search(part):
                denied.add(_target(part))
    only = re.search(r"\b(?:read|use|analyze|examine|inspect|open|compare|review) only (?:the |my |these )?([^.!?;]+)", task)
    if only:
        clause = re.split(r"\b(?:for|to|as|then|before|after|when)\b", only[1], 1)[0]
        allowed = {_target(part) for part in re.split(LIST, clause) if not VERB.search(part)}
        if allowed and None not in allowed:
            denied.update(set(FORMATS) - allowed)
    return denied


def _product(action, kind, caps, missing):
    product = {"action": action, "kind": kind, "tool": "text", "review": "text"}
    if kind != "text":
        product.update(tool=_tool(action, kind, caps), review=_tool("review", kind, caps))
        if not product["tool"]:
            product["fallback"] = "Provide a labelled " + kind + " production brief and acceptance checks."
            missing.append("Enable " + action + "-" + kind + " for the final artifact.")
        elif not product["review"]:
            missing.append("Arrange review of the exported " + kind + " before claiming verification.")
    return product


def plan(text, host="generic", files=(), kinds=(), caps=(), outputs=()):
    """Return a proposal. No content analysis, worker calls or production occurs."""
    caps = set(caps) | {"text"}
    if host not in HOSTS or caps.difference(CAPS) or not text.strip():
        raise ValueError("Supply a task, a supported host and known capabilities")
    inputs = list(_inputs(files, kinds))
    task = " ".join(text.lower().replace("\u2019", "'").replace("\n", "; ").split())
    task = re.sub(r"\b(no|do not|don't|never|without) (delegat\w*|agents?|subagents?|search\w*|"
                  r"brows\w*|web search) (?:or|and) ", r"\1 \2 and \1 ", task)
    intents = _outputs(task, inputs, outputs)
    observations, missing, workers = [], [], []
    limits = _constraints(task, caps)
    requirements = _requirements(task, intents)
    excluded = _excluded(task)
    for kind, count in requirements.items():
        available = sum(kind == "any" or item["kind"] == kind for item in inputs)
        if available < count and (kind != "any" or count > 1 or len(requirements) == 1):
            label = "input" if kind == "any" else kind
            noun = "source" if count - available == 1 else "sources"
            missing.append("Supply {} more {} {} with --file or --kind.".format(count - available, label, noun))
    sound = any(kind == "audio" for _, kind in intents) or re.search(
        r"\b(?:transcribe|transcripts?|speech|spoken|audio|dialogue|said|hear|sound|voice|music|narration)\b", task)
    for n, item in enumerate(inputs, 1):
        source = item["id"] = "S" + str(n)
        medium = item["kind"]
        tool = medium if medium in caps and not item.get("errors") else None
        row = {"input": source, "tool": tool, "locate": LOCATORS[medium]}
        if medium in excluded:
            row["tool"] = tool = None
            row["fallback"] = "Omit " + source + " or clarify permission before passing inputs to readers."
            missing.append(row["fallback"])
        elif not tool:
            row["fallback"] = "Request " + FALLBACK[medium] + " for " + source + "."
            missing.append(row["fallback"])
        elif item.get("warnings"):
            missing.append("Resolve inspection warnings for " + source + " before relying on it.")
        if tool == "video" and sound:
            if "audio" in caps:
                row["sound_tool"] = "audio"
            else:
                row["fallback"] = "Request a timestamped transcript or sound log for " + source + "."
                missing.append(row["fallback"])
        if tool and "delegate" in caps:
            workers.append({"input": source, "tool": tool, "output": source + "-notes",
                            "brief": "Read only this input for the task. Report relevant evidence with "
                                     + LOCATORS[medium] + ". Flag gaps and leave the product untouched."})
        observations.append(row)
    web_request = re.sub(WEB_DENIAL, "", task)
    if re.search(r"\b(?:search (?:the web|online)|look up|latest|current prices?|fact.check|browse|research online)\b|https?://", web_request):
        tool = "browse" if "browse" in caps else "search" if "search" in caps and "http" not in web_request else None
        row = {"input": "web", "tool": tool, "locate": "source URL, publication date and supporting passage"}
        if not tool:
            row["fallback"] = "Request dated source excerpts. Leave unseen pages unverified."
            missing.append(row["fallback"])
        observations.append(row)
    evidence_gap = bool(missing)
    products = [_product(action, kind, caps, missing) for action, kind in intents]
    parallel = len(workers) > 1 and not re.search(
        r"\b(?:sequentially|one at a time|in order|before reading|serially)\b", task)
    missing = list(dict.fromkeys(missing))
    status = "partial" if missing else "ready"
    if evidence_gap and not any(row["tool"] for row in observations):
        status = "blocked"
    checks = list(dict.fromkeys(CHECKS[kind] for _, kind in intents))
    if observations:
        checks.insert(0, "Trace each claim to its input and locator. Preserve conflicts and mark gaps.")
    if any(i.get("warnings") for i in inputs):
        checks.insert(0, "Check the inspection warnings before relying on the affected files.")
    return {"host": host, "status": status, "inputs": inputs, "observations": observations,
            "product": products[0], "products": products, "required_sources": requirements,
            "stages": suggest.stages(text),
            "guides": suggest.default_router().rank(text),
            "execution": {"preflight": HOSTS[host], "mode": "parallel" if parallel else "sequential",
                          "workers": workers if parallel else []},
            "verification": checks, "gaps": missing, "constraints": limits,
            "next_action": missing[0] if missing else (
                "Collect the listed evidence before delivery." if observations else "Prepare the requested output and check it.")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=HOSTS, default="generic")
    parser.add_argument("--file", dest="files", action="append", default=[])
    parser.add_argument("--kind", dest="kinds", action="append", choices=LOCATORS, default=[])
    parser.add_argument("--cap", dest="caps", action="append", choices=CAPS, default=[])
    parser.add_argument("--output", dest="outputs", action="append", choices=OUTPUTS, default=[])
    try:
        result = plan(sys.stdin.read(), **vars(parser.parse_args()))
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
