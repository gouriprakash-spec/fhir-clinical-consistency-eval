import json
import unittest
import xml.etree.ElementTree as ET
from evals.data import ROOT,load_task,sha256,xml_as_json,canonical_json

class SampsonInputs(unittest.TestCase):
    def test_active_pair_and_source_hash(self):
        j=load_task('T09_ldl_sampson_json');x=load_task('T10_ldl_sampson_xml')
        manifest=json.loads((ROOT/'input/study/manifest.json').read_text())
        self.assertEqual(sha256(j['input_path'].read_bytes()),manifest['changes']['ldl_sampson']['source_sha256'])
        self.assertEqual(xml_as_json(ET.fromstring(x['input_text']),json.loads(j['input_text'])),canonical_json(json.loads(j['input_text'])))
        record=next(e['resource'] for e in json.loads(j['input_text'])['entry'] if e['resource']['id']==j['resource_id'])
        self.assertEqual(record['valueQuantity']['value'],2.8)
        self.assertEqual(record['code']['coding'][0]['code'],'39469-2')
        self.assertNotIn('LDL 3.6',j['input_text'])
    def test_main_study_contains_both_calculation_tasks(self):
        study=json.loads((ROOT/'input/study/manifest.json').read_text())
        self.assertEqual(len(study['tasks']),10)
        ids={t['task_id'] for t in study['tasks']}
        self.assertTrue({'T09_ldl_sampson_json','T10_ldl_sampson_xml'} <= ids)

if __name__=='__main__':unittest.main()
