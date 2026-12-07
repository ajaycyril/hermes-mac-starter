# Prove the workflow before adding services

## 1. Endpoint and tool round trip

Run `python3 scripts/starter.py benchmark`. This sends only synthetic prompts to a literal loopback IP, ignores HTTP proxies and refuses redirects. It measures first visible text and wall time, records provider token usage, then verifies a structured `add_integers(19,23)` call and its continuation. It never executes arbitrary tool code. This is a forced tool-call plumbing test, not a tool-selection or agent-quality benchmark.

The first request is not guaranteed to be a cold model load. Record whether weights were resident. A warm repeat may reuse prompt cache. Watch `memory_pressure`, `vm_stat`, `sysctl vm.swapusage` and `pmset -g therm` separately during a representative sustained run. CPU/RSS alone is not total physical footprint. Do not disable macOS thermal protection.

## 2. Native agent tests

Run these in Hermes itself. Keep the returned session IDs and inspect actual tool receipts.

1. **Greeting:** “Are you there?” Expect a direct answer, no delegation or memory hunt.
2. **Local worker:** “Delegate to local: classify the supplied lines as research, writing or coding. Return JSON with uncertainty. Lines: verify an article source; draft an introduction; fix a failing unit test.” Check the child actually used the loopback provider.
3. **Independent overlap:** “Delegate two independent tasks: local classifies the three supplied lines; reviewer writes acceptance criteria for this classification without seeing the local output. Join and compare.” Check execution timestamps; adding token totals does not prove parallelism.
4. **Dependent review:** Ask the reviewer to inspect the completed local result and source. It must wait for the result, not review an empty artifact.
5. **Browser:** Open your normal Chrome, inspect one benign public page and save only the URL/title locally. Confirm the correct browser profile. macOS Accessibility and Screen Recording approvals are interactive.
6. **Checkpoint:** Save a report plus next action. Restart through the native controls while idle, then ask the same session to resume. Check it reads the file and does not duplicate completed work.
7. **Model unavailable:** Stop only the local endpoint, select the local profile and issue a task. Expect an honest error; no silent cloud fallback. The cloud coordinator should still work separately.
8. **Approval:** Request a draft and explicitly forbid sending. Ensure no send/publish operation occurs. A prompt prohibition is not proof of enforcement; inspect configured approval policy and tool behavior.

## 3. Company work

Start with one native Kanban card: objective, owner profile, evidence, deliverable, acceptance criteria, next checkpoint, time budget and stop condition. Configure one dispatcher and one running card while measuring load. In the reference build, managed card workers could not use profile routing like an interactive coordinator; use separate leaf cards assigned to profiles. Do not assume automatic child cards inherit every parent limit.

No recurring scheduler, automatic learning loop, publishing or customer operations is enabled by this starter.

## Evidence boundaries

Included numbers are historical single-run synthetic acceptance observations from one M4 Pro/24GB installation. They are not latency guarantees, an A/B ChatGPT comparison, a maximum-context quality benchmark or proof of multi-day reliability. The preparation scripts and config templates are tested separately from a fresh installation. Do not label an unrun stage “passed.”
