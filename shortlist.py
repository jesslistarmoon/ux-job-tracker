"""Compare saved reviews in chat, then validate and save an approved shortlist."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("save_record", ROOT / "save-record.py")
save_record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(save_record)
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def simple_name(value):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError("Names must use lowercase letters, digits, and separating hyphens.")
    return value


def read_file(directory, name):
    descriptor = os.open(
        name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory
    )
    with os.fdopen(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError(f"{name} must be a regular file.")
        return stream.read()


def load_batch(version="output-revised.json"):
    if not re.fullmatch(r"output(?:-[a-z0-9]+(?:-[a-z0-9]+)*)?\.json", version):
        raise ValueError("Version must be output.json or output-<name>.json.")
    root = os.open(ROOT, save_record.DIRECTORY_FLAGS)
    try:
        criteria = read_file(root, "criteria.md")
        examples = os.open("examples", save_record.DIRECTORY_FLAGS, dir_fd=root)
        try:
            postings = []
            for posting_id in sorted(os.listdir(examples)):
                details = os.stat(posting_id, dir_fd=examples, follow_symlinks=False)
                if stat.S_ISLNK(details.st_mode):
                    raise ValueError(f"{posting_id}: symlinked example paths are unsupported.")
                if not stat.S_ISDIR(details.st_mode):
                    continue
                directory = os.open(
                    posting_id, save_record.DIRECTORY_FLAGS, dir_fd=examples
                )
                try:
                    if "input.txt" not in os.listdir(directory):
                        continue
                    simple_name(posting_id)
                    source = read_file(directory, "input.txt").decode("utf-8")
                    raw = read_file(directory, version)
                    review = json.loads(raw)
                    save_record.validate(review, source.splitlines()[0] if source else "")
                    postings.append({
                        "id": posting_id,
                        "source_file": f"examples/{posting_id}/{version}",
                        "source_sha256": hashlib.sha256(raw).hexdigest(),
                        "review": review,
                    })
                except (OSError, ValueError, UnicodeError) as error:
                    raise ValueError(f"{posting_id}: {error}") from error
                finally:
                    os.close(directory)
        finally:
            os.close(examples)
    finally:
        os.close(root)
    if not postings:
        raise ValueError("No captured postings were found in examples/.")
    return {
        "review_version": version,
        "criteria_sha256": hashlib.sha256(criteria).hexdigest(),
        "postings": postings,
    }


def eligibility(review):
    return review["assessment"].get("eligibility", "uncertain")


def validate_shortlist(record, batch):
    if not isinstance(record, dict):
        raise ValueError("The approved shortlist must be an object.")
    for key in ("review_version", "criteria_sha256", "postings"):
        if record.get(key) != batch[key]:
            raise ValueError(f"{key} differs from the current batch. Reload and review it.")
    ranked = record.get("ranked")
    excluded = record.get("excluded")
    if not isinstance(ranked, list) or not isinstance(excluded, list):
        raise ValueError("ranked and excluded must be lists.")
    sources = {posting["id"]: posting["review"] for posting in batch["postings"]}
    seen = set()
    for entries, is_ranked in ((ranked, True), (excluded, False)):
        for index, entry in enumerate(entries, 1):
            if not isinstance(entry, dict):
                raise ValueError("Each shortlist entry must be an object.")
            posting_id = entry.get("id")
            if not isinstance(posting_id, str) or posting_id not in sources:
                raise ValueError("Each entry must name an ID from the selected batch.")
            if posting_id in seen:
                raise ValueError(f"{posting_id} appears more than once.")
            seen.add(posting_id)
            review = sources[posting_id]
            if is_ranked:
                if type(entry.get("rank")) is not int or entry["rank"] != index:
                    raise ValueError("Ranks must be consecutive integers starting at 1.")
                save_record.require_list(entry.get("reasons"), f"{posting_id}.reasons")
                if not entry["reasons"]:
                    raise ValueError(f"{posting_id} needs a reason for its rank.")
                save_record.require_list(entry.get("checks"), f"{posting_id}.checks")
                if eligibility(review) == "ineligible" or review["status"] == "skip":
                    raise ValueError(f"{posting_id} must be excluded due to eligibility or status.")
                if eligibility(review) == "uncertain" and not entry["checks"]:
                    raise ValueError(f"{posting_id} needs an eligibility check before applying.")
            else:
                save_record.require_text(entry.get("reason"), f"{posting_id}.reason")
    if seen != set(sources):
        raise ValueError("Every posting in the batch must appear once in ranked or excluded.")


def save_shortlist(name, record, version="output-revised.json"):
    simple_name(name)
    batch = load_batch(version)
    validate_shortlist(record, batch)
    saved = dict(batch, ranked=record["ranked"], excluded=record["excluded"])
    root = os.open(ROOT, save_record.DIRECTORY_FLAGS)
    try:
        try:
            os.mkdir("shortlists", dir_fd=root)
        except FileExistsError:
            pass
        directory = os.open("shortlists", save_record.DIRECTORY_FLAGS, dir_fd=root)
        try:
            try:
                save_record.publish(saved, directory, f"{name}.json")
            except FileExistsError as error:
                raise ValueError(f"{name}.json already exists. Choose a new batch name.") from error
        finally:
            os.close(directory)
    finally:
        os.close(root)
    return f"shortlists/{name}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    loader = commands.add_parser("load", help="Print the selected batch as JSON for comparison.")
    saver = commands.add_parser("save", help="Validate approved JSON from standard input and save it.")
    saver.add_argument("name")
    for command in (loader, saver):
        command.add_argument("--version", default="output-revised.json")
    args = parser.parse_args()
    try:
        if args.command == "load":
            print(json.dumps(load_batch(args.version), ensure_ascii=False, indent=2))
        else:
            print(f"Saved {save_shortlist(args.name, json.load(sys.stdin), args.version)}")
    except (OSError, ValueError, UnicodeError) as error:
        parser.exit(1, f"Shortlist failed: {error}\n")


if __name__ == "__main__":
    main()
