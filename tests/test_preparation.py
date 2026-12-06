import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import evals.data as data
from scripts import prepare_inputs

class Preparation(unittest.TestCase):
    def test_rebuild_without_deleted_baselines_or_external_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for rel in ['input/study','calibration/grok/cases']:
                shutil.copytree(data.ROOT/rel,root/rel)
            (root/'evals').mkdir();shutil.copyfile(data.ROOT/'evals/prompt.txt',root/'evals/prompt.txt')
            for p in (root/'calibration/grok/cases').glob('*/case.json'):
                d=json.loads(p.read_text())
                if 'source_path' in d:d['source_path']=str(root/'unavailable'/p.parent.name)
                p.write_text(json.dumps(d))
            before={p.name:p.read_bytes() for p in (root/'input/study').glob('Perturbation_*.*')}
            with patch.object(prepare_inputs,'ROOT',root),patch.object(data,'ROOT',root):prepare_inputs.main()
            self.assertEqual(before,{p.name:p.read_bytes() for p in (root/'input/study').glob('Perturbation_*.*')})
            self.assertFalse((root/'input/Patricia Jordana_Baseline.json').exists())
    def test_modified_anchor_is_not_blessed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);shutil.copytree(data.ROOT/'input/study',root/'input/study')
            p=root/'input/study/Perturbation_1.json';p.write_bytes(p.read_bytes()+b' ')
            with patch.object(prepare_inputs,'ROOT',root),self.assertRaisesRegex(ValueError,'anchor hash'):
                prepare_inputs.main()

if __name__=='__main__':unittest.main()
