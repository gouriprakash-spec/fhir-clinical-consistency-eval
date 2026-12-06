import copy
import json
import unittest
from pathlib import Path
from evals.data import verify_inputs, load_task, TASK_IDS, canonical_xml, sha256, xml_as_json
from evals.grading import assess, resolve_evidence

ROOT=Path(__file__).resolve().parents[1]

def answer(task):
    finding={'resource_id':task['resource_id'],'dimension':task['dimension'],'certainty':'supported','explanation':task['reference_explanation'],'evidence':copy.deepcopy(task['required_evidence'])}
    if task.get('prompt_version')=='v3':finding['recommended_action']=''
    return {'findings':[finding]}

class Inputs(unittest.TestCase):
    def test_all_pairs_equivalent(self):
        report=verify_inputs()
        self.assertEqual(len(report['tasks']),10)
        self.assertEqual(len(report['pairs']),5)
    def test_target_and_no_accumulation(self):
        for task_id in TASK_IDS:
            t=load_task(task_id)
            self.assertEqual(t['input_sha256'],sha256(t['input_path'].read_bytes()))
            if t['case_id']!='ratio_unit':
                if t['format']=='json':
                    r=next(e['resource'] for e in json.loads(t['input_text'])['entry'] if e['resource']['id']=='b0187efd-5f9b-474d-87bc-efebf877449a')
                    self.assertEqual(r['valueQuantity'],{'value':4.1})
    def test_changed_input_rejected_by_hash_guard(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import shutil
        import evals.data as module
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for rel in ['input/study','calibration/grok/cases']:
                shutil.copytree(ROOT/rel,root/rel)
            (root/'evals').mkdir();shutil.copyfile(ROOT/'evals/prompt.txt',root/'evals/prompt.txt')
            target=root/'input/study/Perturbation_1.json';target.write_text(target.read_text()+' ')
            with patch.object(module,'ROOT',root),self.assertRaisesRegex(ValueError,'Input hash changed'):
                module.load_task(TASK_IDS[0])
    def test_source_narratives_preserved(self):
        self.assertEqual(canonical_xml('<div xmlns="http://www.w3.org/1999/xhtml"><p>A</p></div>'),canonical_xml('<x:div xmlns:x="http://www.w3.org/1999/xhtml"><x:p>A</x:p></x:div>'))

    def test_unexpected_primitive_xml_data_rejected(self):
        import xml.etree.ElementTree as ET
        node=ET.fromstring('<Observation xmlns="http://hl7.org/fhir"><status value="final"><extension url="unexpected"/></status></Observation>')
        with self.assertRaises(ValueError):xml_as_json(node,{'resourceType':'Observation','status':'final'})

class Grading(unittest.TestCase):
    def test_reference_passes_every_task(self):
        for task_id in TASK_IDS:
            with self.subTest(task=task_id):
                t=load_task(task_id);a=assess(json.dumps(answer(t)),t)
                self.assertEqual([a[k] for k in ['format','resource','dimension','evidence']],[1,1,1,1])
    def test_source_types_and_fabricated_values(self):
        for task_id in TASK_IDS:
            t=load_task(task_id);response=answer(t)
            for e in response['findings'][0]['evidence']:
                self.assertEqual(resolve_evidence(t,e['path']),e['value'])
            response['findings'][0]['evidence'][0]['value']='fabricated'
            self.assertEqual(assess(json.dumps(response),t)['evidence'],0)
    def test_no_combining_findings(self):
        t=load_task(TASK_IDS[0]);a=answer(t)
        extra=copy.deepcopy(a['findings'][0]);extra['resource_id']='unrelated'
        a['findings'][0]['dimension']='logical';a['findings'][0]['evidence']=[]
        a['findings'].append(extra)
        result=assess(json.dumps(a),t)
        self.assertEqual(result['resource'],1);self.assertEqual(result['dimension'],0);self.assertEqual(result['evidence'],0)
    def test_multiple_target_findings_ambiguous(self):
        t=load_task(TASK_IDS[0]);a=answer(t);a['findings']*=2
        r=assess(json.dumps(a),t)
        self.assertEqual(r['match_status'],'ambiguous');self.assertIsNone(r['dimension']);self.assertIsNone(r['evidence'])
    def test_missing_and_malformed(self):
        t=load_task(TASK_IDS[0])
        r=assess('{"findings":[]}',t);self.assertEqual(r['resource'],0);self.assertIsNone(r['finding'])
        r=assess('not JSON',t);self.assertEqual(r['format'],0);self.assertIsNone(r['resource'])
    def test_fences_fail_format_but_not_content(self):
        t=load_task(TASK_IDS[0]);r=assess('```json\n'+json.dumps(answer(t))+'\n```',t)
        self.assertEqual(r['format'],0);self.assertEqual(r['evidence'],1)
    def test_dimension_independent_from_explanation(self):
        t=load_task(TASK_IDS[0]);a=answer(t);a['findings'][0]['dimension']='temporal';a['findings'][0]['explanation']=''
        r=assess(json.dumps(a),t);self.assertEqual(r['dimension'],0);self.assertEqual(r['evidence'],1)
    def test_object_evidence_accepted(self):
        t=load_task(TASK_IDS[0]);a=answer(t)
        a['findings'][0]['evidence']=[{'path':'code','value':resolve_evidence(t,'code')},{'path':'valueQuantity','value':resolve_evidence(t,'valueQuantity')}]
        self.assertEqual(assess(json.dumps(a),t)['evidence'],1)
    def test_ucum_code_can_localize_ratio_unit(self):
        for task_id in TASK_IDS[:2]:
            t=load_task(task_id);a=answer(t)
            e=a['findings'][0]['evidence'][1]
            e['path']=e['path'].replace('valueQuantity.unit','valueQuantity.code').replace('f:unit[1]','f:code[1]')
            self.assertEqual(assess(json.dumps(a),t)['evidence'],1)
    def test_ldl_tasks_and_alternative_evidence(self):
        for task_id in ['T07_ldl_mass_molar_json','T08_ldl_mass_molar_xml']:
            t=load_task(task_id)
            self.assertEqual(t['case_id'],'ldl_mass_molar')
            self.assertEqual(t['resource_id'],'612b7e6a-c902-45cb-b45c-d1894458a26b')
            for evidence in t['required_evidence_options']:
                a=answer(t);a['findings'][0]['evidence']=copy.deepcopy(evidence)
                self.assertEqual(assess(json.dumps(a),t)['evidence'],1)
            a=answer(t);a['findings'][0]['evidence']=a['findings'][0]['evidence'][:1]
            self.assertEqual(assess(json.dumps(a),t)['evidence'],0)
    def test_ldl_does_not_retain_other_perturbations(self):
        t=load_task('T07_ldl_mass_molar_json')
        resources={e['resource']['id']:e['resource'] for e in json.loads(t['input_text'])['entry']}
        self.assertEqual(resources['b0187efd-5f9b-474d-87bc-efebf877449a']['code']['coding'][0]['code'],'32309-7')
        self.assertEqual(resources['15bd8c0c-fa53-4f5b-994b-487c7db3dc78']['code']['coding'][0]['code'],'14927-8')
        self.assertEqual(resources[t['resource_id']]['code']['coding'][0]['code'],'2089-1')
    def test_sampson_has_no_special_context_and_primary_evidence_typed(self):
        for tid in ['T09_ldl_sampson_json','T10_ldl_sampson_xml']:
            t=load_task(tid)
            self.assertEqual(t['dimension'],'logical')
            self.assertEqual(t['task_prompt_text'],t['prompt_text'])
            self.assertNotIn('Sampson',t['task_prompt_text'])
            self.assertNotIn('TC/0.948',t['task_prompt_text'])
            self.assertNotIn('3.615745',t['task_prompt_text'])
            self.assertEqual(assess(json.dumps(answer(t)),t)['evidence'],1)
            a=answer(t);a['findings'][0]['evidence']=[a['findings'][0]['evidence'][0]]
            self.assertEqual(assess(json.dumps(a),t)['evidence'],0)
            if t['format']=='xml':
                self.assertEqual(t['required_evidence'][1]['value'],'2.8')
    def test_xml_literal_string_type(self):
        t=load_task(TASK_IDS[1]);a=answer(t)
        a['findings'][0]['evidence'][0]['value']=32309.7
        self.assertEqual(assess(json.dumps(a),t)['evidence'],0)

if __name__=='__main__':unittest.main()
