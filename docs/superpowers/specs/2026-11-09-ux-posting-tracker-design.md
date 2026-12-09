# UX posting tracker initial design

The tracker helps me decide which UX internships and early-career UX jobs to pursue. One run reviews one posting. I’ll collect at least ten real postings by browsing company career pages and other sources that permit manual capture. I’ll look for variety in seniority, eligibility, and how deadlines are stated.

## Design choice

Use manual capture and review around two agent skills. Manual capture lets me choose relevant postings and avoids needing account access or scraping. A single agent pass would be simpler to invoke, but separating fit from logistics makes it easier to tell which instructions need to change when the results are wrong. The human makes the final decision. A small local program will validate and save the reviewed result.

## One run

1. **Human — capture posting.** When I find a posting I want to screen, I assign a new ID, save the URL and relevant visible text as `ps5/examples/<id>/input.txt`, and start the run. I use a short `ps5/criteria.md` with my role preferences and deal breakers. I include only criteria I am comfortable committing.
2. **Agent — assess fit.** Following `ps5/skills/assess-posting/SKILL.md`, the agent reads the selected input and criteria and rates job fit and eligibility separately, with evidence and uncertainties.
3. **Agent — extract logistics.** Following `ps5/skills/extract-details/SKILL.md`, the agent reads the same posting and returns stated dates, requirements, and application instructions. It groups materials by stage and labels which are required or optional when stated. Run this for every posting, including weak matches, so the evidence remains comparable.
4. **Human — review and choose status.** I compare both drafts with the posting, correct errors, and choose `apply`, `maybe`, or `skip`. The approved record contains the input URL, assessment, extracted details, and my status.
5. **Program — validate and save.** The local command `python3 ps5/save-record.py <id>` takes the approved record as JSON on standard input. It checks the required fields and status, confirms the URL matches the saved input, and saves `ps5/examples/<id>/output.json` only if that output does not already exist. For a rerun, `--revision <name>` saves `output-<name>.json` next to the original. On validation failure, a duplicate output, or an I/O error, it reports the reason and leaves the existing record intact. I can correct a failed run and retry.

## State and access

| State | Location | Readers and writers |
| --- | --- | --- |
| Screening criteria | `ps5/criteria.md` | I maintain it. The assessment skill reads it. |
| Captured posting | `ps5/examples/<id>/input.txt` | I create it. Both skills read it. I use it to verify the drafts, and the save program reads the source URL. |
| Drafts and approved record | Current conversation and the save command's standard input | Both skills return drafts in chat. I approve or edit the record and pass it to the program. |
| Reviewed result | `ps5/examples/<id>/output.json` or `output-<name>.json` in the same folder | Only the save program creates it. I read it to decide what to follow up on and to commit the input/output pair. |

Each posting has its own directory. The program allows only simple posting IDs and revision names, confines file access to that ID's directory, and refuses symlinked input paths. It validates the complete record before publishing it and uses an atomic create that fails if another run already saved the same output filename. This avoids competing updates to a shared tracker file. The agent needs read access to the selected input and criteria only. The skills call for no network requests, application submissions, or edits to files. These instructions are a scope boundary. Local file permissions and the program's path checks enforce the program's boundary.

## Class critique

The first runs should show whether the skills distinguish a missing deadline from a rolling one, and a required qualification from a preference. In class I want to test whether the reviewer has enough evidence to correct a weak fit assessment before saving it.
