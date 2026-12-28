"""The made-up school that seed.py builds: people, courses, exams and answer sheets.

Every address uses example.com and every name and student number is invented.
"""

import string
from collections.abc import Mapping
from dataclasses import dataclass, field

from constants.blueprints import STANDARD_100_BLUEPRINT, STANDARD_100_QUESTION_CONFIG
from demo_config import (
    CANVAS_LINKED_STUDENTS,
    DEFAULT_DEMO_QUESTION_CONFIG,
    DEFAULT_DEMO_SECTIONS,
    DEFAULT_DEMO_TEMPLATE_NAME,
    DEMO_ADDITIONAL_FIRST_NAMES,
    DEMO_ADDITIONAL_LAST_NAMES,
    DEMO_QUESTION_CONFIG,
    DEMO_SECTIONS,
    DEMO_TEMPLATE_NAME,
    demo_email,
    unique_names,
)
from models.user import UserRole
from schemas.exam_templates import default_template_sections

DEFAULT_PASSWORD = "Password123!"

# ---------------------------------------------------------------------------
# People
# ---------------------------------------------------------------------------


def _person(first: str, last: str, email: str, role: UserRole, number: str | None = None) -> dict:
    return {
        "first_name": first,
        "last_name": last,
        "email": email,
        "role": role,
        "student_number": number,
    }


def _students(*people: tuple[str, str, str, str]) -> list[dict]:
    return [
        _person(first, last, email, UserRole.STUDENT, number)
        for first, last, email, number in people
    ]


# 18 students for the statistics course, six for each version of its exam.
_STATS_NAMES = """
    Adeline Armstrong, Brandon Bishop, Celeste Caldwell, Darius Delaney, Elise Everett,
    Felix Franklin, Giselle Griffin, Hugo Hawthorne, Iris Ingram, Jasper Jennings,
    Keira Kendall, Milo Lawson, Nadia Monroe, Orion Nolan, Phoebe Prescott, Quentin Quinn,
    Rhea Rowan, Tristan Sinclair
"""
STATS_SHOWCASE_STUDENTS = _students(
    *(
        (*name.split(), demo_email(*name.split()), f"91{number:06d}")
        for number, name in enumerate(_STATS_NAMES.split(","), start=1)
    )
)

USERS = [
    _person("Admin", "User", "admin@example.com", UserRole.ADMIN),
    # Staff are called Test so nobody takes them for a real professor.
    _person("Test", "Professor", "test.prof@example.com", UserRole.PROFESSOR),
    # Owns nothing, so the demo can start from an empty account.
    _person("Avery", "Linden", "empty.prof@example.com", UserRole.PROFESSOR),
    # Added to a course by its owner: can view it and answer re-grade requests.
    _person("Test", "Co-Professor", "test.coprof@example.com", UserRole.PROFESSOR),
    *_students(
        ("Dana", "Whitlock", "dana.whitlock@example.com", "12345678"),
        ("Casey", "Marlowe", "casey.marlowe@example.com", "23456789"),
        ("Robin", "Ashford", "robin.ashford@example.com", "34567890"),
        ("Alice", "Chen", "alice.chen@example.com", "22334455"),
        ("Maria", "Garcia", "maria.garcia@example.com", "33445566"),
        ("Wei", "Zhang", "wei.zhang@example.com", "44556677"),
        ("Taylor", "Morgan", "taylor.morgan@example.com", "88990011"),
        ("Jordan", "Lee", "jordan.lee@example.com", "99001122"),
        ("Priya", "Patel", "priya.patel@example.com", "55667788"),
        ("Liam", "O'Brien", "liam.obrien@example.com", "66778899"),
        ("Sofia", "Rossi", "sofia.rossi@example.com", "77889900"),
        *CANVAS_LINKED_STUDENTS,
    ),
    *STATS_SHOWCASE_STUDENTS,
]

_SCALE_FIRST_NAMES = [
    *"""
    Olivia Noah Emma Liam Ava William Sophia James Isabella Benjamin Mia Lucas Charlotte
    Henry Amelia Alexander Harper Michael Evelyn Ethan Camila Daniel Luna Matthew Sofia
    Jackson Aria Sebastian Scarlett Jack Chloe Owen Layla Samuel Mila Leo Nora Julian Hazel
    David Ellie Joseph Violet Wyatt Aurora John Savannah Luke Natalie Gabriel Grace Isaac
    Zoe Anthony Hannah Dylan Victoria Lincoln Elena Thomas Maya Levi Naomi Mateo Sarah
    Andrew Addison Joshua Audrey Christopher Leah Nolan Lucy Ryan Brooklyn Adrian Claire
    Charles Skylar Josiah Anna Robert Caroline Jonathan Genesis Nicholas Aaliyah Dominic
    Kennedy Austin Kinsley Adam Allison Xavier Gabriella Jace Madelyn Everett Cora Wesley
    Ruby Vincent Eva Silas Alice Bennett Valentina Parker Sadie Theodore Piper
    """.split(),
    *DEMO_ADDITIONAL_FIRST_NAMES,
]
_SCALE_LAST_NAMES = [
    *"""
    Nguyen Smith Kim Singh Martin Johnson Lee Bowen Wilson Ahmed Davis Clark Lewis Walker
    Young King Wright Scott Green Baker Garcia Rodriguez Martinez Hernandez Lopez Gonzalez
    Perez Thompson White Hayward Sanchez Ramirez Robinson Patel Chen Campbell Mitchell
    Roberts Carter Phillips Evans Turner Torres Parker Collins Edwards Stewart Flores Morris
    Murphy Rivera Cook Rogers Morgan Peterson Cooper Reed Bailey Bell Gomez Kelly Howard
    Ward Cox Diaz Richardson Wood Watson Brooks Bennett Gray James Reyes Cruz Hughes Price
    Myers Long Foster Sanders Ross Morales Powell Sullivan Russell Ortiz Jenkins Gutierrez
    Perry Butler Barnes Fisher Henderson Coleman Simmons Patterson Jordan Reynolds Hamilton
    Graham Wallace Woods Cole West Owens Webb Tucker Freeman Wells
    """.split(),
    *DEMO_ADDITIONAL_LAST_NAMES,
]
SCALE_STUDENT_COUNT = 200
# The scans in data/sample_scans were made for these first 20 students, so their
# names and numbers have to stay the same.
SCALE_SHOWCASE_COUNT = 20


def _scale_students() -> list[dict]:
    """The big course's roster, the same on every run.

    Three first names appear twice and three appear three times. Every other first
    name, and every last name, appears once.
    """
    showcase_first = _SCALE_FIRST_NAMES[:SCALE_SHOWCASE_COUNT]
    showcase_last = [
        _SCALE_LAST_NAMES[(7 * index) % SCALE_SHOWCASE_COUNT]
        for index in range(SCALE_SHOWCASE_COUNT)
    ]
    repeated = [*showcase_first[:3], *(name for name in showcase_first[3:6] for _ in range(2))]
    remaining = SCALE_STUDENT_COUNT - SCALE_SHOWCASE_COUNT
    first_names = [
        *showcase_first,
        *repeated,
        *unique_names(_SCALE_FIRST_NAMES, remaining - len(repeated), set(showcase_first), " "),
    ]
    last_names = [
        *showcase_last,
        *unique_names(_SCALE_LAST_NAMES, remaining, set(showcase_last), "-"),
    ]
    return _students(
        *(
            (first, last, demo_email(first, last), f"9{index:07d}")
            for index, (first, last) in enumerate(zip(first_names, last_names, strict=True))
        )
    )


SCALE_USERS = _scale_students()

# ---------------------------------------------------------------------------
# Exam templates
# ---------------------------------------------------------------------------

CHOICES = list("ABCDE")


def _questions(count: int) -> dict:
    return {str(number): {"choices": CHOICES} for number in range(1, count + 1)}


SHORT_QUIZ = "Short Quiz (10-Question MC)"
LONG_EXAM = "Multiple Choice Exam (24 Questions)"
SECTIONED_QUIZ = "Sectioned Quiz (10-Question MC)"
STANDARD_EXAM = "Standard Exam (100 Questions)"

EXAM_TEMPLATES = [
    {"name": SHORT_QUIZ, "question_config": _questions(10), "n_versions": 2},
    {"name": LONG_EXAM, "question_config": _questions(24), "n_versions": 3},
]

SCALE_EXAM_TEMPLATES = [
    {
        "name": SECTIONED_QUIZ,
        "question_config": _questions(10),
        "n_versions": 2,
        "sections": [section.model_dump() for section in default_template_sections(_questions(10))],
    },
    # Printed from the ready-made 100-question sheet, not drawn from question_config.
    {
        "name": STANDARD_EXAM,
        "question_config": STANDARD_100_QUESTION_CONFIG,
        "n_versions": 1,
        "blueprint": STANDARD_100_BLUEPRINT,
    },
    {
        "name": DEFAULT_DEMO_TEMPLATE_NAME,
        "question_config": DEFAULT_DEMO_QUESTION_CONFIG,
        "n_versions": 2,
        "sections": DEFAULT_DEMO_SECTIONS,
    },
    {
        "name": DEMO_TEMPLATE_NAME,
        "question_config": DEMO_QUESTION_CONFIG,
        "n_versions": 2,
        "sections": DEMO_SECTIONS,
    },
]


def correct_choice(question: int, version: str, choices: list[str]) -> str:
    """The sample keys run A, B, C... and each version starts one letter later."""
    return choices[(question - 1 + string.ascii_uppercase.index(version)) % len(choices)]


# ---------------------------------------------------------------------------
# Answer sheets
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Sheet:
    """One student's sheet. Every answer is right except for the ones in `wrong`."""

    student: str | None  # their email, or None for a page the scanner can't read
    version: str = "A"
    wrong: Mapping[int, str] = field(default_factory=dict)  # question -> bubbles filled in
    fill_version: bool = True
    fill_student_number: bool = True


# One of everything a professor has to deal with before releasing results.
_MIDTERM_SHEETS = [
    Sheet("dana.whitlock@example.com", "A", {1: "AC", 6: "B"}),  # two bubbles on question 1
    Sheet("casey.marlowe@example.com", "B", {2: "A", 9: "C"}),
    Sheet("robin.ashford@example.com", "A", {4: "E", 7: "C", 10: "A"}),
    Sheet("alice.chen@example.com", "B", {5: "D"}),
    Sheet("maria.garcia@example.com", "A", {3: "D", 8: "B"}, fill_version=False),
    Sheet("wei.zhang@example.com", "B", {1: "E", 5: "C"}, fill_student_number=False),
    Sheet("taylor.morgan@example.com", "A"),
    Sheet(None),
]

# The re-grade requests further down are about these answers.
_FINAL_SHEETS = [
    Sheet("dana.whitlock@example.com", "A", {3: "B", 8: "A"}),
    Sheet("casey.marlowe@example.com", "B", {2: "A", 5: "C", 7: "D"}),
    Sheet("robin.ashford@example.com", "A", {8: "D"}),
    Sheet("alice.chen@example.com", "B", {1: "C", 4: "B", 6: "E", 9: "A"}),
    Sheet("maria.garcia@example.com", "A", {9: "E"}),
    Sheet("wei.zhang@example.com", "B", {3: "C", 8: "B", 10: "B"}),
    Sheet("taylor.morgan@example.com", "A", {6: "D"}),
    Sheet("jordan.lee@example.com", "B", {1: "E", 2: "D", 5: "B", 7: "A", 9: "C"}),
]

_LAST_YEAR_SHEETS = [
    Sheet("dana.whitlock@example.com", "A", {2: "C", 9: "A"}),
    Sheet("casey.marlowe@example.com", "B", {4: "A", 6: "D", 7: "B", 10: "E"}),
    Sheet("robin.ashford@example.com", "A", {5: "B"}),
    Sheet("alice.chen@example.com", "B", {1: "A", 3: "E", 8: "C", 9: "B", 10: "C"}),
    Sheet("maria.garcia@example.com", "A", {6: "C", 7: "E"}),
    Sheet("wei.zhang@example.com", "B", {2: "E", 4: "C", 5: "D"}),
]

_TWO_YEARS_AGO_SHEETS = [
    Sheet("dana.whitlock@example.com", "A", {1: "D", 4: "B", 7: "A", 8: "E"}),
    Sheet("casey.marlowe@example.com", "B", {3: "A", 9: "D", 10: "C"}),
    Sheet("robin.ashford@example.com", "A", {2: "E", 5: "C", 6: "B", 9: "C", 10: "B"}),
    Sheet("alice.chen@example.com", "B", {6: "C", 8: "A"}),
]


def _statistics_sheets() -> list[Sheet]:
    """18 sheets that give the statistics page something to show.

    Each version has six students, strongest first. Question 1 is easy, 2 is very hard,
    3 is mostly answered by the weakest students, 4 separates the class well, and on 5
    every wrong answer lands on the same choice. The rest spread the grades out, and
    later versions are harder.
    """
    sheets = []
    for index, student in enumerate(STATS_SHOWCASE_STUDENTS):
        version_index, rank = index % 3, index // 3
        version = string.ascii_uppercase[version_index]
        special = {1: True, 2: rank == 0, 3: rank >= 4, 4: rank < 3, 5: rank < 3}
        wrong = {}
        for question in range(1, 25):
            if special.get(question, rank < max(1, 6 - question % 4 - version_index)):
                continue
            correct = CHOICES.index(correct_choice(question, version, CHOICES))
            distance = 1 if question == 5 else 1 + (rank + question) % 4
            wrong[question] = CHOICES[(correct + distance) % len(CHOICES)]
        sheets.append(Sheet(student["email"], version, wrong))
    return sheets


# ---------------------------------------------------------------------------
# Courses
# ---------------------------------------------------------------------------
# Dates are counted from the day the seed runs, so the current courses always look current.

_PROFESSORS = ["test.prof@example.com", "test.coprof@example.com"]


def _exam(name: str, description: str, template: str, starts_in_days: int, **options) -> dict:
    return {
        "name": name,
        "description": description,
        "template": template,
        "starts_in_days": starts_in_days,
        "hours": 1,
        "answer_key": True,
        "released": False,
        "sheets": [],
        **options,
    }


COURSES = [
    {
        "name": "CS 220 - Data Structures",
        "professors": _PROFESSORS,
        "students": [
            *(sheet.student for sheet in _FINAL_SHEETS),
            "priya.patel@example.com",
            "liam.obrien@example.com",
            "sofia.rossi@example.com",
        ],
        "exams": [
            _exam(
                "Quiz 1",
                "Quiz covering asymptotic analysis and fundamental data structures.",
                SHORT_QUIZ,
                -3,
                answer_key=False,
            ),
            _exam(
                "Midterm Exam",
                "Midterm covering lists, stacks, queues, trees, and hashing.",
                SHORT_QUIZ,
                -21,
                sheets=_MIDTERM_SHEETS,
            ),
            _exam(
                "Final Exam",
                "Comprehensive final examination.",
                SHORT_QUIZ,
                -7,
                sheets=_FINAL_SHEETS,
                released=True,
            ),
        ],
    },
    {
        "name": "CS 340 - Database Systems",
        "professors": _PROFESSORS,
        "students": [student["email"] for student in STATS_SHOWCASE_STUDENTS],
        "exams": [
            _exam(
                "Database Systems Final Exam",
                "Comprehensive final covering data modelling, SQL, normalization, "
                "transactions, and indexing.",
                LONG_EXAM,
                -14,
                hours=2,
                sheets=_statistics_sheets(),
            ),
        ],
    },
    {
        "name": "CS 220 - Data Structures",
        "years_ago": 1,
        "archived_days_ago": 30,
        "professors": _PROFESSORS,
        "students": [sheet.student for sheet in _LAST_YEAR_SHEETS],
        "exams": [
            _exam(
                "Midterm Exam",
                "Archived midterm covering core data structures.",
                SHORT_QUIZ,
                -365 - 21,
                sheets=_LAST_YEAR_SHEETS,
            ),
        ],
    },
    {
        "name": "CS 220 - Data Structures",
        "years_ago": 2,
        "archived_days_ago": 30,
        "professors": _PROFESSORS,
        "students": [sheet.student for sheet in _TWO_YEARS_AGO_SHEETS],
        "exams": [
            _exam(
                "Midterm Exam",
                "Archived midterm covering core data structures.",
                SHORT_QUIZ,
                -2 * 365 - 21,
                sheets=_TWO_YEARS_AGO_SHEETS,
            ),
        ],
    },
    # Old enough that its student records are due for deletion ("make dev-archive").
    {
        "name": "CS 215 - Software Engineering",
        "years_ago": 3,
        "archived_days_ago": 800,
        "professors": _PROFESSORS[:1],
        "students": ["dana.whitlock@example.com"],
        "exams": [
            _exam(
                "Requirements Midterm",
                "Midterm covering requirements analysis and software modelling.",
                SHORT_QUIZ,
                -3 * 365 - 21,
                sheets=[Sheet("dana.whitlock@example.com", "A", {4: "C"})],
            ),
        ],
    },
]

# Nothing is scanned for this one, so an upload during a demo is easy to spot.
SCALE_COURSE = {
    "name": "CS 130 - Computing Fundamentals",
    "professors": _PROFESSORS[:1],
    "students": [student["email"] for student in SCALE_USERS],
    "exams": [
        _exam(
            "Fundamentals Midterm",
            "Midterm covering number systems, logic, and basic programming.",
            SECTIONED_QUIZ,
            -5,
        ),
        _exam(
            "Fundamentals Final Exam",
            "Comprehensive final covering the full course.",
            STANDARD_EXAM,
            -5,
        ),
        _exam(
            "Default 10-Question Upload Exam",
            "Ready-to-use 10-question A-E exam with answer keys and no uploaded scans.",
            DEFAULT_DEMO_TEMPLATE_NAME,
            2,
        ),
        _exam(
            "Mixed 15-Question Upload Exam",
            "Ready-to-use mixed-format A-K exam with answer keys and no uploaded scans.",
            DEMO_TEMPLATE_NAME,
            2,
        ),
    ],
}

# ---------------------------------------------------------------------------
# Re-grade requests for the released final exam
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RegradeRequest:
    student: str
    question: str
    comment: str
    days_ago: int
    status: str = "pending"
    response: str | None = None


REGRADE_REQUESTS = [
    RegradeRequest(
        "dana.whitlock@example.com",
        "3",
        "The slides say B is right for question 3 too. Could you take another look?",
        1,
    ),
    RegradeRequest(
        "casey.marlowe@example.com",
        "7",
        "Can you double check question 7? I still think it should be D.",
        2,
    ),
    RegradeRequest(
        "robin.ashford@example.com",
        "8",
        "Question 8 seems to have two answers that work, based on the lecture slides.",
        3,
        "resolved",
        "You're right, D works too. I've given you the mark.",
    ),
    RegradeRequest(
        "alice.chen@example.com",
        "1",
        "I'm sure I filled in B for question 1.",
        5,
        "rejected",
        "I checked your sheet and C is filled in, so the mark stays.",
    ),
    RegradeRequest(
        "maria.garcia@example.com",
        "9",
        "I think question 9 was marked with the other version's answer key.",
        6,
    ),
    RegradeRequest(
        "wei.zhang@example.com",
        "10",
        "The wording of question 10 was confusing. I think A and B both fit.",
        8,
        "resolved",
        "Fair point, I've accepted both.",
    ),
]
