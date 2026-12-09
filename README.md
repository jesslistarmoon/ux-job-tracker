# UX posting tracker

<!--
  Fill in each section below, and keep the three headings exactly as they are, in this order.
-->

## What it does

I use this tracker to screen UX internships and early-career jobs. I select a posting and save a local copy of the relevant details. An agent follows two skills to suggest how well the role fits my criteria and extract the application details. I check both drafts against the posting and choose `apply`, `maybe`, or `skip`. A local Python program validates and saves my reviewed record.

## How to run

From the root of a fresh clone on macOS or Linux, use Python 3. No packages are required.

1. Review `criteria.md` for the screening rules. Choose a unique lowercase posting ID with letters, digits, and separating hyphens. Create `examples/<id>/input.txt` with the source URL on the first line and the relevant posting details below it. Leave out personal information when preparing evidence to commit.
2. Ask the agent: “For posting ID <id>, follow `skills/assess-posting/SKILL.md` and then `skills/extract-details/SKILL.md`. Show me both drafts for review.”
3. Compare the drafts with the input. Give the agent any corrections and choose your status. Ask the agent to combine the reviewed information in this JSON format. Empty arrays are fine when the posting does not provide items. Use `not stated` for missing scalar details.

   ```json
   {
     "source_url": "https://example.com/jobs/ux-intern",
     "employer": "Example employer",
     "role": "UX Intern",
     "assessment": {
       "fit": "strong",
       "reason": "The role matches my interest in UX research and prototyping.",
       "evidence": "The role includes prototyping and usability testing.",
       "eligibility": "uncertain",
       "eligibility_reason": "The posting requires current enrollment and the timing needs checking.",
       "uncertainties": ["Whether I meet the enrollment requirement"]
     },
     "deadline": "not stated",
     "dates": [],
     "required": ["Current enrollment"],
     "preferred": [],
     "application_materials": {
       "application": [{"item": "Résumé", "requirement": "required"}],
       "interview": [],
       "unspecified": []
     },
     "how_to_apply": "Use the form on the employer's posting.",
     "status": "maybe"
   }
   ```

4. Save the reviewed JSON to a temporary file outside the repository and run:

   ```sh
   python3 save-record.py <id> < /path/to/reviewed-record.json
   ```

   Replace `<id>` with the posting ID. The command prints the output path or reports why it could not save. If validation failed, correct the record and try again. For a rerun, add `--revision revised` after the posting ID to save `output-revised.json` beside the original. Use a new revision name for each additional rerun. Each output path can be created only once.

## Where its data lives

| Data | Location | Access |
| --- | --- | --- |
| Screening criteria | `criteria.md` | I edit it and the assessment skill reads it. |
| Posting snapshot | `examples/<id>/input.txt` | I capture it. Both skills and I read it, and the program checks its source URL. |
| Drafts and review | Chat and the program's standard input | The agent drafts, I review, and the program receives the reviewed JSON. |
| Reviewed output | `examples/<id>/output.json` or `output-<revision>.json` in the same folder | Only the save program creates it. I read it and commit the input and output together. |

Each posting has its own folder. When two saves target the same output filename, only the first complete record becomes the output. The workflow starts when I choose a posting and can use a saved input after the laptop restarts.

## Compare jobs and build a shortlist

To compare the revised reviews, run this from the repository root.

```sh
python3 shortlist.py load --version output-revised.json
```

Ask the agent to follow `skills/compare-postings/SKILL.md` using that batch and `criteria.md`. It will propose an order, explain the tradeoffs, and list any eligibility checks. Review the suggestions and ask for corrections before approving. Each posting appears once in the ranking or the exclusions.

After you approve, have the agent preserve the loaded batch fields and add `ranked` and `excluded` arrays. A ranked item has `id`, an integer `rank`, a nonempty list of `reasons`, and a list of `checks`. An excluded item has `id` and a `reason`. For example, a ranked entry can be `{"id":"doordash","rank":1,"reasons":["Full-time new-grad design in a preferred city"],"checks":["Confirm summer start"]}`. Pass the complete approved JSON through standard input.

```sh
python3 shortlist.py save my-shortlist --version output-revised.json < /path/to/approved-shortlist.json
```

The saved result is `shortlists/my-shortlist.json`. Its source references include the exact review file and a content hash. If a review or your criteria changed, reload and review the comparison again. If the batch name already exists, use another name for a new run. To compare the original reviews, use `--version output.json` for both commands. Missing eligibility in older reviews is treated as uncertain.

The loader selects the exact version you specify for every captured posting. It reports any missing or invalid review and saves the batch only after the full result passes validation. Jobs already marked ineligible or skipped go in the exclusions. Your preference ranking and application choices remain human decisions.

Run the feature's regression checks with `python3 -m unittest discover -p test_shortlist.py`.

## Match portfolio projects to a job

The portfolio matching feature compares documented project evidence with one saved job. The included demonstration portfolio is `portfolios/course-projects.json`, containing Motion Kitchen and Contrast Check. Each project has a summary, evidence items with stable IDs and source descriptions, and questions that still need your confirmation.

Load the saved DoorDash review and portfolio from the repository root.

```sh
python3 portfolio_match.py load doordash
```

Ask the agent to follow `skills/match-portfolio/SKILL.md` with that packet. It will suggest which project to emphasize first and map every required qualification to evidence. Each mapping is supported, partial, or a gap. It keeps questions about your personal contribution, Figma experience, AI process, user testing, and outcomes visible.

Review the proposed result and approve or correct it. Then pass the full JSON through standard input.

```sh
python3 portfolio_match.py save doordash-demo doordash < /path/to/approved-match.json
```

The result is saved at `matches/doordash-demo.json`. Choose a new name for another run. Add `--version output.json` to use the original saved review, or `--portfolio other-projects.json` to select another file in `portfolios/`. Both load and save must use the same selections. If an input changes during review, reload and review the new packet.

The result preserves the packet and adds three fields. `project_order` lists every project with project_id, rank and reason. `mappings` covers every job.required item with requirement_index (zero-based), exact requirement text, status, evidence references containing project_id and evidence_id, and an explanation. `preparation_questions` is a list of questions for you. Only IDs in a project's documented evidence can support a mapping. Items in questions remain open. Evidence judgments come from the agent and your review; the program checks structure, complete coverage, valid references, and the unchanged input snapshot.

The loader reads the chosen input and review from `examples/` and one portfolio JSON from `portfolios/`. The agent receives the packet in chat. The save command writes one complete file under `matches/`. Its atomic publication prevents concurrent saves with the same name from replacing a result.

Run both rounds' regression checks with `python3 -m unittest discover`.
