#!/usr/bin/env python3
"""Aeropink Disk Explorer: read-only logical-size inventory."""
import argparse

VERSION = "0.1.0-beta"
import csv
import heapq
import html
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import time

CACHE_NAMES = {'cache', 'caches', 'code cache', 'gpucache', 'shadercache', 'temp', 'tmp', 'logs', 'npm-cache', 'pnpm-store', 'node_modules', '.gradle', '.m2', '.nuget', '.venv', '__pycache__'}
REPARSE = getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)

def linklike(s):
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, 'st_file_attributes', 0) & REPARSE)

def human(n):
    v = float(n)
    for unit in ('B', 'KiB', 'MiB', 'GiB', 'TiB', 'PiB'):
        if v < 1024 or unit == 'PiB':
            return f'{v:,.2f} {unit}'
        v /= 1024

def scan(root, top=30, exclude=(), progress=False):
    if top < 1: raise ValueError('top must be positive')
    root = Path(os.path.abspath(os.path.expanduser(str(root))))
    s = root.lstat()
    if linklike(s) or not stat.S_ISDIR(s.st_mode):
        raise ValueError('Root must be a real directory, not a link or reparse point')
    excluded = {x.casefold() for x in exclude}
    heaps = {k: [] for k in ('folders', 'files', 'candidates')}
    counts = dict(files=0, folders=0, skipped_links=0, excluded_dirs=0, skipped_special=0, errors=0)
    total = 0
    started = time.monotonic(); last = started
    def push(group, n, path):
        item = (n, str(path)); h = heaps[group]
        if len(h) < top: heapq.heappush(h, item)
        elif item > h[0]: heapq.heapreplace(h, item)
    # Iterative post-order: accumulate each child into its parent once.
    pending = [(root, False)]; sizes = {}; immediate = []
    while pending:
        path, closing = pending.pop()
        if closing:
            n = sizes.pop(path)
            if path != root:
                sizes[path.parent] += n
                push('folders', n, path)
                if path.parent == root: immediate.append((n, str(path)))
                if path.name.casefold() in CACHE_NAMES or path.name.casefold().endswith('-cache'):
                    push('candidates', n, path)
            continue
        counts['folders'] += 1; sizes[path] = 0; children = []
        try:
            with os.scandir(path) as entries:
                for e in entries:
                    try:
                        info = e.stat(follow_symlinks=False)
                        if linklike(info): counts['skipped_links'] += 1
                        elif stat.S_ISDIR(info.st_mode):
                            if e.name.casefold() in excluded: counts['excluded_dirs'] += 1
                            else: children.append(Path(e.path))
                        elif stat.S_ISREG(info.st_mode):
                            n = info.st_size; total += n; sizes[path] += n
                            counts['files'] += 1; push('files', n, e.path)
                        else: counts['skipped_special'] += 1
                    except OSError: counts['errors'] += 1
                    now = time.monotonic()
                    if progress and now-last >= .4:
                        print(f"\r{counts['files']:,} files | {counts['folders']:,} folders | {human(total)}", end='', file=sys.stderr, flush=True); last = now
        except OSError:
            if path == root: raise
            counts['errors'] += 1
        pending.append((path, True)); pending.extend((p, False) for p in reversed(children))
    if progress: print(file=sys.stderr)
    usage = shutil.disk_usage(root)
    def rows(items): return [{'path': p, 'bytes': n} for n,p in sorted(items, reverse=True)]
    return {'root': str(root), 'logical_bytes': total, 'volume': {'total_bytes': usage.total, 'used_bytes': usage.used, 'free_bytes': usage.free}, 'counts': counts, 'excluded_names': sorted(excluded), 'seconds': round(time.monotonic()-started, 3), 'top_level': rows(immediate)[:top], **{k:rows(v) for k,v in heaps.items()}}

NOTE = 'Logical file sizes, not physical allocation. Hard links may be counted more than once. Folder totals overlap; do not add them. Skipped/unreadable items are excluded. Cache names are investigation hints, not deletion recommendations. Reports may contain private paths.'

def render(r):
    lines = [f"Aeropink Disk Explorer | {r['root']}", f"Scanned: {human(r['logical_bytes'])} | Volume free: {human(r['volume']['free_bytes'])}", str(r['counts']), NOTE]
    for key in ('top_level','folders','files','candidates'):
        lines += ['', key.upper()] + [f"{human(x['bytes']):>14}  {x['path']}" for x in r[key]]
    return '\n'.join(lines) + '\n'

def write_report(path, r):
    # Exclusive creation: never overwrite an existing file.
    p = Path(path); ext = p.suffix.lower()
    if ext not in ('.json','.csv','.txt','.html'): raise ValueError('Report extension must be .json, .csv, .txt or .html')
    with p.open('x', encoding='utf-8-sig' if ext=='.csv' else 'utf-8', newline='') as f:
        if ext == '.json': json.dump(r, f, ensure_ascii=False, indent=2)
        elif ext == '.csv':
            w = csv.writer(f); w.writerow(['category','bytes','path'])
            for k in ('top_level','folders','files','candidates'):
                for x in r[k]:
                    # Prevent spreadsheet formula interpretation of a path.
                    value=x['path']; value="'"+value if value.lstrip().startswith(('=','+','-','@')) else value
                    w.writerow([k,x['bytes'],value])
        elif ext == '.html': f.write('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Aeropink Disk Explorer</title><style>body{font:16px system-ui;background:#141218;color:#eee;padding:2rem}pre{white-space:pre-wrap;overflow-wrap:anywhere}h1{color:#a78bfa}</style><h1>Disk Explorer</h1><pre>'+html.escape(render(r))+'</pre></html>')
        else: f.write(render(r))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--version', action='version', version=VERSION); p.add_argument('--interactive', action='store_true', help='Prompt for a folder and optional report'); p.add_argument('path', nargs='?', default=None); p.add_argument('--appdata', action='store_true', help='Scan Windows AppData'); p.add_argument('--top', type=int, default=30); p.add_argument('--exclude', action='append', default=[]); p.add_argument('--report', help='New .txt/.csv/.json/.html report')
    a=p.parse_args()
    if a.interactive:
        if a.path or a.appdata or a.report: p.error('--interactive cannot be combined with a path, --appdata or --report')
        try:
            print('Aeropink Disk Explorer | Read-only storage analysis')
            while True:
                entered = input(f'Folder path (press Enter for your user folder: {Path.home()}): ').strip().strip('"')
                candidate = Path(os.path.abspath(os.path.expanduser(entered or str(Path.home()))))
                try:
                    info = candidate.lstat()
                    if linklike(info) or not stat.S_ISDIR(info.st_mode):
                        raise ValueError('Choose a real directory, not a file or link')
                except (OSError, ValueError) as exc:
                    print(f'Invalid folder: {exc}. Try again, or press Ctrl+C to cancel.', file=sys.stderr)
                    continue
                a.path = str(candidate)
                break
            a.report = input('New report path (.html/.txt/.csv/.json, Enter = none): ').strip().strip('"') or None
        except (EOFError, KeyboardInterrupt): return 130
    if a.appdata and a.path: p.error('Choose a path or --appdata, not both')
    if a.appdata and os.name!='nt': p.error('--appdata requires Windows')
    if not 1<=a.top<=10000: p.error('--top must be 1–10000')
    try:
        r=scan(Path.home()/'AppData' if a.appdata else a.path or Path.home(), a.top, a.exclude, sys.stderr.isatty()); print(render(r))
        if a.report: write_report(a.report,r); print('Report:', a.report)
        return 0
    except (OSError, ValueError) as e: print(f'Error: {e}',file=sys.stderr); return 1
    except KeyboardInterrupt: print('\nCancelled.',file=sys.stderr); return 130

if __name__=='__main__': sys.exit(main())
