<div align="center">
  <img width="130" alt="Aperture logo" src="app/omr/pages/img/logo.gif" />
</div>

# Aperture

Aperture is a web app for marking bubble-sheet exams. A professor designs the answer sheet, prints it, and uploads the finished exams as one scanned PDF. Aperture reads the bubbles, works out whose sheet is whose, marks it, and lists anything it isn't sure about so a person can check. Once the results are released, students can see their own marked sheet and ask for a re-grade.

It can also bring in courses and class lists from Canvas, and send the grades back.

This is based on a group project that a team of six finished in August 2026. [My part in it](#my-part-in-it) is further down, along with what has changed since.

![An exam's results. Question 1 has two bubbles filled in, so it's waiting for someone to check it.](docs/screenshots/results.png)

| The course page | A student's results on a phone |
| --- | --- |
| <img alt="Course page with grading progress, grades and re-grade requests" src="docs/screenshots/course.png" width="560"> | <img alt="Exam list and marked sheet on a phone" src="docs/screenshots/phone.png" width="330"> |

Everyone in the pictures is made up.

## How it works

![The parts of Aperture and how they talk to each other](docs/architecture.svg)

| Folder | What it is | Built with |
| --- | --- | --- |
| [app/frontend](app/frontend) | The website | Angular 21, nginx |
| [app/backend](app/backend) | The API: accounts, exams, grading, Canvas, emails | Python, FastAPI, SQLAlchemy, PostgreSQL |
| [app/omr](app/omr) | The scan reader | Go, OpenCV, SQLite |
| [tools/canvas](tools/canvas) | A local Canvas to test against | Docker |

When a professor uploads a scan:

1. The scan reader splits the PDF into pages, finds the printed marks near the edges of each one, and uses them to straighten it.
2. It measures how dark each bubble is and reports which ones are filled in, and how sure it is.
3. The API puts the letters and digits together into a name, a student number and an exam version, finds the student in the class list, and marks the answers with the key for that version.
4. A sheet goes on the review list if two bubbles are filled in for one question, if the version or the student can't be read, or if that student already has a result for the exam. An exam can't be released until the list is empty.

## My part in it

I worked on both the API and the website. These parts are mostly mine:

- set-up emails for accounts an admin creates and for students added from a class list, and invite links that expire
- the confirmation steps before risky actions like releasing grades, and the check that sends a second scan for the same student to the review list
- exporting an exam's results as a CSV file
- archiving old exam templates, and removing a student from a course
- the admin dashboard, the forgot-password page and the notifications page

I also built the first versions of the exam template builder, the answer key pages, manual grade corrections and the re-grade requests. Teammates extended those later, so a lot of that code is theirs now.

This copy has changed since the project ended. The site now works on phones, every sample sheet goes through the real scan reader, the admin dashboard shows real sign-ins, the packages are up to date, and the tests run on GitHub.

## Run it

You need Docker, Git and `make`. On Windows, use Git Bash.

```bash
make setup-dev   # creates app/.env.dev and fills in random passwords and keys
make dev-up      # builds and starts everything
make dev-seed    # adds a sample school with courses, scans and results
```

The first build takes a while, mostly because the scan reader needs OpenCV.

Open <http://localhost:4200> and sign in with the password `Password123!`:

| Account | What's there |
| --- | --- |
| `test.prof@example.com` | Three courses, with scans to review, statistics and re-grade requests |
| `taylor.morgan@example.com` | A student whose final exam has been marked |
| `admin@example.com` | The admin dashboard |

`make dev-down` stops it and keeps the data. [DEMO.md](DEMO.md) has a longer tour with files to upload, and [docs/commands.md](docs/commands.md) has the other commands, including how to run it on a server.

## Tests

There are about 1,000 tests for the API, 950 for the website, and a set for the scan reader. GitHub runs all of them on every push.

```bash
make test-backend
make test-frontend
make test-omr
```

## Licence

[AGPL-3.0](LICENSE), because the libraries that read and draw the PDFs use it.
