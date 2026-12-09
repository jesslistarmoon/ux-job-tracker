# Round 1 — Compare jobs and build a shortlist

## Goal

Compare several saved posting reviews and suggest which jobs deserve attention first. The user can see the reasons and change the order. This adds a decision across jobs to the base's review of one posting at a time.

## One run and trigger

A run starts when the user requests a shortlist and chooses a batch name and an output filename. The initial demonstration uses output-revised.json, which exists for all ten captured postings. The command selects that exact filename from each posting folder. Missing, malformed, or incomplete records produce an error naming the posting, so the user can fix the selection and retry. An empty batch also fails with an explanation.

## Steps and performers

1. HUMAN operator chooses the saved output version and the batch name.
2. PROGRAM loads the selected version of each posting from examples/, checks records against the existing save-record validation, and prepares an in-memory batch with posting IDs, source URLs, fit, eligibility, status, and the details needed to compare them. Loading problems end the run with an error and create no batch file.
3. AI AGENT follows a new compare-postings skill. It reads the prepared batch and criteria.md, then returns a draft shortlist in chat.
4. HUMAN operator checks the reasons, adjusts the ordering or notes, and approves the list.
5. PROGRAM validates and saves the approved shortlist, including which reviewed file each entry came from. Invalid results or an existing batch name produce an error while preserving prior evidence.

## Comparison rules

The agent puts known-ineligible postings in a separate excluded section with their reasons, and keeps user-skipped postings out of the suggested shortlist. For the remaining jobs, it weighs the user's preferences for full-time entry-level product design, B2B SaaS and complex software, preferred locations, and summer 2027 timing. It may recommend a job with uncertain eligibility, but must flag what needs checking. It cannot invent a match, start date, qualification, or deadline from missing data.

Every selected posting appears exactly once in the proposed ordering or exclusions. The agent gives each recommended posting a rank, job-specific reasons, and checks needed before applying. Rank is a comparison within this captured batch. The source copies remain dated snapshots and the reviewer checks live availability before acting.

## Data and access

- Existing examples/<id>/input.txt and the selected output file remain inputs to the run. The loader has read access and the comparison skill reads the prepared batch and criteria.md.
- The batch stays in memory and chat until human review. An approved record is passed to the save command through standard input.
- The save command creates shortlists/<batch-name>.json using a complete temporary file and atomic publication. It rejects duplicate names and path traversal.
- Each record stores the selected posting IDs and exact reviewed filenames, an ordered list, exclusions, and reasons. The save program confirms full coverage, unique IDs, known source records, and consecutive ranks.
- The agent returns its draft in chat. The human chooses when to save and whether to take any application action.

The BPMN diagram has a second pool for this batch workflow, with HUMAN operator, AI AGENT, and PROGRAM lanes. It shares the existing examples folder with the single-posting workflow and adds a shortlists folder as persistent state.

## Verification

Use all ten saved revised reviews as the demonstration batch. Verify that each appears exactly once, known-ineligible jobs are excluded, and ranking reasons refer to captured information. Check malformed input, missing selected versions, invalid or duplicate IDs, incomplete coverage, duplicate saves, and compatibility with the base's original output format. Confirm that an empty eligible shortlist is a valid saved result when all jobs are excluded.

## Implementation entry points

The PROGRAM load and save steps use shortlist.py. Run python3 shortlist.py load --version output-revised.json, then pass the approved JSON to python3 shortlist.py save <batch-name> --version output-revised.json through standard input. The AI AGENT step follows skills/compare-postings/SKILL.md. The program reuses save-record.py for record validation and atomic output publication. Source hashes and the criteria hash ensure that the saved decision matches the batch the user reviewed.
