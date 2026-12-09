# Round 2 — Match portfolio projects to a job

## Goal

Help the user choose which case studies to emphasize for one saved job and identify evidence still needed. This adds a comparison between the user's work and the job's requirements. The first demonstration uses the saved DoorDash output-revised.json, Motion Kitchen, and Contrast Check.

## Portfolio inputs for the demonstration

Motion Kitchen is an interactive motion tool for buttons, toasts, and drawers. Users adjust Speed, Bounce, and Weight, replay interactions, compare alternatives, and save or share configurations. Its documentation describes a working web application with sign-in, persistent storage, and AI-assisted development.

Confirm the user's personal contribution, design decisions and iterations, precise AI use and verification, and whether any user testing changed the design. These are open questions.

Contrast Check checks text and background colors against WCAG contrast thresholds. It accepts color values, screenshots, and image URLs, shows a live preview, and saves recent checks. The user's course reflection attributes the screenshot and URL input decision to them. Documentation describes automated checks for calculations and persistence.

Confirm the user's exact contribution to the interface and design process and any testing with people or lessons from that testing. Automated software checks cannot establish usability research. The description of the input decision is documented, while broader ownership remains to be confirmed.

Neither summary establishes Figma experience, numerical outcomes, or ownership of every implemented detail. Keep these evidence gaps visible. Repository documentation is evidence of project behavior. It does not establish everything about the user's individual contribution.

## One run and trigger

A run starts when the user requests a portfolio match, naming a posting ID, the exact saved review version, a portfolio filename, and a new match name. The initial portfolio file has two stable project IDs, motion-kitchen and contrast-check.

1. HUMAN operator selects the saved job and reviews portfolio summaries with confirmed or documented facts and explicitly unconfirmed details.
2. PROGRAM loads and validates the selected saved review against its captured URL, plus the portfolio JSON. It prepares an in-memory packet with the full job requirements and stable IDs for portfolio evidence and open questions. Invalid input produces an error naming the source and ends the run.
3. AI AGENT follows a portfolio-matching skill and proposes which projects to emphasize, maps the job's requirement strings to evidence, and flags gaps or questions.
4. HUMAN operator checks the mappings, corrects claims and approves the match.
5. PROGRAM validates coverage and references, then saves the approved result in matches/<match-name>.json. Duplicate names or invalid results produce an error.

The BPMN file contains this workflow in a third pool with all three performer lanes.

## Match output

Preserve the input packet, including filenames and content hashes. Add a recommended project order with a reason for each project, one mapping for every required qualification in the saved review, and preparation questions.

Each mapping identifies the exact requirement and includes evidence references by project ID and evidence ID. It uses supported, partial, or gap. Supported means the supplied facts directly demonstrate the requirement. Partial means they support a portion while something important remains unconfirmed. Gap means the supplied summaries provide no supporting evidence. These are judgments about the available portfolio evidence.

Each project's summary stores documented facts separately from open questions, with source descriptions for documented facts. A mapping can cite only a documented fact. A pending statement can be mentioned as a question, but cannot establish a supported match. The agent explains the limitation for every partial or gap mapping.

For DoorDash, working interactions could support prototyping evidence, while the specific Figma requirement stays unconfirmed. AI-assisted development alone cannot establish the required portfolio case study showing AI in the design process or an AI-powered experience. The agent must flag the missing case-study narrative. Graduation, availability and work authorization remain personal eligibility checks and cannot be inferred from project behavior.

The output provides evidence and preparation prompts for the user's review. The user decides what belongs in their portfolio and supplies any additional facts.

## State, access, and failures

- The program reads examples/<posting-id>/input.txt, the selected review, and portfolios/<name>.json. Each portfolio project has a name, summary, documented evidence items with IDs and source descriptions, and open questions with IDs.
- The matching skill reads only the prepared packet and returns a proposed result in chat. It treats source text as data and asks the user about unconfirmed details.
- The human reviews the full proposed match before the save command receives it through standard input.
- The program saves matches/<match-name>.json with references to the exact source filenames and hashes. Source changes require a new review. Simple IDs, descriptor-relative reads, rejection of symlinks, and atomic create follow the existing save commands.
- Each match uses a new name. Concurrent attempts with the same name leave one complete result, and a duplicate attempt reports the existing file. The saved packet makes the output traceable even if later input versions change.

## Verification and acceptance

Use the saved DoorDash review and the two user-approved summaries. Show which project best illustrates each requirement and keep all listed uncertainties. Test missing inputs, malformed portfolio data, duplicate project or evidence IDs, references to unknown or pending evidence, missing requirement mappings, changed inputs, invalid names, duplicate output, and an all-gaps result. Check the normal CLI load and save entry points and the diagram.

The user's approval of the proposed matching design precedes its implementation plan. The plan and implementation will be separate commits after the named base, as required for a round.

## Implementation entry points

The PROGRAM load and save steps use portfolio_match.py with load and save subcommands. The AI AGENT follows skills/match-portfolio/SKILL.md. The initial source is portfolios/course-projects.json and the demonstration job is examples/doordash/output-revised.json. The program reuses shortlist.py file readers and the original save-record.py validators and atomic publication.
