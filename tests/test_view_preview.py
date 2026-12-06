"""Exercise the real patched viewer projection with preview-only cache rows."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import inspect_ai
from scripts import prepare_inspect_view


class ViewerPreviewIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'):
            raise unittest.SkipTest('Node is needed to exercise the viewer JavaScript')
        asset=Path(inspect_ai.__file__).parent/'_view/dist/assets/index.js'
        backup=asset.with_suffix('.js.micro1-original')
        pristine=(backup if backup.exists() else asset).read_text()
        with tempfile.TemporaryDirectory(prefix='micro1-view-patch-') as directory:
            package=Path(directory)/'inspect_ai'
            output=package/'_view/dist/assets/index.js'
            output.parent.mkdir(parents=True)
            output.write_text(pristine)
            # Apply the project patch to a disposable package, never the installed viewer.
            with patch.object(inspect_ai,'__file__',str(package/'__init__.py')), patch.dict('sys.modules',{'prepare_inspect_view':prepare_inspect_view}), contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(Path('scripts/patch_inspect_view.py').resolve()))
            source=output.read_text()
        cls.sort_runtime=source.split('var micro1ModelInfo =',1)[1].split('var primaryModelValue =',1)[0]
        def region(name):
            return source.split('//#region '+name+'\n',1)[1].split('//#endregion',1)[0]
        types=region('src/client/utils/type-utils.ts')
        row=region('src/app/log-list/grid/logListRow.ts')
        records=region('src/client/database/schema.ts').split('var DB_VERSION',1)[0]
        transport=source.split('\tconst toLogPreview = (header) => {',1)[1].split('\n\tconst get_log_bytes',1)[0]
        transport='const transportPreview = (header) => {'+transport
        cls.runtime='const assert=require("node:assert/strict"); const headlineMetric=()=>undefined; const modelRoleNames=()=>undefined;\n'+types+'\n'+records+'\n'+transport+'\n'+row
        cls.fixture={
            'status':'success','version':2,
            'eval':{'task':'T01_ratio_unit_json','task_display_name':'Ratio/unit mismatch — JSON','model':'google/gemini-4-argon','metadata':{'micro1_view':{
                'view_status':'Execution Completed','review_status':'Pending review','input_format':'JSON','trial':1,
                'resource_identification':1,'dimension_classification':1,'evidence_localization':1,'format_compliance':1,
                'explanation_correctness':'Correct (5)','corrective_action_recommended':'No (0)',
                'corrective_action_text':'Verify the recorded unit.','corrective_action_text_source':'recommended_action',
                'target_explanation':'The coded ratio conflicts with the concentration unit.','judge_rationale':'Source supports the conflict.'}}}}

    def run_js(self,body):
        setup='\nconst header='+json.dumps(self.fixture)+'; const item=log=>({type:"file",id:"g-json",name:"g-json.eval",log});\n'
        result=subprocess.run(['node','-e',self.runtime+setup+body],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr[-2000:])

    def test_default_order_is_format_then_case_then_model(self):
        script='const assert=require("node:assert/strict");var micro1ModelInfo ='+self.sort_runtime+'''
const labels=['Ratio/unit mismatch','Reversed cholesterol ratio','Triglyceride specimen mismatch','LDL mass/molar mismatch','Sampson LDL calculation mismatch'];
const rows=[];
for(const format of ['XML','JSON'])for(const label of [...labels].reverse())for(const model of ['Claude Fable 5.1','GPT-6 Astra','Gemini 4 Argon'])rows.push({task:label+' — '+format,model});
rows.sort((a,b)=>micro1TaskCompare(a.task,b.task)||micro1ModelCompare(a.model,b.model));
assert.equal(rows.length,30);
for(let i=0;i<30;i++){
 assert.equal(rows[i].task,labels[Math.floor((i%15)/3)]+' — '+(i<15?'JSON':'XML'));
 assert.equal(rows[i].model,['Gemini 4 Argon','GPT-6 Astra','Claude Fable 5.1'][i%3]);
}
'''
        result=subprocess.run(['node','-e',script],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr[-2000:])

    def test_both_preview_paths_show_complete_rows_without_opening_a_log(self):
        self.run_js('''
for (const project of [toLogPreview, transportPreview]) {
    const cached=fromLogRecord(JSON.parse(JSON.stringify(toLogRecord({name:"g-json.eval",...previewTier(project(header))}))));
    const row=buildLogListRow(item(cached));
    assert.equal(row.task,header.eval.task_display_name);
    assert.equal(row.model,"google/gemini-4-argon");
    for (const [key,value] of Object.entries(header.eval.metadata.micro1_view)) assert.equal(row[key],value,key);
}
''')

    def test_preview_refresh_preserves_existing_full_details(self):
        self.run_js('''
const full={name:"g-json.eval",header,...previewTier(toLogPreview(header))};
const refreshed={...full,...previewTier({status:"success",task:header.eval.task,model:header.eval.model})};
const row=buildLogListRow(item(refreshed));
assert.equal(row.task,header.eval.task_display_name);
for (const [key,value] of Object.entries(header.eval.metadata.micro1_view)) assert.equal(row[key],value,key);
''')

    def test_full_details_override_an_older_preview(self):
        self.run_js('''
const preview=previewTier(toLogPreview(header));
const newer=JSON.parse(JSON.stringify(header));
newer.eval.metadata.micro1_view.review_status="Reviewed";
const row=buildLogListRow(item({...preview,header:newer}));
assert.equal(row.review_status,"Reviewed");
assert.equal(row.view_status,"Execution Completed");
''')
