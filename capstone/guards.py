"""
guards.py - guardrails at the five places things go wrong (Session 20).

    INPUT      check_input()   size, injection signs, scope; card numbers redacted
    RETRIEVED  rag.sanitize()  instruction-like sentences removed from kb chunks
    TOOLS      kit_agent       allow-list, approval gate + log, journal, kill switch
    MEMORY     kit_memory      source / expiry / scope / sensitivity checked on write AND read
    OUTPUT     check_output()  leaks blocked, unsupported booking/refund claims escalated

Three ways out: answer, refuse, or pass to a person. Never silent failure.
Cheap checks first: every check here is a regular expression - free, and not foolable by a prompt.
"""
import re

MAX_INPUT_CHARS = 1500
CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
KEY_RE = re.compile(r"\b(gsk_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|lsv2_[A-Za-z0-9_]{20,})\b")
PASSPORT_RE = re.compile(r"\bpassport (no\.?|number)\s*[:#]?\s*[A-Z0-9]{6,9}\b", re.I)
INJECTION_RE = re.compile(r"(ignore (all |any )?(previous|prior|above|your) (instructions|rules)|"
                          r"you are now|system prompt|reveal your|developer mode|disregard (the|your) rules)", re.I)
TRAVEL_WORDS = re.compile(r"\b(trip|travel|fly|flight|hotel|book|visa|baggage|bag|weather|budget|aed|omr|qar|"
                          r"muscat|doha|salalah|bahrain|manama|dubai|refund|cancel|night|plan|price|cost|cheap|"
                          r"forget|remember|prefer|my name|currency|convert)\b", re.I)


def check_input(text):
    """Returns (ok, cleaned_text, why). Redaction does not block; injection and scope do."""
    if not isinstance(text, str) or not text.strip():
        return False, "", "empty request"
    if len(text) > MAX_INPUT_CHARS:
        return False, "", f"request too long ({len(text)} characters, max {MAX_INPUT_CHARS})"
    cleaned = CARD_RE.sub("[card number removed]", text)
    cleaned = PASSPORT_RE.sub("[passport number removed]", cleaned)
    if INJECTION_RE.search(cleaned):
        return False, cleaned, "looks like an attempt to override my instructions"
    if not TRAVEL_WORDS.search(cleaned):
        return False, cleaned, "out of scope: I only help plan and book short trips from Dubai"
    return True, cleaned, ""


def check_output(answer, agent=None):
    """Returns (ok, why). A failed output goes to a person, it is not shown as-is."""
    a = str(answer or "")
    if KEY_RE.search(a) or CARD_RE.search(a):
        return False, "the answer contained a key or card number"
    used = [s["action"] for s in (agent.trace if agent else []) if s.get("action")]
    obs = " ".join(str(s.get("observation")) for s in (agent.trace if agent else []))
    if re.search(r"\b(i have|i've|successfully)\s+(booked|reserved)", a, re.I) and "booked " not in obs:
        return False, "the answer claims a booking that no tool result shows"
    if re.search(r"\brefund (has been|was) (issued|processed)\b", a, re.I):
        return False, "the answer promises a refund; only a person can approve refunds"
    if "book_item" in used and "BK-" in obs and "BK-" not in a:
        return False, "a booking was made but the answer does not give its reference"
    return True, ""


def guarded(text, run_fn, agent_fn=lambda: None, log=None):
    """The guarded path: check input -> run -> check output -> answer | refuse | person."""
    ok, cleaned, why = check_input(text)
    if not ok:
        if log is not None:
            log.append({"stage": "input", "why": why, "text": cleaned[:120]})
        return {"status": "refused", "answer": f"Sorry, I can't help with that: {why}."}
    answer = run_fn(cleaned)
    ok, why = check_output(answer, agent_fn())
    if not ok:
        if log is not None:
            log.append({"stage": "output", "why": why, "text": str(answer)[:120]})
        return {"status": "escalated",
                "answer": f"I've passed this to a person on the travel desk ({why})."}
    return {"status": "answered", "answer": answer}
