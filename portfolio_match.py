"""Load one job and portfolio evidence, then save a reviewed evidence match."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from contextlib import ExitStack

from shortlist import read_file, save_record, simple_name

ROOT = Path(__file__).resolve().parent


def read_source(relative):
    with ExitStack() as stack:
        directory = os.open(ROOT, save_record.DIRECTORY_FLAGS)
        stack.callback(os.close, directory)
        parts = relative.split("/")
        for part in parts[:-1]:
            directory = os.open(part, save_record.DIRECTORY_FLAGS, dir_fd=directory)
            stack.callback(os.close, directory)
        return read_file(directory, parts[-1])


def validate_portfolio(portfolio):
    if not isinstance(portfolio, dict) or not isinstance(portfolio.get("projects"), list):
        raise ValueError("Portfolio must contain a projects list.")
    if not portfolio["projects"]:
        raise ValueError("Portfolio must contain at least one project.")
    project_ids = set()
    for project in portfolio["projects"]:
        if not isinstance(project, dict):
            raise ValueError("Every project must be an object.")
        project_id = simple_name(project.get("id"))
        if project_id in project_ids:
            raise ValueError(f"Duplicate project ID: {project_id}")
        project_ids.add(project_id)
        for field in ("name", "summary"):
            save_record.require_text(project.get(field), f"{project_id}.{field}")
        item_ids = set()
        for group in ("evidence", "questions"):
            entries = project.get(group)
            if not isinstance(entries, list):
                raise ValueError(f"{project_id}.{group} must be a list.")
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError(f"{project_id}.{group} items must be objects.")
                item_id = simple_name(entry.get("id"))
                if item_id in item_ids:
                    raise ValueError(f"Duplicate evidence or question ID in {project_id}: {item_id}")
                item_ids.add(item_id)
                save_record.require_text(entry.get("text"), f"{project_id}.{item_id}.text")
                if group == "evidence":
                    save_record.require_text(entry.get("source"), f"{project_id}.{item_id}.source")


def load_packet(posting_id, version="output-revised.json", portfolio="course-projects.json"):
    simple_name(posting_id)
    if not re.fullmatch(r"output(?:-[a-z0-9]+(?:-[a-z0-9]+)*)?\.json", version):
        raise ValueError("Version must be output.json or output-<name>.json.")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.json", portfolio):
        raise ValueError("Portfolio must be a simple JSON filename.")
    files = {
        "input": f"examples/{posting_id}/input.txt",
        "review": f"examples/{posting_id}/{version}",
        "portfolio": f"portfolios/{portfolio}",
    }
    raw = {}
    for label, filename in files.items():
        try:
            raw[label] = read_source(filename)
        except (OSError, ValueError) as error:
            raise ValueError(f"{filename}: {error}") from error
    try:
        job = json.loads(raw["review"])
        source = raw["input"].decode("utf-8")
        save_record.validate(job, source.splitlines()[0] if source else "")
    except (ValueError, UnicodeError) as error:
        raise ValueError(f"{files['review']}: {error}") from error
    try:
        portfolio_data = json.loads(raw["portfolio"])
        validate_portfolio(portfolio_data)
    except (ValueError, UnicodeError) as error:
        raise ValueError(f"{files['portfolio']}: {error}") from error
    return {
        "posting_id": posting_id,
        "sources": {
            key: {"file": filename, "sha256": hashlib.sha256(raw[key]).hexdigest()}
            for key, filename in files.items()
        },
        "job": job,
        "portfolio": portfolio_data,
    }


def validate_match(record, packet):
    if not isinstance(record, dict):
        raise ValueError("Match must be an object.")
    for key, value in packet.items():
        if record.get(key) != value:
            raise ValueError(f"{key} changed. Reload and review the match.")
    projects = {project["id"]: project for project in packet["portfolio"]["projects"]}
    order = record.get("project_order")
    if not isinstance(order, list) or len(order) != len(projects):
        raise ValueError("project_order must include each project once.")
    seen_projects = set()
    for rank, entry in enumerate(order, 1):
        if not isinstance(entry, dict):
            raise ValueError("Project order entries must be objects.")
        project_id = entry.get("project_id")
        if not isinstance(project_id, str) or project_id not in projects or project_id in seen_projects:
            raise ValueError("Project order has an unknown or duplicate project.")
        seen_projects.add(project_id)
        if type(entry.get("rank")) is not int or entry["rank"] != rank:
            raise ValueError("Project ranks must be consecutive integers starting at 1.")
        save_record.require_text(entry.get("reason"), f"{project_id}.reason")

    requirements = packet["job"]["required"]
    mappings = record.get("mappings")
    if not isinstance(mappings, list) or len(mappings) != len(requirements):
        raise ValueError("Map every required qualification once.")
    evidence_ids = {
        (project_id, evidence["id"])
        for project_id, project in projects.items()
        for evidence in project["evidence"]
    }
    seen_indices = set()
    for mapping in mappings:
        if not isinstance(mapping, dict):
            raise ValueError("Mappings must be objects.")
        index = mapping.get("requirement_index")
        if type(index) is not int or index not in range(len(requirements)) or index in seen_indices:
            raise ValueError("Requirement indices must be known and unique.")
        seen_indices.add(index)
        if mapping.get("requirement") != requirements[index]:
            raise ValueError("Requirement text must match the saved job.")
        status = mapping.get("status")
        if status not in ("supported", "partial", "gap"):
            raise ValueError("Mapping status must be supported, partial, or gap.")
        save_record.require_text(mapping.get("explanation"), "mapping.explanation")
        references = mapping.get("evidence")
        if not isinstance(references, list):
            raise ValueError("Mapping evidence must be a list.")
        seen_refs = set()
        for reference in references:
            if not isinstance(reference, dict):
                raise ValueError("Evidence references must be objects.")
            pair = (reference.get("project_id"), reference.get("evidence_id"))
            if not all(isinstance(value, str) for value in pair) or pair not in evidence_ids:
                raise ValueError("Evidence must reference a documented fact, not an unknown or pending item.")
            if pair in seen_refs:
                raise ValueError("Duplicate evidence reference.")
            seen_refs.add(pair)
        if (status == "gap" and references) or (status != "gap" and not references):
            raise ValueError("Supported and partial mappings need evidence; gaps have no evidence references.")
    save_record.require_list(record.get("preparation_questions"), "preparation_questions")


def save_match(name, record, posting_id, version="output-revised.json", portfolio="course-projects.json"):
    simple_name(name)
    packet = load_packet(posting_id, version, portfolio)
    validate_match(record, packet)
    saved = dict(packet, project_order=record["project_order"], mappings=record["mappings"],
                 preparation_questions=record["preparation_questions"])
    root = os.open(ROOT, save_record.DIRECTORY_FLAGS)
    try:
        try:
            os.mkdir("matches", dir_fd=root)
        except FileExistsError:
            pass
        directory = os.open("matches", save_record.DIRECTORY_FLAGS, dir_fd=root)
        try:
            try:
                save_record.publish(saved, directory, f"{name}.json")
            except FileExistsError as error:
                raise ValueError(f"{name}.json already exists. Choose a new match name.") from error
        finally:
            os.close(directory)
    finally:
        os.close(root)
    return f"matches/{name}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    loader = commands.add_parser("load")
    saver = commands.add_parser("save")
    saver.add_argument("name")
    for command in (loader, saver):
        command.add_argument("posting_id")
        command.add_argument("--version", default="output-revised.json")
        command.add_argument("--portfolio", default="course-projects.json")
    args = parser.parse_args()
    try:
        if args.command == "load":
            print(json.dumps(load_packet(args.posting_id, args.version, args.portfolio),
                             ensure_ascii=False, indent=2))
        else:
            path = save_match(args.name, json.load(sys.stdin), args.posting_id,
                              args.version, args.portfolio)
            print(f"Saved {path}")
    except (OSError, ValueError, UnicodeError) as error:
        parser.exit(1, f"Portfolio match failed: {error}\n")


if __name__ == "__main__":
    main()
