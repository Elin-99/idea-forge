# Idea Forge

> Turn a vague idea into **one usable thing**, and leave behind an execution checklist any AI can pick up and run.

[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)

An open-source Agent Skill. Works with Claude Code, WorkBuddy, Cursor, and any runtime supporting the Agent Skills spec.

中文文档见 [README.md](README.md)（主文档）。

---

## The problem

Most "help me think through this idea" conversations end with a pile of good questions and options. You got *inspiration*, not something you can build from.

Idea Forge takes a different route: **it works around a Requirements Snapshot, not around the conversation.**

- Conversations break, models change — the snapshot must be pasteable into any AI to continue
- Ideas change — step IDs only increase, never renumber; changes route through the checklist, not a rewrite
- AI drifts — every step carries its own input, actions, acceptance criteria, and boundary, so a fresh AI can start cold

---

## Core mechanism

### 1. Four-action loop

```
Pile → Widen → Absorb → Walk-through → (Deliver)
```

| Action | What it does | Key constraint |
|--------|--------------|----------------|
| **Pile** | Split input into main line / side lines / noise | If it's really two projects, say so — don't interrogate them together |
| **Widen** | One page: judgment + unexpected angles + tiered questions + risks + snapshot | ≤1200 characters, hard cap |
| **Absorb** | Write answers back to snapshot, surface hidden contradictions | Don't interrogate forever — there's a convergence push |
| **Walk-through** | "After this, how do I actually use it? Which step jams?" | Completion marker must be observable |

### 2. Requirements Snapshot (the single source of state)

```
# 需求快照 · <Idea Name>
Version: v2 | Status: converged
## One-line purpose   ← after this, what becomes usable
## Artifact type      ← prompt / skill / spec / protocol / checklist / direct output
## Decisions made     ← each with a rationale
## Open questions     ← decisive (≤3) / skippable
## Explicitly not doing
## Completion marker  ← observable, independently checkable in 5 minutes
## Parking lot        ← good ideas that don't block convergence
```

### 3. Execution checklist (the skeleton for AI)

The checklist has **two readers**: humans read the overview to judge direction and blockers; AI reads the step details and starts working.

Every step must be self-contained:

```markdown
### S3 · Fill in note text row by row

- **Purpose**: land the first batch of raw data in the table
- **Input**: the 10 note segments in `notes.txt`
- **Actions**:
  1. Read segment 1 from `notes.txt`, write it to row 2 of the table
  2. Split it into title / page / note-text columns by the same rule
  3. Repeat until all 10 segments fill rows 2–11
- **Output**: the "note text" column of rows 2–11 has content
- **Acceptance**: non-empty cell count = 10, each row matches notes.txt one-to-one with no offset
- **Boundary**: do not write the summary column; do not fill in pages the user never wrote
- **Depends on**: S1, S2
- **Status**: todo
```

**Test**: hand a single step to an AI that has never seen the conversation. Can it start? If not, the step isn't cut cleanly.

### 4. Three change-resistance rules

1. **Step IDs only increase, never renumber** — insert as `S2.1`; deleted steps keep their row marked `revoked`
2. **Low coupling between steps** — deleting or moving any one step leaves the rest valid
3. **All changes route through the checklist** — recorded in the changelog with which step, why, and what downstream steps are affected

---

## Install

```bash
git clone https://github.com/<your-username>/idea-forge.git \
  ~/.claude/skills/idea-forge
```

Layout after install:

```
idea-forge/
├── SKILL.md              # required, main flow
├── references/           # detailed specs, loaded on demand
├── assets/               # blank copy-paste templates
├── scripts/              # delivery validator
├── samples/              # complete example delivery
└── tests/                # test cases and acceptance criteria
```

### Personalization

Defaults live in `references/default-preferences.md`. To customize:

```bash
cp assets/user-profile.template.md references/user-profile.local.md
```

Edit it. `user-profile.local.md` is gitignored and never committed.

---

## Delivery validation

The rules aren't just for humans — they're executable:

```bash
python scripts/validate_delivery.py samples/
```

```
=== samples/checklist-example.md  [checklist] ===
  Summary: 76 passed / 0 warnings / 0 failures
```

The validator catches: step count out of range, vague acceptance criteria ("quality is good"), empty boundaries, too few actions, duplicate IDs, non-portable phrasing ("as mentioned above"), missing snapshot fields, leftover placeholders in artifacts.

---

## Design trade-offs

**Why not a questionnaire?** Judgment first, choices second. Neutral enumeration is an explicit anti-pattern — the user wants someone who's already thought it through, not a table.

**Why forbid artifacts before "that'll do"?** Producing artifacts during clarification freezes wrong assumptions, and clarification is far cheaper than rework.

**Why is the checklist mandatory, not an optional artifact type?** The snapshot answers *what*; the checklist answers *in what order, to what degree of done*. Without it, the artifact is just prose.

**Why must every step state a boundary?** Scope creep is the most common failure mode in AI execution. Writing "what this step does NOT do" is cheaper than post-hoc rework.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). After changing `SKILL.md`, run the regression:

```bash
python scripts/validate_delivery.py samples/
```

---

## License

MIT © Idea Forge contributors
