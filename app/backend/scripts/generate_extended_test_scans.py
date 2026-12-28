"""Generates the sample exam scans in app/backend/data/sample_scans/.

seed_data.py enrols about 200 students in its large course but gives none of them
a scan. This script renders a filled, scanner-like PDF for the first
SCALE_SHOWCASE_COUNT of those students, one for each of two exam sheets: the
custom 10-question sheet and the standard 100-question sheet. Resolution,
mark darkness and page order vary, so there are realistic files to upload by
hand against a real roster.

The sheets are filled from the same template definitions seed_data.py uses, so
they match the exams `make dev-seed` creates. Run this again only if
SCALE_EXAM_TEMPLATES, build_scale_course_def() or the first
SCALE_SHOWCASE_COUNT students in seed_data.py change. RANDOM_SEED keeps the output
the same from one run to the next.

It has to run inside the backend container, because the standard sheet's
images are mounted there (see app/docker-compose.yml).

Usage, from the backend container:
    python scripts/generate_extended_test_scans.py --output-dir ./data/sample_scans
"""

import argparse
import os
import random
import sys
from datetime import datetime

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

import pymupdf  # noqa: E402

import db.base  # noqa: E402, F401  (registers the full SQLAlchemy model graph)
from models.course import Course  # noqa: E402
from models.exam import Exam  # noqa: E402
from models.exam_template import ExamTemplate  # noqa: E402
from seed_data import (  # noqa: E402
    SCALE_COURSE,
    SCALE_EXAM_TEMPLATES,
    SCALE_SHOWCASE_COUNT,
    SCALE_USERS,
)
from services.exam_generator import (  # noqa: E402
    build_exam_header,
    render_filled_scan_pdf,
    render_filled_standard_scan_pdf,
)
from services.scan_simulation import render_scanner_like_pdf  # noqa: E402

RANDOM_SEED = 42
CUSTOM_EXAM_NAME = "Fundamentals Midterm"
# Printed on the custom sheets. The seeded exam's own date moves with the day
# the seed is run, and nothing reads the printed one.
PRINTED_START = datetime(2026, 10, 15, 10, 0)

# DPI is expressed as a render zoom (dpi = zoom * 72, see RENDER_ZOOM /
# render_scanner_like_pdf's zoom param in scan_simulation.py). The range
# spans below and above the 150-300 DPI range that reads cleanly, and reaches
# the soft-warn band at about 145 and 324 DPI for 216-DPI templates. Some
# draws land in or near the warning zone on purpose.
_MIN_DPI, _MAX_DPI = 140.0, 320.0
_MIN_DARKNESS, _MAX_DARKNESS = 0.2, 1.0
# Name/ID fields get their own, higher darkness floor, independent of the
# answer-mark darkness above. A name row has 26 competing letter options, a
# question has 5 and an ID row has 10. The OMR service's confidence
# (app/omr/internal/marker/marker.go) is a margin normalized by how many
# options are competing, so letters in a 26-option row drop out sooner. With
# one shared darkness, the faintest sheets came out with missing letters
# instead of just lower confidence.
_MIN_IDENTITY_DARKNESS, _MAX_IDENTITY_DARKNESS = 0.7, 1.0
# A minority condition. The scanner tries every page order before giving up
# (ScanExamMats in app/omr/internal/scanner/mats.go), so a swapped two-page
# PDF normally still reads correctly. These files cover that path.
_SWAP_PROBABILITY = 0.175

_ANSWER_CYCLE = ["A", "B", "C", "D", "E"]


def _draw_condition(rng: random.Random, *, baseline: bool) -> dict:
    """baseline=True (used once, for the first student) is a fixed
    known-good control: 216 DPI, full darkness, normal page order. Upload it
    first to confirm the pipeline works before trying the varied ones.
    """
    if baseline:
        return {"dpi": 216.0, "darkness": 1.0, "identity_darkness": 1.0, "swap_pages": False}
    return {
        "dpi": rng.uniform(_MIN_DPI, _MAX_DPI),
        "darkness": rng.uniform(_MIN_DARKNESS, _MAX_DARKNESS),
        "identity_darkness": rng.uniform(_MIN_IDENTITY_DARKNESS, _MAX_IDENTITY_DARKNESS),
        "swap_pages": rng.random() < _SWAP_PROBABILITY,
    }


def _custom_answers(template: ExamTemplate, offset: int) -> dict[str, list[str]]:
    return {
        qid: [_ANSWER_CYCLE[(int(qid) - 1 + offset) % len(cfg["choices"])]]
        for qid, cfg in template.question_config.items()
    }


def _standard_answers(offset: int) -> dict[str, list[str]]:
    # render_filled_standard_scan_pdf keys answers by mark.json's own field IDs
    # ("Q1".."Q100"), a different shape from question_config's "1".."100".
    return {f"Q{i}": [_ANSWER_CYCLE[(i - 1 + offset) % len(_ANSWER_CYCLE)]] for i in range(1, 101)}


def _swap_pdf_pages(pdf_bytes: bytes) -> bytes:
    """Reorders a 2-page PDF back-to-front, for the "back page fed into the
    scanner first" condition. Applied after render_scanner_like_pdf's
    degradation pass, not before, so the swap itself doesn't interact with
    the blur/skew/JPEG-noise simulation."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        doc.move_page(1, 0)
        return doc.tobytes(
            no_new_id=True
        )  # see scan_simulation.py's render_scanner_like_pdf comment
    finally:
        doc.close()


def _custom_template() -> ExamTemplate:
    """The custom sheet's layout, built from the same definition seed_data.py saves."""
    exam = next(e for e in SCALE_COURSE["exams"] if e["name"] == CUSTOM_EXAM_NAME)
    data = next(t for t in SCALE_EXAM_TEMPLATES if t["name"] == exam["template"])
    return ExamTemplate(
        name=data["name"],
        question_config=data["question_config"],
        sections=data["sections"],
        total_questions=len(data["question_config"]),
        n_versions=data["n_versions"],
        version=1,
    )


def generate(output_dir: str) -> None:
    rng = random.Random(RANDOM_SEED)
    os.makedirs(output_dir, exist_ok=True)

    custom_template = _custom_template()
    # Standard sheets are pre-printed and have no header, so only the custom
    # sheets get one.
    header = build_exam_header(
        Exam(name=CUSTOM_EXAM_NAME, start_time=PRINTED_START),
        Course(name=SCALE_COURSE["name"]),
    )

    for idx, student in enumerate(SCALE_USERS[:SCALE_SHOWCASE_COUNT]):
        condition = _draw_condition(rng, baseline=(idx == 0))
        zoom = condition["dpi"] / 72
        slug = f"showcase{idx:02d}_{student['last_name'].lower()}"
        tag = f"dpi{round(condition['dpi'])}_d{condition['darkness']:.2f}"
        if condition["swap_pages"]:
            tag += "_swapped"

        custom_pdf = render_filled_scan_pdf(
            custom_template,
            version=["A", "B"][idx % 2],
            student_id=student["student_number"],
            first_name=student["first_name"],
            last_name=student["last_name"],
            answers=_custom_answers(custom_template, offset=idx),
            darkness=condition["darkness"],
            identity_darkness=condition["identity_darkness"],
            header=header,
        )
        standard_pdf = render_filled_standard_scan_pdf(
            answers=_standard_answers(offset=idx),
            student_id=student["student_number"],
            first_name=student["first_name"],
            last_name=student["last_name"],
            darkness=condition["darkness"],
            identity_darkness=condition["identity_darkness"],
        )

        for kind, pdf in (("custom", custom_pdf), ("standard", standard_pdf)):
            pdf = render_scanner_like_pdf(pdf, zoom=zoom, rng=rng)
            if condition["swap_pages"]:
                pdf = _swap_pdf_pages(pdf)
            path = os.path.join(output_dir, f"{kind}_{slug}_{tag}.pdf")
            with open(path, "wb") as f:
                f.write(pdf)
            print(f"wrote {path} ({len(pdf)} bytes)")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the sample exam scans.")
    parser.add_argument(
        "--output-dir", default="./data/sample_scans", help="Directory to write generated PDFs to."
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    generate(args.output_dir)


if __name__ == "__main__":
    main()
