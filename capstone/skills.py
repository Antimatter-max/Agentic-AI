"""
skills.py - load skills/<name>/SKILL.md (Session 20).

The agent sees only each skill's NAME and DESCRIPTION in its system prompt. When it needs one,
it calls the load_skill tool and gets the full rules. The description decides when a skill is
used, so each one says when to use it AND when not to.
"""
import glob, os, re

HERE = os.path.dirname(os.path.abspath(__file__))


def load_skills(folder=os.path.join(HERE, "skills")):
    skills = {}
    for path in sorted(glob.glob(os.path.join(folder, "*", "SKILL.md"))):
        text = open(path, encoding="utf-8").read()
        m = re.match(r"---\s*\nname:\s*(.+?)\s*\ndescription:\s*(.+?)\s*\n---\s*\n(.*)", text, re.S)
        if m:
            skills[m.group(1)] = {"description": m.group(2), "body": m.group(3).strip()}
    return skills


SKILLS = load_skills()


def skills_menu():
    return ("Skills - these are NOT tools. Load one with the load_skill tool, e.g. load_skill(name=\"plan-trip\"), "
            "before you start:\n") + "\n".join(
        f"- {n}: {s['description']}" for n, s in SKILLS.items())


def load_skill(name: str):
    s = SKILLS.get(str(name or "").strip())
    if not s:
        return f"error: no skill named '{name}'. Choose from: {', '.join(SKILLS)}"
    return s["body"]


LOAD_SKILL_SCHEMA = {"type": "function", "function": {
    "name": "load_skill",
    "description": "Load the full rules of one skill from the skills menu. Call it first, once.",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}}
