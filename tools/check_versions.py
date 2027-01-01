#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''
    Check that every list changed since a given commit also got a higher version.

    MISP only updates a warninglist it already has when the version in list.json
    is higher than the one it stored, so a change without a new version never
    reaches existing instances.

    Usage: check_versions.py [base commit, default: origin/main]
'''
import json
import subprocess
import sys
from pathlib import Path
from typing import Iterator, Optional

REPO_DIR = Path(__file__).resolve().parents[1]


def git(*args: str) -> str:
    return subprocess.run(
        ['git', *args], cwd=REPO_DIR, check=True, stdout=subprocess.PIPE
    ).stdout.decode('utf-8')


def content(warninglist: dict) -> dict:
    # Everything but the version. Order and duplicates have no meaning.
    result = {k: v for k, v in warninglist.items() if k != 'version'}
    for key in ('list', 'matching_attributes'):
        if key in result:
            result[key] = sorted(set(result[key]))
    return result


def check(old: dict, new: dict) -> Optional[str]:
    if new['version'] < old['version']:
        return "version went down from {} to {}".format(old['version'], new['version'])
    if new['version'] == old['version'] and content(new) != content(old):
        return "content changed but the version is still {}".format(old['version'])
    return None


def check_repository(base: str) -> Iterator[str]:
    # What was merged after this branch started is not a change of this branch
    base = git('merge-base', base, 'HEAD').strip()
    # Only modified files: new lists have no version to compare to
    changed = git('diff', '--name-only', '--no-renames', '--diff-filter=M', '-z',
                  base, '--', 'lists/*/list.json')
    for path in filter(None, changed.split('\0')):
        try:
            old = json.loads(git('show', '{}:{}'.format(base, path)))
        except ValueError:
            # The change repairs a broken file, so there is nothing to compare to
            continue
        with (REPO_DIR / path).open(encoding='utf-8') as f:
            new = json.load(f)
        error = check(old, new)
        if error:
            yield "{}: {}".format(path, error)


if __name__ == '__main__':
    errors = list(check_repository(sys.argv[1] if len(sys.argv) > 1 else 'origin/main'))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print("Please set the version of these lists to today's date (YYYYMMDD), or to a "
              "higher number if that is not above the old version.", file=sys.stderr)
        sys.exit(1)
