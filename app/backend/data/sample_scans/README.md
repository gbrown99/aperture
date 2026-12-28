# Sample exam scans

40 made-up scans for trying the upload by hand. They match the
`CS 130 - Computing Fundamentals` course that `make dev-seed` creates.

That course has about 200 students and no scans, so anything you upload is easy
to spot in the grade sheet. The first 20 students each have two files, one for
each kind of answer sheet:

- `custom_*` goes with the Fundamentals Midterm
- `standard_*` goes with the Fundamentals Final Exam

The names, student numbers and answers are all invented.

## How to use them

1. Run `make dev-seed` if you haven't already.
2. Sign in as `test.prof@example.com` with `Password123!` and open
   `CS 130 - Computing Fundamentals`.
3. Upload a file to the matching exam.
4. The result should line up with the student in the table below.

Start with `showcase00`. It's a clean 216 DPI scan with dark marks, so it shows
whether everything is working before you try the harder ones.

## What's in each file

Both of a student's files use the same settings. Darkness runs from 0 (faint) to
1 (solid). "Back first" means the back page was scanned before the front, which
the scanner should put right by itself.

| # | Name | Student number | DPI | Darkness | Page order |
|---|---|---|---|---|---|
| 00 | Olivia Nguyen | 90000000 | 216 | 1.00 | normal |
| 01 | Noah Bowen | 90000001 | 207 | 0.37 | normal |
| 02 | Emma Young | 90000002 | 188 | 0.71 | normal |
| 03 | Liam Smith | 90000003 | 181 | 0.38 | normal |
| 04 | Ava Wilson | 90000004 | 191 | 0.76 | normal |
| 05 | William King | 90000005 | 317 | 0.85 | normal |
| 06 | Sophia Kim | 90000006 | 316 | 0.85 | back first |
| 07 | James Ahmed | 90000007 | 306 | 0.70 | back first |
| 08 | Isabella Wright | 90000008 | 280 | 0.38 | normal |
| 09 | Benjamin Singh | 90000009 | 237 | 0.79 | normal |
| 10 | Mia Davis | 90000010 | 314 | 0.29 | normal |
| 11 | Lucas Scott | 90000011 | 266 | 0.42 | normal |
| 12 | Charlotte Martin | 90000012 | 314 | 0.40 | back first |
| 13 | Henry Clark | 90000013 | 283 | 0.68 | normal |
| 14 | Amelia Green | 90000014 | 233 | 0.70 | normal |
| 15 | Alexander Johnson | 90000015 | 317 | 0.39 | normal |
| 16 | Harper Lewis | 90000016 | 205 | 0.54 | normal |
| 17 | Michael Baker | 90000017 | 253 | 0.92 | normal |
| 18 | Evelyn Lee | 90000018 | 310 | 0.44 | back first |
| 19 | Ethan Walker | 90000019 | 171 | 0.73 | back first |

`students.csv` is the course's full roster. You can use it to try the roster
import.

## Making them again

From the backend container:

```bash
python scripts/generate_extended_test_scans.py --output-dir ./data/sample_scans
```

It uses a fixed random seed, so you get the same files each time. You only need
to do this if the students or exam layouts in `seed.py` change.
