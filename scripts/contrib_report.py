"""Report task contributions from merge history using only Python and Git."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
import re
import subprocess

TASK = r"([\w.-]+)"
MERGE = re.compile(r"^merge task/" + TASK + r"(?=$|[\s:])", re.IGNORECASE)
REVERT = re.compile(r"^revert merge task/" + TASK + r"(?=$|[\s:])", re.IGNORECASE)


def _git(repo, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def _ignored(path: str) -> bool:
    return path.startswith("agent/tasks/") or (
        path.startswith("benchmarks/variants/") and path.endswith(".json"))


def _changes(repo, commit):
    fields = iter(_git(repo, "show", "--format=", "--numstat", "-z",
                       "--no-ext-diff", commit).split("\0"))
    for record in fields:
        if not record:
            continue
        added, deleted, path = record.split("\t", 2)
        if not path:  # -z encodes a rename as stats, old name, new name.
            old_path, path = next(fields), next(fields)
            if _ignored(old_path):
                continue
        if not _ignored(path):
            yield (int(added) if added != "-" else 0,
                   int(deleted) if deleted != "-" else 0)


def _title(repo, merge, task_id):
    # Read the merge's tree so later cleanup/reverts cannot erase task metadata.
    paths = _git(repo, "ls-tree", "-r", "--name-only", merge, "--", "agent/tasks").splitlines()
    matches = [p for p in paths if p.endswith("/" + task_id + ".md")
               or p.endswith("-" + task_id + ".md")]
    matches.sort(key=lambda path: (not path.startswith("agent/tasks/done/"), path))
    for path in matches:
        raw = _git(repo, "show", f"{merge}:{path}")
        if raw.startswith("---"):
            end = raw.find("\n---", 3)
            front = raw[3:end] if end >= 0 else ""
            title = re.search(r"^title:\s*(.+)$", front, re.MULTILINE)
            if title:
                return title.group(1).strip().strip('"\'')
    return task_id


def collect(repo=".") -> list[dict]:
    """Return task merges and per-author content changes, including reverted work.

    Queue-only and generated-variant-only commits do not count as contributions.
    ``author_stats`` preserves attribution within tasks with multiple authors;
    binary files count as content commits but have no textual line count.
    """
    _git(repo, "rev-parse", "--git-dir")
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "HEAD"],
                          capture_output=True)
    if head.returncode:
        return []
    history = _git(repo, "log", "--topo-order", "--reverse",
                   "--format=%H%x09%P%x09%s").splitlines()
    entries = [line.split("\t", 2) for line in history]
    reverts = defaultdict(list)
    for index, (_, _, subject) in enumerate(entries):
        match = REVERT.match(subject)
        if match:
            reverts[match.group(1)].append(index)
    rows = []
    for index, (merge, parents, subject) in enumerate(entries):
        match = MERGE.match(subject)
        if not match or len(parents.split()) != 2:
            continue
        task_id = match.group(1)
        authors = {}
        commits = _git(repo, "log", "--no-merges", "--format=%H%x09%an",
                       f"{merge}^1..{merge}^2").splitlines()
        for line in commits:
            commit, author = line.split("\t", 1)
            changes = list(_changes(repo, commit))
            if not changes:
                continue
            stats = authors.setdefault(author, {"commits": 0, "insertions": 0, "deletions": 0})
            stats["commits"] += 1
            stats["insertions"] += sum(added for added, _ in changes)
            stats["deletions"] += sum(deleted for _, deleted in changes)
        title = _title(repo, merge, task_id)
        role_match = re.match(r"Role\s+([1-5])\b", title, re.IGNORECASE)
        role = f"Role {role_match.group(1)}" if role_match else (
            "Bonus" if title.lower().startswith("bonus") else "Unassigned")
        rows.append({
            "task_id": task_id, "title": title, "role": role,
            "authors": sorted(authors),
            "commits": sum(a["commits"] for a in authors.values()),
            "insertions": sum(a["insertions"] for a in authors.values()),
            "deletions": sum(a["deletions"] for a in authors.values()),
            "author_stats": authors,
            "reverted": any(position > index for position in reverts[task_id]),
        })
    return rows


def summarize(rows) -> dict:
    """Aggregate historical work without crediting each coauthor the whole task."""
    authors, roles = {}, defaultdict(set)
    for row in rows:
        for author in row["authors"]:
            if "author_stats" in row:
                contribution = row["author_stats"][author]
            elif len(row["authors"]) == 1:
                contribution = row
            else:
                raise ValueError("Multi-author rows require author_stats for accurate line counts")
            stats = authors.setdefault(author, {
                "tasks": set(), "roles": set(), "lines_added": 0, "lines_deleted": 0,
                "commits": 0, "reverted_tasks": set()})
            stats["tasks"].add(row["task_id"])
            stats["roles"].add(row["role"])
            stats["lines_added"] += contribution["insertions"]
            stats["lines_deleted"] += contribution["deletions"]
            stats["commits"] += contribution["commits"]
            if row.get("reverted", False):
                stats["reverted_tasks"].add(row["task_id"])
            roles[row["role"]].add(author)
    return {
        "authors": {author: {key: sorted(value) if isinstance(value, set) else value
                              for key, value in stats.items()}
                    for author, stats in sorted(authors.items())},
        "roles": {role: sorted(names) for role, names in sorted(roles.items())},
    }


def _cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def to_markdown(summary, rows) -> str:
    lines = [
        "# Individual contributions", "",
        "Names come from Git authors and must be mapped to real team members manually "
        "(QUESTIONS.md, Q2). Line counts describe code history, not a contribution grade.", "",
        "Counts include historical reverted work, flagged below. Queue files and generated "
        "benchmark variant JSON are excluded. Each author's lines are counted once, even "
        "on tasks with several authors.", "",
        "## Per author", "",
        "| Author | Tasks | Roles | Commits | Lines added | Lines deleted | Reverted tasks |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for author, stats in summary["authors"].items():
        cells = [author, ", ".join(stats["tasks"]), ", ".join(stats["roles"]),
                 stats["commits"], stats["lines_added"], stats["lines_deleted"],
                 ", ".join(stats["reverted_tasks"]) or "—"]
        lines.append("| " + " | ".join(map(_cell, cells)) + " |")
    lines += ["", "## Per task", "",
              "| Task | Title | Role | Authors | Commits | Insertions | Deletions | Reverted |",
              "|---|---|---|---|---:|---:|---:|---|"]
    for row in rows:
        cells = [row["task_id"], row["title"], row["role"], ", ".join(row["authors"]),
                 row["commits"], row["insertions"], row["deletions"],
                 "yes" if row.get("reverted", False) else "no"]
        lines.append("| " + " | ".join(map(_cell, cells)) + " |")
    lines += ["", "## Per role", ""]
    lines += [f"- {_cell(role)}: {_cell(', '.join(names))}"
              for role, names in summary["roles"].items()]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("results/contributions.md"))
    args = parser.parse_args()
    rows = collect(args.repo)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(to_markdown(summarize(rows), rows), encoding="utf-8")
    print(f"{len(rows)} merged tasks; report: {args.out}")


if __name__ == "__main__":
    main()
