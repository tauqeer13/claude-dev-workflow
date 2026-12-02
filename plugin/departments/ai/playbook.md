# AI features playbook

Applies to: features that call a language model, agents, tool or MCP calls, retrieval, prompt
changes and model upgrades. Runs on: `dev-workflow:builder`; a change to what an agent may do
is reviewed with the security pass.

Checklist:
1. Content from users, documents or the web is data, never instructions: keep it apart from
   the system prompt and do not let it choose tools or targets.
2. Tools get the least permission they need; actions that spend money, delete or send outside
   ask a person first.
3. Keep a small evaluation set of real cases with expected results; run it before and after
   every prompt or model change and record the scores.
4. Validate model output against a schema before acting on it; handle refusal, timeout and
   malformed output.
5. Log each call's model, tokens, latency and cost, without logging personal data.
6. Pin the model version; an upgrade is its own task with the evaluation run.

Done when: the evaluation set passes at or above the last score, failure handling has tests,
and cost per call is recorded.
