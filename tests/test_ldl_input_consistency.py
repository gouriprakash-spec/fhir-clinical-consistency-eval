"""The unhinted LDL calculation input must not contain a stale narrative result."""
import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from evals.data import xml_as_json, canonical_json

ROOT=Path(__file__).resolve().parents[1]
LDL='612b7e6a-c902-45cb-b45c-d1894458a26b'

class LDLInputConsistency(unittest.TestCase):
    def test_results_table_matches_recorded_ldl(self):
        data=json.loads((ROOT/'input/study/Perturbation_5.json').read_text())
        resources=[entry['resource'] for entry in data['entry']]
        ldl=next(r for r in resources if r.get('id')==LDL)
        self.assertEqual(ldl['valueQuantity']['value'],2.8)
        composition=next(r for r in resources if r['resourceType']=='Composition')
        narrative=ET.fromstring(composition['section'][4]['text']['div'])
        row=next(node for node in narrative.iter() if node.get('id')==LDL)
        self.assertEqual(''.join(list(row)[1].itertext()),'2.8 mmol/L')
        for resource in resources:
            for note in resource.get('note',[]):
                self.assertNotRegex(note.get('text',''),r'LDL\s+3\.6\b')

    def test_xml_pair_is_equivalent_and_has_no_stale_ldl_row(self):
        data=json.loads((ROOT/'input/study/Perturbation_5.json').read_text())
        xml=ET.fromstring((ROOT/'input/study/Perturbation_5.xml').read_bytes())
        self.assertEqual(xml_as_json(xml,data),canonical_json(data))
        rows=[n for n in xml.iter() if n.tag.endswith('}tr') and n.get('id')==LDL]
        self.assertEqual(len(rows),1)
        self.assertEqual(''.join(list(rows[0])[1].itertext()),'2.8 mmol/L')
