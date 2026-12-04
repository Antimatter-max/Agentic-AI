"""
display.py - turns the model's markdown answer into clean plain text for a terminal.

The model writes markdown (**bold**, | tables |, headings). A terminal shows that as raw symbols,
so before printing we:
  * drop the HANDOFF line (it is a note for the booker role, not for the traveller)
  * turn markdown tables into aligned columns
  * remove **bold**, `code`, # headings and horizontal rules
  * replace special hyphens / spaces / stars that Windows Command Prompt shows as junk
"""
import re

_CHARS = {"‑": "-", "‐": "-", "‒": "-", "–": "-", "—": " - ", "−": "-",
          " ": " ", " ": " ", " ": " ", "→": "->", "←": "<-", "≈": "~",
          "★": "*", "☆": "*", "【": "[", "】": "]", "’": "'", "‘": "'",
          "“": '"', "”": '"', "…": "...", "•": "-"}


def _plain(text):
    for k, v in _CHARS.items():
        text = text.replace(k, v)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)            # **bold**
    text = re.sub(r"(?<!\w)\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"\1", text)   # *italic*
    text = re.sub(r"`([^`]*)`", r"\1", text)                  # `code`
    return text


def _table(rows):
    cells = [[_plain(c.strip()) for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]   # |---|
    if not cells:
        return []
    n = max(len(r) for r in cells)
    cells = [r + [""] * (n - len(r)) for r in cells]
    width = [max(len(r[i]) for r in cells) for i in range(n)]
    numeric = [all(re.fullmatch(r"[\d,.\s]*(AED|OMR|QAR|BHD|USD|SAR)?", r[i]) for r in cells[1:]) for i in range(n)]

    def line(r):
        return "  ".join(c.rjust(width[i]) if numeric[i] else c.ljust(width[i]) for i, c in enumerate(r)).rstrip()

    out = [line(cells[0]), "  ".join("-" * w for w in width)]
    return out + [line(r) for r in cells[1:]]


def for_terminal(answer):
    """Markdown answer -> plain text with aligned tables. Never raises."""
    try:
        lines, out, table = str(answer or "").splitlines(), [], []
        for raw in lines:
            if re.search(r"HANDOFF\s*\**\s*:?\s*\{", raw):         # internal note for the booker
                continue
            if raw.strip().startswith("|"):
                table.append(raw)
                continue
            if table:
                out += _table(table)
                table = []
            s = raw.rstrip()
            if re.fullmatch(r"\s*([-*_]\s*){3,}", s):              # --- rule
                continue
            s = re.sub(r"^\s*#{1,6}\s*", "", s)                     # # heading
            s = re.sub(r"^(\s*)[*+]\s+", r"\1- ", s)                # * bullet -> - bullet
            out.append(_plain(s))
        if table:
            out += _table(table)
        text = "\n".join(out)
        return re.sub(r"\n{3,}", "\n\n", text).strip()
    except Exception:
        return str(answer)
