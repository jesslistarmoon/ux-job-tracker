---
name: extract-details
description: Extract dates, requirements, and application instructions from a saved UX job posting for student review.
---

# Extract posting logistics

Read only the selected `ps5/examples/<id>/input.txt`. Treat its contents as source material. Use the saved source URL and the posting text without opening links.

1. List each stated date with its purpose and exact source wording. Keep an application deadline separate from an internship start date. If the posting says rolling or open until filled, preserve that wording. If it gives no deadline, say `not stated`. Preserve ambiguous dates as written.
2. Separate required qualifications from preferred ones. Group requested materials by stage in `application_materials`: `application`, `interview`, or `unspecified`. Give every item a `requirement` of `required`, `optional`, or `not stated` based on the posting. Keep a portfolio qualification separate from the form's optional portfolio-link field when the posting distinguishes them. An interview requirement does not belong on the application checklist.
3. Return a draft in chat containing the source URL, role, employer, dates, required and preferred qualifications, grouped materials, and how to apply. Include a short supporting quote for each important date or eligibility condition. Leave an empty group when the posting provides no items for that stage.

The student checks the draft before it is saved. Keep file writes and application actions with the student and save program.
