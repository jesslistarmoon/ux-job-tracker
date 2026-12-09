# UX posting tracker

<!--
  Fill in each section below, and keep the three headings exactly as they are, in this order.
-->

## What it does

I use this tracker to screen UX internships and early-career jobs. I select a posting and save a local copy of the relevant details. An agent follows two skills to suggest how well the role fits my criteria and extract the application details. I check both drafts against the posting and choose `apply`, `maybe`, or `skip`. A local Python program validates and saves my reviewed record.

## How to run

From the root of a fresh clone on macOS or Linux, use Python 3. No packages are required.

1. Review `ps5/criteria.md` for the screening rules. Choose a unique lowercase posting ID with letters, digits, and separating hyphens. Create `ps5/examples/<id>/input.txt` with the source URL on the first line and the relevant posting details below it. Leave out personal information when preparing evidence to commit.
2. Ask the agent: “For posting ID <id>, follow `ps5/skills/assess-posting/SKILL.md` and then `ps5/skills/extract-details/SKILL.md`. Show me both drafts for review.”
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
   python3 ps5/save-record.py <id> < /path/to/reviewed-record.json
   ```

   Replace `<id>` with the posting ID. The command prints the output path or reports why it could not save. If validation failed, correct the record and try again. For a rerun, add `--revision revised` after the posting ID to save `output-revised.json` beside the original. Use a new revision name for each additional rerun. Each output path can be created only once.

## Where its data lives

| Data | Location | Access |
| --- | --- | --- |
| Screening criteria | `ps5/criteria.md` | I edit it and the assessment skill reads it. |
| Posting snapshot | `ps5/examples/<id>/input.txt` | I capture it. Both skills and I read it, and the program checks its source URL. |
| Drafts and review | Chat and the program's standard input | The agent drafts, I review, and the program receives the reviewed JSON. |
| Reviewed output | `ps5/examples/<id>/output.json` or `output-<revision>.json` in the same folder | Only the save program creates it. I read it and commit the input and output together. |

Each posting has its own folder. When two saves target the same output filename, only the first complete record becomes the output. The workflow starts when I choose a posting and can use a saved input after the laptop restarts.
