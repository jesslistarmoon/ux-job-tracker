"""Save one human-reviewed UX posting record without replacing earlier evidence."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import urlsplit
from uuid import uuid4


EXAMPLES = Path(__file__).resolve().parent / "examples"
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def require_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be nonempty text.")


def require_list(value, label):
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list.")
    for item in value:
        require_text(item, label)


def validate(record, source_url):
    if not isinstance(record, dict):
        raise ValueError("The approved record must be a JSON object.")
    url = urlsplit(source_url)
    if url.scheme not in ("http", "https") or not url.hostname:
        raise ValueError("The first line of input.txt must be the source URL.")
    if record.get("source_url") != source_url:
        raise ValueError("source_url must match the first line of input.txt.")
    if record.get("status") not in ("apply", "maybe", "skip"):
        raise ValueError("Choose a status of apply, maybe, or skip.")
    for field in ("role", "employer", "deadline", "how_to_apply"):
        require_text(record.get(field), field)
    for field in ("dates", "required", "preferred"):
        require_list(record.get(field), field)
    materials = record.get("application_materials")
    if isinstance(materials, list):
        require_list(materials, "application_materials")
    else:
        validate_materials(materials)
    assessment = record.get("assessment")
    if not isinstance(assessment, dict):
        raise ValueError("assessment must be an object.")
    if assessment.get("fit") not in ("strong", "uncertain", "weak"):
        raise ValueError("assessment.fit must be strong, uncertain, or weak.")
    for field in ("reason", "evidence"):
        require_text(assessment.get(field), f"assessment.{field}")
    require_list(assessment.get("uncertainties"), "assessment.uncertainties")
    if "eligibility" in assessment or "eligibility_reason" in assessment:
        if assessment.get("eligibility") not in ("eligible", "uncertain", "ineligible"):
            raise ValueError("assessment.eligibility must be eligible, uncertain, or ineligible.")
        require_text(assessment.get("eligibility_reason"), "assessment.eligibility_reason")


def validate_materials(materials):
    stages = {"application", "interview", "unspecified"}
    if not isinstance(materials, dict) or materials.keys() != stages:
        raise ValueError("application_materials must group items by application, interview, and unspecified.")
    for stage, entries in materials.items():
        if not isinstance(entries, list):
            raise ValueError(f"application_materials.{stage} must be a list.")
        for entry in entries:
            if not isinstance(entry, dict) or entry.get("requirement") not in ("required", "optional", "not stated"):
                raise ValueError(f"Each {stage} item must be labeled required, optional, or not stated.")
            require_text(entry.get("item"), f"application_materials.{stage}.item")


def publish(record, directory, output_name):
    temporary = f".output-{uuid4().hex}.tmp"
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(record, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, output_name, src_dir_fd=directory, dst_dir_fd=directory)
    finally:
        os.unlink(temporary, dir_fd=directory)


def save(posting_id, record, revision=None):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", posting_id):
        raise ValueError("Posting ID must contain lowercase letters, digits, or separating hyphens.")
    if revision is not None and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", revision):
        raise ValueError("Revision must contain lowercase letters, digits, or separating hyphens.")
    output_name = "output.json" if revision is None else f"output-{revision}.json"
    examples = os.open(EXAMPLES, DIRECTORY_FLAGS)
    try:
        directory = os.open(posting_id, DIRECTORY_FLAGS, dir_fd=examples)
        try:
            fd = os.open("input.txt", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            with os.fdopen(fd, encoding="utf-8") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError("input.txt must be a regular file.")
                validate(record, stream.readline().rstrip("\r\n"))
            try:
                publish(record, directory, output_name)
            except FileExistsError as error:
                raise ValueError(f"{output_name} already exists. The saved record was kept.") from error
        finally:
            os.close(directory)
    finally:
        os.close(examples)
    return output_name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("posting_id")
    parser.add_argument("--revision", help="Save a named rerun beside the original output.")
    args = parser.parse_args()
    try:
        output_name = save(args.posting_id, json.load(sys.stdin), args.revision)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Save failed: {error}\n")
    print(f"Saved ps5/examples/{args.posting_id}/{output_name}")


if __name__ == "__main__":
    main()
