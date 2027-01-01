# Nassaurus Studio v24 — Stage 76: Character Action Execution Coordinator

## Scope
Adds a renderer-neutral lifecycle ledger for goal-driven action intents. Each
action is tracked as queued, blocked, running, succeeded, failed, or cancelled.
Transitions are validated and timestamps must be monotonic.

## Coordination
- An eligible action begins queued; actions waiting only on prerequisites begin blocked.
- Starting an action requires every prerequisite to have succeeded.
- Completing a prerequisite automatically queues statically eligible dependants.
- Running actions can succeed, fail, or be cancelled.
- Failed actions can be re-queued for an authored retry; terminal succeeded/cancelled
  actions cannot be restarted.
- A detached manifest reports per-status counts and action state.

## Boundaries
This is a state coordinator, not an executor. It does not call action handlers,
move characters, animate, retry automatically, infer new goals, or modify the
existing render/production/publishing pipeline. A host runtime must explicitly
request and perform any real-world or scene action.
