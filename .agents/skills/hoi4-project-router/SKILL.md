---
name: hoi4-project-router
description: Use when working on the Nothing Wrong Hearts of Iron IV mod and deciding which project rules or HOI4 reference skill applies.
---

# Nothing Wrong project router

For leader, commander or advisor portraits, use `hoi4-portrait-creator/SKILL.md` before the general graphics workflow.

Use this router for every change to Nothing Wrong. Project instructions and the owner's latest direct request have priority over all imported references.

## Required context

1. Read the repository-root `AGENTS.md` and the relevant current document under `DESIGN/`.
2. Treat `NothingWrongMod/` as the only active game build. `HISTORY_WORKSPACE/` and archive documents are historical references, never replacement source files.
3. Do not edit `history/states/`, map IDs, provinces, owners, cores, controllers, state filenames, or capitals without an explicit map assignment. Preserve the approved state ID canon in `DESIGN/STATE_ID_CANON.md`.
4. Preserve the protected Russian focus prerequisites and political flags listed in `AGENTS.md` unless the owner explicitly requests changes to them.
5. Check `DESIGN/LORE_MIRA.md`, `DESIGN/FILE_LAYOUT.md` and the live source code. A proposal or old report is not proof that a mechanic exists.

## Selecting references

- Use `hoi4-system-model` for quantitative mechanics, inventories, logistics, recurring calculations and AI allocation. For engine lookup see `DESIGN/REFERENCE_LAB/MECHANICS/lookup.py`.
- Use `hoi4-reference-lab` to trace vanilla and mod sources or compare a reused focus ID. Start with `DESIGN/REFERENCE_LAB/README.md` and read only the relevant route.
- Use `hoi4-mechanic-lifecycle` for multi-step systems involving missions, votes, external responses, AI, changing governments or timed effects. Pair with the relevant specialist below.
- Project naming, map restrictions, approved lore and art rules apply to all imported templates, including BSM examples.
- For general HOI4 syntax and broad file-system coverage, start with `hoi4-modding/references/common-directory-index.md`, then open only the matching `*-template.md` and `modding-rules.md` sections.
- For focused work on national focuses, events, decisions, ideas, scripted effects/triggers, GUI, localisation, modifiers, variables, on_actions, GFX, or unit design, use the matching `hoi4-*-` specialist skill and its relevant references.
- Confirm commands, scopes, modifiers, equipment, technologies, and GUI fields against the active project or original game files for the target version. Imported references are leads, not authoritative engine validation.
- Preserve the project's Russian UTF-8 BOM localisation convention and existing vanilla-GFX policy.
- Follow the project's own backup, validation, and review rules. Do not blindly apply another skill's backup method if it conflicts with an explicit user instruction or the project's current workflow.

## Reporting

State whether a conclusion is based on source inspection, a static validator, a rendered interface, or an actual HOI4 run. Never describe static checks as an engine test.
