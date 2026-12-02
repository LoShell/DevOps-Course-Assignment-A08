"""Audit real E11 versioned reports and deterministic consumer counterexamples.

Requires the course image, gcc/strace, and SYS_PTRACE. Every output directory
must be new. Counterexamples are derived copies; original reports are retained.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import pipeline
from lab import fixture, commit


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(out):
    out=Path(out)
    if out.exists():
        raise ValueError('Use a fresh audit output directory')
    out.mkdir(parents=True)
    project=out/'project'
    fixture(project)
    base=pipeline.command(['git','rev-parse','HEAD'],project,out/'base-resolve.log')
    (project/'helper.c').write_text('int helper(void){return 0+0;}\n')
    target=commit(project,'097: body-only target for report-version audit')
    request={'mode':'e11-a','repo':str(project),'base':base,'target':target}
    evidence=out/'integration'
    result=pipeline.execute(request,evidence)
    if result['status']!='SUCCEEDED':
        raise AssertionError(result)
    full=json.loads((evidence/'full-check.json').read_text())
    original=json.loads((evidence/'incremental-check.json').read_text())
    cache=json.loads((evidence/'baseline-cache.json').read_text())
    actual={'main.o':['config.h','main.c'],'helper.o':['helper.c']}
    declared={'main.o':['main.c','unused.h'],'helper.o':['helper.c']}
    expected=[('MISSING','main.o','config.h'),('REDUNDANT','main.o','unused.h')]
    for stage,wanted in ((full,base),(original,target)):
        assert stage['commit']==wanted
        assert stage['job_id']==result['job_id'] and stage['trace_id']==result['trace_id']
    assert original['data']['commit']==target
    assert cache['actual']==original['data']['actual']==actual
    assert original['data']['declared']==declared
    assert original['data']['reused']==['main.o','helper.o'] and original['data']['refreshed']==[]
    assert pipeline.normalized(original['data']['findings'])==expected
    assert pipeline.normalized(json.loads((evidence/'target-full/findings.json').read_text())['findings'])==expected
    for name in ('baseline-full','target-full'):
        edges=json.loads((evidence/name/'actual-graph.json').read_text())
        projected={t:sorted({e['dependency'] for e in edges if e['target']==t}) for t in actual}
        assert projected==actual
    original_hash=digest(evidence/'incremental-check.json')
    stale=copy.deepcopy(original);stale['data']['commit']=base
    missing=copy.deepcopy(original);del missing['data']['commit']
    nonobject=copy.deepcopy(original);nonobject['data']=[]
    old_outer=copy.deepcopy(original);old_outer['commit']=base
    wrong_kind=copy.deepcopy(original);wrong_kind['kind']='repair'
    fixed=copy.deepcopy(original);fixed['kind']='fixed-md'
    fixed_stale=copy.deepcopy(fixed);fixed_stale['data']['commit']=base
    cases=[
        ('current-incremental',original,target,'incremental-check',None,False),
        ('inner-commit-stale',stale,target,'incremental-check','STALE_REPORT',False),
        ('missing-inner-commit',missing,target,'incremental-check','SCHEMA_MISMATCH',False),
        ('nonobject-data',nonobject,target,'incremental-check','SCHEMA_MISMATCH',False),
        ('outer-commit-stale',old_outer,target,'incremental-check','STALE_REPORT',False),
        ('wrong-artifact-kind',wrong_kind,target,'incremental-check','ARTIFACT_TYPE_MISMATCH',False),
        ('fixed-md-current',fixed,target,'fixed-md',None,False),
        ('fixed-md-inner-stale',fixed_stale,target,'fixed-md','STALE_REPORT',False),
        ('full-check-without-data-commit',full,base,'full-check',None,False),
        ('nonobject-envelope',[],target,'incremental-check','SCHEMA_MISMATCH',False),
        ('wrong-content-hash',original,target,'incremental-check','ARTIFACT_HASH_MISMATCH',True),
    ]
    outcomes=[]
    for name,report,wanted,kind,expected_code,bad_hash in cases:
        file=out/'counterexamples'/(name+'.json')
        pipeline.save(file,report)
        sha=digest(file)
        observed=None;exception=None
        try:
            loaded=pipeline.load_artifact(file,'0'*64 if bad_hash else sha)
            pipeline.check_envelope(loaded,wanted,kind)
        except pipeline.Failure as exc:
            observed=exc.code
        except Exception as exc:
            observed='UNEXPECTED_EXCEPTION'
            exception={'type':type(exc).__name__,'message':str(exc)}
        passed=observed==expected_code
        item={'case':name,'artifact_sha256':sha,'expected_code':expected_code,
              'observed_code':observed,'accepted':observed is None,'passed':passed,
              'expected_commit':wanted,'expected_kind':kind,
              'origin':'Derived counterexample or valid copy of this real E11 report; not an independent B-track run'}
        if exception:item['exception']=exception
        outcomes.append(item)
        pipeline.save(out/'consumer-outcomes.json',outcomes)
        print('VERSION_CASE',name,'expected=',expected_code,'observed=',observed,'passed=',passed,flush=True)
    target_project=evidence/'target-project'
    makefile_hash=digest(target_project/'Makefile')
    downstream=None
    try:
        pipeline.patch(target_project,stale['data'])
    except ValueError as exc:
        downstream=str(exc)
    assert downstream=='STALE_REPORT'
    assert digest(target_project/'Makefile')==makefile_hash
    assert digest(evidence/'incremental-check.json')==original_hash
    gate={'passed':all(x['passed'] for x in outcomes),'cases':len(outcomes),
          'base_commit':base,'target_commit':target,'job_id':result['job_id'],'trace_id':result['trace_id'],
          'original_incremental_sha256':original_hash,'outcomes':outcomes,
          'downstream_patch_guard':downstream,
          'scope':'General envelope consumer validation. Existing patch() independently rejects stale payloads; this audit does not claim an end-to-end MDFixer bypass.'}
    pipeline.save(out/'gate.json',gate)
    print('VERSION_AUDIT_PASS' if gate['passed'] else 'VERSION_AUDIT_FAIL',flush=True)
    return gate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    return 0 if audit(args.out)['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
