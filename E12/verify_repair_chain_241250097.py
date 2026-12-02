"""Offline audit of downloaded E12 repair inputs; never submits an API job.

Usage: python3 E12/verify_repair_chain_241250097.py --evidence CLIENT_DIR --out NEW_JSON
The request is the identity anchor. A result covers downloaded bytes and recorded
validation, not unprovided server source, containers, traces, or other artifacts.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit


class AuditError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise AuditError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def relative_uri(uri, job):
    require(isinstance(uri,str),'INVALID_ARTIFACT_URI')
    parsed=urlsplit(uri)
    name=unquote(parsed.path).removeprefix('/')
    require(parsed.scheme=='artifact' and parsed.netloc==job and
            not parsed.query and not parsed.fragment and bool(name) and
            not name.startswith('/') and '\\' not in name and
            all(p not in ('','..','.') for p in name.split('/')) and
            not PurePosixPath(name).is_absolute(),'INVALID_ARTIFACT_URI')
    return name


def verify_reference(root, ref, job):
    name=relative_uri(ref['uri'],job)
    path=root/name
    require(path.is_file() and not path.is_symlink(),'ARTIFACT_MISSING: '+name)
    require(path.resolve().is_relative_to(root.resolve()),'ARTIFACT_OUTSIDE_ROOT')
    require(sha(path)==ref['sha256'],'ARTIFACT_HASH_MISMATCH: '+name)
    require(path.stat().st_size==ref['bytes'],'ARTIFACT_SIZE_MISMATCH: '+name)
    return name


def verify_envelope(report, job, trace, commit, kind, image):
    require(isinstance(report,dict) and report.get('schema_version')=='e11e12-1','SCHEMA_MISMATCH')
    require(report.get('job_id')==job and report.get('trace_id')==trace,'JOB_TRACE_MISMATCH')
    require(report.get('status')=='SUCCEEDED' and report.get('kind')==kind,'STAGE_MISMATCH')
    require(report.get('commit')==commit,'STALE_REPORT')
    require(report.get('execution_image_id')==image,'IMAGE_MISMATCH')
    data=report.get('data')
    require(isinstance(data,dict),'SCHEMA_MISMATCH')
    if kind=='incremental-check':
        require(data.get('commit')==commit,'STALE_REPORT_DATA')
    elif 'commit' in data:
        require(data['commit']==commit,'STALE_REPORT_DATA')


def verify_input_report(root, repair, incremental, job, target):
    ref=repair['data']['input_report']
    require(relative_uri(ref['uri'],job)=='incremental-check.json','WRONG_REPAIR_INPUT')
    verify_reference(root,ref,job)
    require(incremental['commit']==target and incremental['data'].get('commit')==target,'STALE_REPAIR_INPUT')
    require(read(root/'incremental-check.json')==incremental,'INPUT_OBJECT_DIFFERS_FROM_BYTES')
    return ref


def finding_set(report):
    return {(f['type'],f['target'],f['dependency']) for f in report['findings']}


def verify_patch(text, edits, missing):
    require(bool(missing),'NO_MISSING_DEPENDENCIES')
    require({(e['target'],e['dependency']) for e in edits}==missing and
            len(edits)==len(missing) and all(e['style']=='direct' for e in edits),'REPAIR_EDITS_MISMATCH')
    lines=text.splitlines()
    require(lines[:2]==['--- a/Makefile','+++ b/Makefile'],'PATCH_FILE_MISMATCH')
    require(sum(x.startswith('@@ ') for x in lines)==1,'PATCH_HUNK_MISMATCH')
    require(len(lines)>3 and lines[2].startswith('@@ '),'PATCH_HUNK_MISMATCH')
    header=re.fullmatch(r'@@ -(\d+),(\d+) \+(\d+),(\d+) @@(?:.*)',lines[2])
    require(header is not None,'PATCH_HUNK_MISMATCH')
    require(all(x and x[0] in ' +-' for x in lines[3:]),'INVALID_PATCH_LINE')
    require(sum(x[0] in ' -' for x in lines[3:])==int(header[2]) and
            sum(x[0] in ' +' for x in lines[3:])==int(header[4]),'PATCH_HUNK_SIZE_MISMATCH')
    removed=[x[1:] for x in lines[2:] if x.startswith('-')]
    added=[x[1:] for x in lines[2:] if x.startswith('+')]
    require(len(removed)==len(added)==1,'PATCH_CHANGES_OUTSIDE_DECLARATION')
    def rule(line):
        require(':' in line and not line.startswith(('\t',' ')),'PATCH_NOT_DECLARATION')
        target,deps=line.split(':',1)
        return target, deps.split()
    old_target,old_deps=rule(removed[0]);new_target,new_deps=rule(added[0])
    require(old_target==new_target and all(t==new_target for t,_ in missing),'PATCH_TARGET_MISMATCH')
    require(len(new_deps)==len(set(new_deps)) and len(old_deps)==len(set(old_deps)), 'DUPLICATE_DEPENDENCY')
    require(set(old_deps).issubset(new_deps) and
            {(new_target,d) for d in set(new_deps)-set(old_deps)}==missing,'PATCH_DEPENDENCY_MISMATCH')
    return {'file':'Makefile','target':new_target,'removed_dependencies':[],
            'added_dependencies':sorted(d for _,d in missing),'other_changed_lines':0}


def audit(root):
    root=Path(root)
    request=read(root/'request.json')
    params=request['input']
    require(params['mode']=='e12' and params['project_profile']=='b08-e3-target','WRONG_SHARED_PROJECT_PROFILE')
    base,target=params['base'],params['target']
    require(all(re.fullmatch('[0-9a-f]{40}',v) for v in (base,target)) and base!=target,'INVALID_COMMIT')
    status=read(root/'status.json'); manifest=read(root/'artifacts.json');summary=read(root/'summary.json')
    job,trace=status['job_id'],status['trace_id'];image=manifest['execution_image_id']
    require(re.fullmatch('sha256:[0-9a-f]{64}',image) is not None,'INVALID_IMAGE_ID')
    require(status['request_hash']==hashlib.sha256(json.dumps(params,sort_keys=True).encode()).hexdigest(),'REQUEST_HASH_MISMATCH')
    require(status['idempotency_key']==request['idempotency_key'],'IDEMPOTENCY_KEY_MISMATCH')
    for obj in (status,manifest,summary):
        require(obj['job_id']==job and obj['trace_id']==trace and obj['status']=='SUCCEEDED','JOB_TRACE_STATUS_MISMATCH')
    for obj in (manifest,summary):
        require(obj['base_commit']==base and obj['target_commit']==target and obj['execution_image_id']==image,'RUN_IDENTITY_MISMATCH')
    refs={}
    for ref in manifest['artifacts']:
        name=relative_uri(ref['uri'],job)
        require(name not in refs,'DUPLICATE_MANIFEST_ARTIFACT')
        refs[name]=ref
    required=['full-check.json','baseline-full/actual-graph.json','incremental-check.json',
              'target-full/findings.json','repair.json','candidate.patch','recheck.json',
              'validation/validation.json','validation/program-output.json']
    checked=[]
    for name in required:
        require(name in refs,'MISSING_MANIFEST_REFERENCE: '+name)
        verify_reference(root,refs[name],job)
        sidecar=read(root/(name+'.http.json'))
        require(sidecar['http_status']==200 and sidecar['headers']['X-Content-SHA256']==sha(root/name),'HTTP_HASH_MISMATCH: '+name)
        require(summary['verified_sha256'][name]==sha(root/name),'SUMMARY_HASH_MISMATCH: '+name)
        checked.append({'path':name,'sha256':sha(root/name),'bytes':(root/name).stat().st_size})
    envelopes={name:read(root/(name+'.json')) for name in ('full-check','incremental-check','repair','recheck')}
    for name,env in envelopes.items():
        verify_envelope(env,job,trace,base if name=='full-check' else target,name,image)
        for ref in env['artifacts']:
            path=relative_uri(ref['uri'],job)
            require(path in refs and ref==refs[path],'STAGE_REFERENCE_MISMATCH: '+path)
            if path in required:verify_reference(root,ref,job)
    stages={s['name']:s['artifact'] for s in manifest['stages']}
    for name in envelopes:
        require(stages[name]==refs[name+'.json'],'STAGE_MANIFEST_MISMATCH')
    inc=envelopes['incremental-check'];repair=envelopes['repair'];recheck=envelopes['recheck']
    input_ref=verify_input_report(root,repair,inc,job,target)
    target_full=read(root/'target-full/findings.json')
    require(target_full['status']=='SUCCEEDED' and finding_set(inc['data'])==finding_set(target_full),'INCREMENTAL_FULL_FINDINGS_MISMATCH')
    missing={(t,d) for k,t,d in finding_set(inc['data']) if k=='MISSING'}
    # This independently pinned expectation is the B08 E3 target contract.
    require(missing=={('build/main.o','include/config.h'),('build/main.o','include/version.h')},'UNEXPECTED_B08_MISSING_SET')
    patch_summary=verify_patch((root/'candidate.patch').read_text(encoding='utf-8'),repair['data']['edits'],missing)
    verdict=read(root/'validation/validation.json')
    require(recheck['data']['validation']==verdict and verdict['accepted'] is True and
            all(verdict['checks'][k] is True for k in ('patch_applies','build','test','header_change','no_missing')) and
            verdict['error'] is None and verdict['rollback'] is False,'RECORDED_VALIDATION_FAILED')
    require(not any(f['type']=='MISSING' for f in recheck['data']['findings']),'MISSING_AFTER_REPAIR')
    output=read(root/'validation/program-output.json')
    require(output=={'initial':'10','after_header_change':'11'} and summary['program_output']==output,'RECORDED_PROGRAM_OUTPUT_MISMATCH')
    return {'passed':True,'job_id':job,'trace_id':trace,'base_commit':base,'target_commit':target,
            'execution_image_id':image,'input_report':input_ref,'patch':patch_summary,
            'verified_downloads':checked,'verified_download_count':len(checked),
            'manifest_artifact_count':len(refs),'manifest_artifacts_without_local_bytes':sorted(set(refs)-set(required)),
            'scope':'Offline verification of 9 leader-downloaded artifacts, their recorded HTTP hashes, same-job identity, actual incremental input and patch. Validation/output are B08 recorded results, not rerun by 097.',
            'limits':['Server deployment source and execution image provenance require B08 same-job confirmation.',
                      'Artifacts without local bytes, server Git bundle, full traces and independent E11-B are not audited by this script.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    require(not args.out.exists(),'OUTPUT_EXISTS')
    try:
        result=audit(args.evidence)
    except (AuditError,KeyError,TypeError,ValueError,OSError) as exc:
        result={'passed':False,'error_type':type(exc).__name__,'error':str(exc)}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print('REPAIR_CHAIN_PASS' if result['passed'] else 'REPAIR_CHAIN_FAIL',json.dumps({k:v for k,v in result.items() if k in ('job_id','trace_id','verified_download_count','error')},ensure_ascii=False))
    return 0 if result['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
