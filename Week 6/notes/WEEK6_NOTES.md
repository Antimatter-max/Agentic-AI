# Week 6 notes - supervisors, tracing, crews, MCP, n8n and the desk

Same set-up as Week 5: `EMBED_PROVIDER=local` (sentence-transformers) because Groq has no
embeddings, and `NO_APP=1` skips the Gradio window for terminal-only runs. The course code
uses `FastMCP` from **mcp 1.x**, so install `"mcp<2"` (2.x renamed it).

## Session 17 - one supervisor, many specialists
- `09_supervisor.py`: `choose_specialist` asks the model for exactly one word from `ROUTES`,
  and anything it cannot match falls back to a safe default instead of crashing.
  The graph is supervise -> (warranty | technical) -> END.
- `10_tracing.py`: `@traceable` on the model call and the search, `trace_config` names the run
  and tags it. `YOUR_NAME` is read from the `STUDENT_NAME` env var (default `student`) so my
  name never goes to LangSmith unless I set it. `REWRITES` starts empty.
  > Fill in from the live run: the LangSmith trace link, and the slowest step in it.

## Session 18 - crews and patterns (course stand-in for CrewAI)
- `11_crew.py`: writer goal + backstory, `expected_output`, and `context=[research_task]` so the
  writer only sees the researcher's notes.
- `12_patterns.py`: fan-out with three tasks, then a judge whose `expected_output` ends with a
  `CHOSEN:` line, with `context=fan`.
  **Who decided which specialist answered?** In the sequential crew, I did (the order is in the
  code). In the manager pattern, the manager model did, which is more flexible and harder to test.

## Session 19 - MCP and n8n
- `13_mcp_server.py`: both tools registered with `@mcp.tool`, docstrings that say when to use
  them, `top_k=3` default clamped to 1-5. `--check` passes 5/5.
- `14_mcp_agent.py`: schemas come from the server (`tool_schemas`), so the agent never hard-codes
  them; `run_tool` turns any server error into a sentence. Rules: results are data.
- `15_two_servers.py`: `build_owners` maps each tool to its server and warns on a duplicate name
  (the second server would silently win otherwise). Each call is traced as "mcp call" with the
  server in `run.metadata`.
- `16_n8n_tool.py`: payload is exactly `order_id`, `reason`, `question`. A failed post returns
  `ESCALATION FAILED: ...`, and `FAILURE_RULE` forbids telling the customer a human was notified.
  All 4 result checks pass against the local stand-in (course stand-in for n8n, as approved).
  Set `N8N_WEBHOOK_URL` to prove a real workflow.

## Session 20 - the desk and measuring it
- `17_the_desk.py`: three real destinations. `route()` sends anything unknown to `escalate`:
  if we do not know what a question is, a person should see it. The escalate node tells the
  truth when n8n is down ("nothing has been logged yet") instead of promising a call-back.
- `18_measure.py`: `routed_right` (no expected route = pass, otherwise the last step of the path),
  `is_grounded` ("I don't know" and a citation-free hand-off count as grounded; otherwise every
  cited id must be in the search results), `escalated_right` (escalated == must_escalate).
  Live run (Groq gpt-oss-120b, stand-in embeddings): **routing 5/6, grounded 5/6, escalation 5/6**,
  4.7 s for all six. Verdict: do not ship. Re-run with local embeddings and the bracket fix:
  **routing 5/6, grounded 6/6, escalation 5/6**, 5.8 s. G6 is still sent to warranty.
  - G6 ("asked twice ... been ignored") went to warranty, so it was neither routed nor escalated
    right: the supervisor saw "warranty" and missed the complaint. Fix I would make: a code rule
    before the model ("asked twice", "ignored", "complaint" -> escalate), as the capstone does.
  - G1 was marked not grounded because gpt-oss cites with 【id】 brackets, not [id]. That was a
    grader bug: `is_grounded` (and Week 5 `cited_ids`) now accept both.
  - G5 passed as an abstention but replied "I don't know. Two sentences.": the style line of the
    prompt leaked into the answer. The rule should say "otherwise answer in at most two sentences".

**Would I ship it?** Only if escalation is 6/6: routing and grounding mistakes are visible.
**Which failure would a customer notice first, and which would we never find out about?**
A wrong route is noticed first: the customer gets an answer to a different question. A missed
escalation is the silent one: the agent answers confidently, nobody is told, and nothing in
the logs looks wrong. That is why `escalated_right` is the check I would gate a release on.

## Applied to my project
The capstone uses the same shapes: `roles.py` is the supervisor (planner, researcher, booker)
with a JSON hand-off and a fence on `book_item`; `mcp_trip_server.py` serves the flight and
hotel tools; `tracing.py` wraps runs with `@traceable` (a no-op without a LangSmith key);
`skills/` holds SKILL.md files loaded on demand.
