# Portfolio matching implementation plan

> Execute inline using superpowers:executing-plans, task by task.

**Goal:** Match portfolio evidence to one saved job and save a reviewed result.

**Architecture:** A Python CLI loads the selected saved job and portfolio facts with stable evidence IDs. An agent skill produces a proposed project order, requirement mappings, and preparation questions. A save command validates the references and input snapshot before atomically publishing the approved result.

**Tech Stack:** Python 3 standard library, existing shortlist.py helpers, Markdown skills and BPMN.

**Spec:** docs/superpowers/specs/2026-12-09-portfolio-match-design.md

## Global constraints

The first demonstration uses examples/doordash/output-revised.json and the two approved project summaries. Preserve all unconfirmed contribution, Figma, AI, and user-testing details as open questions. The user reviews the proposed match. No credentials or external service is required to run the feature.

## Task 1 — Inputs and validation

Create portfolios/course-projects.json with projects containing id, name, summary, evidence, and questions. Evidence items contain id, text, and source; question items contain id and text. Use project behavior documented in the PS2/PS3 repositories as evidence. State that automated tests establish software behavior, while user testing remains unconfirmed. Do not manufacture Figma use, results, personal ownership, or the AI case study.

Create portfolio_match.py importing shortlist.simple_name, read_file, and save_record. Add load and save subcommands with positional posting ID, --version default output-revised.json, and --portfolio default course-projects.json. Save additionally takes a match name and approved JSON on stdin. Read only fixed subfolders using descriptor-relative O_NOFOLLOW directory access. Validate the saved review against input.txt and validate portfolio IDs, evidence IDs, source strings, and questions. Return a packet with job, portfolio, source filenames, and SHA256 hashes.

## Task 2 — Matching and saving

Create skills/match-portfolio/SKILL.md. Return the loaded packet unchanged plus project_order, mappings and preparation_questions. Project order contains each project once with a reason. Every required job qualification gets a mapping containing requirement_index (zero-based), requirement (exact text), status (supported, partial, gap), evidence references, and explanation. Evidence references contain project_id and evidence_id and must resolve to documented evidence. Partial and supported mappings need evidence; gaps have no evidence references. The agent explains the limitations of partial matches and gaps.

The save command validates all mappings against the freshly loaded packet. Reject changed sources, unknown or pending evidence, omitted requirements, duplicate indices or projects, invalid ranks, and invalid names. Reuse the existing atomic publication helper to create matches/<name>.json once. Include the open questions in the saved packet and ask preparation questions about the most important gaps. An all-gaps output remains valid.

Extend README.md with both CLI commands, schema, human review, source-change behavior, and duplicate-name behavior. Bind the portfolio load/save program steps and matching skill in workflow.bpmn, preserving IDs. Update the spec's implementation references and validate the diagram using layout.mjs, check-di.mjs, and bpmnlint.

## Task 3 — Tests and demonstration

Create test_portfolio_match.py with unittest and isolated temporary source folders. Verify real input loading, duplicate project/evidence IDs, malformed summaries, symlink/path rejection, unknown or pending evidence, missing/duplicate requirements, changed sources, duplicate saves, and all-gaps results. Run both Round 1 and Round 2 tests via python3 -m unittest discover.

Use the normal load CLI to prepare DoorDash plus both projects, then follow the matching skill to produce a proposed demo. Validate the draft and show its project order, support judgments and unresolved questions to the user. Save through the CLI only after the user approves the actual result, consistent with the workflow's human review step. Commit the implementation and offer the round record after implementation commits exist.
