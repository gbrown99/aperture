# Demo guide

Run commands from the repository root.

## Start and reset

```bash
make demo-up      # start, seed, generate uploads, and check both apps
make demo-data    # rebuild only the ignored upload files
make demo-check   # verify the OMR and Canvas stacks
make demo-status  # show both stacks
make demo-down    # stop both stacks without deleting data
```

You can run `make demo-up` again at any time and it keeps the work you've done.
Use a full reset when you want the empty accounts and student requests back in
their original state:

```bash
make dev-db-clear
make canvas-reset
make canvas-setup
make demo-up
```

The reset deletes everything in both apps, and setting Canvas up again takes a
while, so do it well before you need it.

Generated upload files live under
`app/backend/data/demo_flows/` and are Git-ignored.

## Links

| Application | URL |
| --- | --- |
| Aperture | <http://localhost:4200> |
| Canvas | <http://localhost:6700> |
| Backend API documentation | <http://localhost:8000/docs> |

Every seeded OMR and Canvas account uses `Password123!`.

## Demo entry points

| Flow | Login | Starting state |
| --- | --- | --- |
| Empty professor / Canvas | `empty.prof@example.com` | Starts empty and represents the same professor in both systems |
| Seeded professor | `test.prof@example.com` | Complete courses, exams, scans, analytics, and review states |
| Student results after an upload | `james.ahmed@example.com` | Included in the manual roster and student-scan batch |
| Student results already released | `jordan.lee@example.com` | Separate released result with no existing review request |
| Canvas invitation | `jules.b@example.com` | Canvas-only student, pending after CS 110 import |
| Administrator | `admin@example.com` | Site-wide administration |
| Canvas professor | `empty.prof@example.com` | Owns the local Canvas demonstration courses |

Each flow has its own account, so trying one doesn't change another. The empty
professor uses the same email in both apps.

## Flow data

### 1. Empty professor

Use `01-empty-professor/` when demonstrating the full manual workflow. It
contains:

- `roster-100.csv`: 20 existing OMR accounts and 80 pending students. Three
  first names occur twice, three occur three times, the remaining 85 occur
  once, and all 100 last names are unique. Emails use the visible student's
  name in `first.last@example.com` form.
- `default-10-a-e/`: a standard 10-question A–E template with answer keys and
  one nine-sheet student batch.
- `mixed-15-a-k/`: the sectioned 15-question A–K/T–F template, marked and
  unmarked answer-key options, and one nine-sheet student batch.

Each normal student batch contains eight clean version A/B sheets plus a ninth
Version A sheet with a double-bubbled answer. One upload therefore
demonstrates both automatic processing and the review-required path.

The default option is:

- Name: `Default Exam (10 Questions A-E)`
- Versions: 2
- One `Multiple Choice` section, questions 1–10, options A–E

The mixed option is:

- Name: `Mixed-Format Exam (15 Questions A-K)`
- Versions: 2
- Section 1: `Multiple Choice`, questions 1–10, options A–K
- Section 2: `True or False`, questions 11–15, options T/F

### 2. Seeded professor

The seeded professor can start at any checkpoint:

- **CS 220 — Quiz 1:** registered template, answer key not defined.
- **CS 220 — Midterm Exam:** completed, review-required, and failed scans;
  intentionally unreleased.
- **CS 220 — Final Exam:** released grades and mixed regrade-request states.
- **CS 340 — Database Systems Final Exam:** 24 questions, three versions,
  and analytics scenarios for difficulty, discrimination, and distractors.
- **CS 130 — Default 10-Question Upload Exam:** A–E template, both answer
  keys, 200 enrolled students, and no scans.
- **CS 130 — Mixed 15-Question Upload Exam:** A–K/T–F template, both answer
  keys, 200 enrolled students, and no scans.
- Archived offerings and the standard 100-question sheet remain available for
  comparison, archive, and large-template demonstrations.

Use the matching `02-seeded-professor/default-10-a-e/` or
`02-seeded-professor/mixed-15-a-k/` files on those exams. Each option includes
answer keys and a single clean-plus-review student batch.

### 3. Canvas from scratch

The local Canvas **CS 110 — Introduction to Programming** course has 100
students. Importing it links ten existing OMR users and leaves 90 pending.
The OMR course itself is not pre-imported. Like the CSV roster, it has a few repeated
first names, 100 unique last names and name-based email addresses.

Use `03-canvas-from-scratch/` after connecting `empty.prof@example.com` to
Canvas. Both template folders contain answer keys and a six-sheet batch with
five clean, uniquely linked students and Ethan Nguyen's review-required sheet.
Four additional linked students remain available as backups.

### 4. Student results and regrade

Taylor and Jordan are enrolled in **CS 220 — Data Structures** and each has
a released **Final Exam** result without a seeded regrade request. These flows
need no upload file.

### 5. Canvas invitation and claiming

After importing CS 110, Jules (`33333333`) remains a pending roster entry.
Invite Jules individually so the other pending test addresses are not
emailed. Each template folder under `05-canvas-invitation/` contains
`jules-b-scan.pdf` for use after the account is claimed.

## Other seeded accounts

- `test.coprof@example.com`: promoted co-professor permissions.
- `dana.whitlock@example.com`, `casey.marlowe@example.com`, and
  `robin.ashford@example.com`: existing student and scan-review scenarios.
- `admin@canvas.test`: local Canvas administrator.
