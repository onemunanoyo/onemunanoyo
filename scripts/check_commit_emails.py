"""Check public commit identities and messages before sending them to GitHub."""

import argparse
import re
import subprocess
import sys


NOREPLY = re.compile(
    rb"(?:[^@\s<>]+@users\.noreply\.github\.com|noreply@github\.com)",
    re.IGNORECASE,
)
EMAIL = re.compile(
    rb"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@(?:[a-z0-9-]+\.)+(?:[a-z]{2,}|xn--[a-z0-9-]+)\b",
    re.IGNORECASE,
)


def push_ranges(lines):
    for line in lines:
        _, local_oid, _, remote_oid = line.split()
        if local_oid.strip("0"):
            yield f"{remote_oid}..{local_oid}" if remote_oid.strip("0") else local_oid


def git_log(revision):
    result = subprocess.run(
        ["git", "log", "-z", "--format=%H%x00%ae%x00%ce%x00%B",
         "--end-of-options", revision, "--"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    fields = result.stdout.split(b"\0")
    if result.returncode or fields.pop() or len(fields) % 4:
        raise ValueError
    return zip(fields[0::4], fields[1::4], fields[2::4], fields[3::4])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pre-push", action="store_true")
    mode.add_argument("revision", nargs="?")
    args = parser.parse_args()

    failed = False
    try:
        revisions = push_ranges(sys.stdin) if args.pre_push else [args.revision]
        for revision in revisions:
            for commit, author, committer, message in git_log(revision):
                issues = []
                if not NOREPLY.fullmatch(author):
                    issues.append("author email must be GitHub no-reply")
                if not NOREPLY.fullmatch(committer):
                    issues.append("committer email must be GitHub no-reply")
                if EMAIL.search(message):
                    issues.append("commit message contains an email address")
                if issues:
                    failed = True
                    print(f"{commit[:12].decode()}: {', '.join(issues)}", file=sys.stderr)
    except ValueError:
        print("Couldn't check all outgoing commits. Fetch the remote and retry.", file=sys.stderr)
        return 1
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
