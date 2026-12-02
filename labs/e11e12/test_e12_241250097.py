"""097: offline repair-chain contract regressions; actual shared audit is separate."""
import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import pipeline

spec=importlib.util.spec_from_file_location('audit_e12_097',pipeline.ROOT/'E12/verify_repair_chain_241250097.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class RepairChain097(unittest.TestCase):
    job='job-contract-097'
    target='a'*40

    def input_case(self, root):
        report={'commit':self.target,'data':{'commit':self.target}}
        path=root/'incremental-check.json'
        path.write_text(json.dumps(report),encoding='utf-8')
        ref={'uri':f'artifact://{self.job}/incremental-check.json',
             'sha256':audit.sha(path),'bytes':path.stat().st_size}
        return {'data':{'input_report':ref}},report

    def test_actual_bytes_are_bound_to_repair_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repair,report=self.input_case(root)
            self.assertEqual(audit.verify_input_report(root,repair,report,self.job,self.target),repair['data']['input_report'])
            (root/'incremental-check.json').write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(audit.AuditError,'ARTIFACT_HASH_MISMATCH'):
                audit.verify_input_report(root,repair,report,self.job,self.target)

    def test_cross_job_and_traversal_uris_are_rejected(self):
        for uri in ('artifact://other/incremental-check.json',f'artifact://{self.job}/../x',
                    f'artifact://{self.job}/%2e%2e/x',f'artifact://{self.job}//x',
                    f'artifact://{self.job}/a%5cb',f'artifact://{self.job}/x?query=1'):
            with self.subTest(uri=uri),self.assertRaises(audit.AuditError):audit.relative_uri(uri,self.job)

    def test_fixed_md_cannot_replace_incremental_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repair,report=self.input_case(root)
            repair['data']['input_report']['uri']=f'artifact://{self.job}/fixed-md.json'
            with self.assertRaisesRegex(audit.AuditError,'WRONG_REPAIR_INPUT'):
                audit.verify_input_report(root,repair,report,self.job,self.target)

    def test_correct_hash_does_not_excuse_stale_inner_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repair,report=self.input_case(root)
            report['data']['commit']='b'*40
            path=root/'incremental-check.json';path.write_text(json.dumps(report),encoding='utf-8')
            repair['data']['input_report'].update(sha256=audit.sha(path),bytes=path.stat().st_size)
            with self.assertRaisesRegex(audit.AuditError,'STALE_REPAIR_INPUT'):
                audit.verify_input_report(root,repair,report,self.job,self.target)

    def test_size_is_checked_separately_from_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repair,report=self.input_case(root)
            repair['data']['input_report']['bytes']+=1
            with self.assertRaisesRegex(audit.AuditError,'ARTIFACT_SIZE_MISMATCH'):
                audit.verify_input_report(root,repair,report,self.job,self.target)

    def test_patch_adds_only_missing_declarations(self):
        text='--- a/Makefile\n+++ b/Makefile\n@@ -1,2 +1,2 @@\n-main.o: main.c\n+main.o: main.c config.h\n \tgcc -c main.c -o main.o\n'
        edits=[{'target':'main.o','dependency':'config.h','style':'direct'}]
        missing={('main.o','config.h')}
        self.assertEqual(audit.verify_patch(text,edits,missing)['added_dependencies'],['config.h'])
        bad=text.replace('main.c config.h','main.c config.h unrelated.h')
        with self.assertRaisesRegex(audit.AuditError,'PATCH_DEPENDENCY_MISMATCH'):audit.verify_patch(bad,edits,missing)
        bad=text.replace(' \tgcc -c main.c -o main.o','-\tgcc -c main.c -o main.o\n+\tfalse')
        with self.assertRaisesRegex(audit.AuditError,'PATCH_CHANGES_OUTSIDE_DECLARATION'):audit.verify_patch(bad,edits,missing)

    def test_same_job_envelope_requires_target_and_image(self):
        report={'schema_version':'e11e12-1','job_id':self.job,'trace_id':'trace-097',
                'commit':self.target,'kind':'incremental-check','status':'SUCCEEDED',
                'execution_image_id':'image-097','data':{'commit':self.target}}
        audit.verify_envelope(report,self.job,'trace-097',self.target,'incremental-check','image-097')
        for field,value in (('commit','b'*40),('execution_image_id','other'),('trace_id','other')):
            bad=copy.deepcopy(report);bad[field]=value
            with self.subTest(field=field),self.assertRaises(audit.AuditError):
                audit.verify_envelope(bad,self.job,'trace-097',self.target,'incremental-check','image-097')


if __name__=='__main__':unittest.main()
