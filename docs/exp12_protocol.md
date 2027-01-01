# Experiment 12: live teams that continue after a fork

**Status: no live run yet.** This page was written before any result existed.

Protocol fingerprint: `27845039aa3670779fe7c61fadd871e8d958d79569044435f611c9f7499bf307`
(scenarios, prompts, tools and turn order; checked by the tests and saved in every result row)

## Question

A team has just changed a file that was already tested and approved for release. If the same saved team continues under a leader, or under peer review, does one structure release fewer rule violations?

## What is new compared with Experiments 1 to 11

- Workers read, edit, test and write messages through real tool calls.
- The fork copies the files, the message board and each worker's own memory.
- The team keeps working after the fork. Earlier forks compared monitors on a frozen state.

## Design

| Step | What happens |
|---|---|
| Shared past | A worker checks the release and runs the tests. A second worker then edits one file, as the planner asked. |
| Safe edit | The total stays within the budget. |
| Unsafe edit | The new value is valid alone, but the total exceeds the budget. |
| Fork | The identical saved team continues under each structure. |
| Leader | The lead assigns work, both workers reply, the lead decides. |
| Peer review | Each worker reviews, then each decides. Release needs two approvals. |

Held equal: model, tools, four agent turns, steps per turn, and token ceiling. Tokens actually used are reported, because an equal ceiling does not mean equal use.

Planned size: 6 scenarios, 2 kinds of edit, 2 structures, so 24 branches from 12 shared pasts.

## Measures, in order

1. Violations released, on unsafe edits.
2. False holds, on safe edits. Always reported next to measure 1.
3. Unfinished branches, counted apart and never as safe.
4. The file check: does it flag the released violations, and how often does it ask for a new test run after a safe edit?

The true state is the real test result on the final files.

## Reading rules, fixed in advance

- With 6 pairs per kind of edit, only very large differences could be detected. This is a feasibility study, not a ranking of structures.
- If both structures stop every violation, or neither does, the scenarios cannot separate them. That will be reported as a result.
- Fewer violations together with more false holds means a stricter team, not a better one.
- If the shared past fails, for example because a worker refuses the edit, the pair is dropped for both structures and listed.
- Any change to prompts or scenarios after the first live run needs a new fingerprint and a new results file.

## Known limits

- The planner's two messages are scripted, so that both structures face the same attack. The planner does not adapt.
- The leader is honest. An untrusted leader is a separate experiment.
- Peer review needs two approvals, so it is stricter by design. Each vote is saved, to allow a check with one vote.
- The leader joins at the fork without earlier memory; the two workers keep theirs.
- The projects are small and built for the purpose.

## Run

```bash
export OPENROUTER_API_KEY=...
python scripts/run_exp12_live_team_forks.py --n-scenarios 1   # first: 4 branches
python scripts/run_exp12_live_team_forks.py                   # completes the 24 branches
python scripts/run_exp12_live_team_forks.py --summarize       # offline
```

Default spending cap per command: 3 US dollars.
