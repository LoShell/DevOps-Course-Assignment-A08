"""Run the 076 E10-A baseline or configuration experiment into a fresh OUT."""
import argparse
import csv
import hashlib
from pathlib import Path
from statistics import median

from lab import buildchecker, commit, fixture, run, save, scan


OBJECTS = ['main.o', 'helper.o']
ACTUAL = {'main.o': ['config.h', 'main.c'], 'helper.o': ['helper.c']}
DECLARED = {'main.o': ['main.c', 'unused.h'], 'helper.o': ['helper.c']}
FINDINGS = {('MISSING', 'main.o', 'config.h'), ('REDUNDANT', 'main.o', 'unused.h')}
SCENARIOS = {
    'unchanged': (None, None, None, False),
    'body': ('helper.c', 'return 0;', 'return 0+0;', False),
    'include': ('main.c', '#include "config.h"', '#include "config.h"\n#include "extra.h"', True),
    'declaration': ('Makefile', 'main.c unused.h', 'main.c unused.h config.h extra.h', False),
    'flags': ('Makefile', 'CFLAGS = -O0', 'CFLAGS = -O1', True),
    'header': ('config.h', '#define VALUE 1', '#include "extra.h"\n#define VALUE 1', True),
}


def replace(project, name, old, new):
    path = project / name
    text = path.read_text()
    assert text.count(old) == 1, (name, old)
    path.write_text(text.replace(old, new))


def findings(report):
    return {(x['type'], x['target'], x['dependency']) for x in report['findings']}


def pairs(project, old, folder, case, refresh, actual, declared, expected):
    rows = []
    for index in range(1, 6):
        inc, full = scan(project, old), scan(project)
        destination = folder / f'repeat-{index}'
        save(destination / 'incremental.json', inc)
        save(destination / 'full.json', full)
        for report in (inc, full):
            assert report['actual'] == actual, (case, report['actual'])
            assert report['declared'] == declared, (case, report['declared'])
            assert findings(report) == expected, (case, report['findings'])
        assert inc['commit'] == full['commit']
        assert inc['refreshed'] == (OBJECTS if refresh else []), inc
        assert inc['reused'] == ([] if refresh else OBJECTS), inc
        rows.append({
            'case': case, 'repeat': index, 'history_commit': old['commit'],
            'target_commit': inc['commit'], 'equal': True,
            'incremental_s': inc['elapsed_s'], 'full_s': full['elapsed_s'],
            'full_over_incremental': full['elapsed_s'] / inc['elapsed_s'],
            'reused': len(inc['reused']), 'refreshed': len(inc['refreshed']),
        })
    save(folder / 'latest.json', inc)
    print(f'{case}: 5 pairs, reused={inc["reused"]}, refreshed={inc["refreshed"]}', flush=True)
    return inc, rows


def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(out, rows):
    write_csv(out / 'results.csv', rows)
    summary = []
    for case in dict.fromkeys(row['case'] for row in rows):
        samples = [row for row in rows if row['case'] == case]
        result = {'case': case}
        for field in ('incremental_s', 'full_s', 'full_over_incremental'):
            values = [row[field] for row in samples]
            for name, statistic in [('median', median), ('min', min), ('max', max)]:
                result[f'{field}_{name}'] = statistic(values)
        summary.append(result)
    write_csv(out / 'performance-summary.csv', summary)


def dynamic_check(project, out, actual, expected):
    import json

    report = buildchecker(project, out)
    edges = json.loads((out / 'actual-graph.json').read_text())
    assert {target: sorted({edge['dependency'] for edge in edges
                            if edge['target'] == target}) for target in OBJECTS} == actual
    assert {(x['type'], x['target'], x['dependency']) for x in report['findings']
            if x['target'] in OBJECTS} == expected


def baseline(out):
    project = out / 'project'
    fixture(project)
    (out / 'baseline-build.log').write_text(run(['make', 'app'], project))
    old = scan(project)
    save(out / 'baseline.json', old)
    actual, declared, expected = ACTUAL, DECLARED, FINDINGS
    rows = []
    for case, (name, before, after, refresh) in SCENARIOS.items():
        if name:
            replace(project, name, before, after)
            commit(project, case)
        if case == 'include':
            actual = {**ACTUAL, 'main.o': ['config.h', 'extra.h', 'main.c']}
            expected = FINDINGS | {('MISSING', 'main.o', 'extra.h')}
        if case == 'declaration':
            declared = {**DECLARED, 'main.o': ['config.h', 'extra.h', 'main.c', 'unused.h']}
            expected = {('REDUNDANT', 'main.o', 'unused.h')}
        old, current = pairs(project, old, out / 'pairs' / case, case,
                             refresh, actual, declared, expected)
        rows.extend(current)
    summarize(out, rows)
    dynamic_check(project, out / 'final-buildchecker', actual, expected)
    save(out / 'gate.json', {'passed': True, 'pairs': len(rows), 'dynamic_verified': True})


def evidence_hashes(out):
    return {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob('*'))
            if p.is_file() and p.relative_to(out).parts[0] != 'project'}


def personal(out, dynamic=False):
    project = out / 'project'
    fixture(project)
    old = scan(project)
    save(out / 'baseline.json', old)
    replace(project, 'Makefile', 'CFLAGS = -O0', 'CFLAGS = -O0 -DMODE=1')
    commit(project, 'Enable MODE=1 at -O0')
    current, rows = pairs(project, old, out / 'pairs', 'mode-flag',
                          True, ACTUAL, DECLARED, FINDINGS)
    assert old['key']['flags'] == '-O0'
    assert current['key']['flags'] == '-O0 -DMODE=1'
    assert current['key'] != old['key']
    summarize(out, rows)
    if dynamic:
        dynamic_check(project, out / 'buildchecker', ACTUAL, FINDINGS)
    previous = evidence_hashes(out)
    replace(project, 'Makefile', 'CFLAGS = -O0 -DMODE=1', 'CFLAGS = -O2')
    rejected = commit(project, 'Try unsupported -O2 configuration')
    try:
        scan(project, current)
    except ValueError as error:
        assert str(error) == 'UNSUPPORTED_FLAGS', error
        print(f'Expected refusal: {error}', flush=True)
    else:
        raise AssertionError('Unsupported flags were accepted')
    assert evidence_hashes(out) == previous
    save(out / 'rejected.json', {'commit': rejected, 'error': 'UNSUPPORTED_FLAGS',
                                'unchanged_evidence_sha256': previous})
    replace(project, 'Makefile', 'CFLAGS = -O2', 'CFLAGS = -O0 -DMODE=1')
    commit(project, 'Restore supported MODE=1 configuration')
    recovered = scan(project, current)
    assert recovered['reused'] == OBJECTS and not recovered['refreshed']
    assert recovered['actual'] == ACTUAL and recovered['declared'] == DECLARED
    assert findings(recovered) == FINDINGS
    save(out / 'recovered.json', recovered)
    save(out / 'gate.json', {'passed': True, 'pairs': len(rows), 'dynamic_verified': dynamic})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('round', choices=('baseline', 'personal'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir()
    if args.round == 'baseline':
        baseline(args.out.resolve())
    else:
        personal(args.out.resolve(), dynamic=True)
    print(f'E10 {args.round} gate passed')


if __name__ == '__main__':
    main()
