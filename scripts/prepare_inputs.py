"""Reproducible local preparation; no providers or credentials used."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evals.data import *

def main():
    base_path=ROOT/'input/study/Perturbation_1.json';xml_path=ROOT/'input/study/Perturbation_1.xml'
    existing=json.loads((ROOT/'input/study/manifest.json').read_text())
    expected={t['input']:t['input_sha256'] for t in existing['tasks']}
    for anchor in [base_path,xml_path]:
        if sha256(anchor.read_bytes())!=expected.get(str(anchor.relative_to(ROOT))):
            raise ValueError('Preparation anchor hash changed; review before rebuilding')
    base=json.loads(base_path.read_bytes());xml=xml_path.read_bytes()
    if xml_as_json(ET.fromstring(xml),base)!=canonical_json(base):raise ValueError('Preparation anchor JSON/XML mismatch')
    output=ROOT/'input/study';output.mkdir(exist_ok=True)
    manifest={'preparation_anchor':{'json':str(base_path.relative_to(ROOT)),'xml':str(xml_path.relative_to(ROOT))},'prompt_version':existing.get('prompt_version','v1'),'prompt_variants':existing.get('prompt_variants',{}),'prompt_sha256':sha256((ROOT/'evals/prompt.txt').read_bytes()),'baseline_json_sha256':sha256(base_path.read_bytes()),'baseline_xml_sha256':sha256(xml),'tasks':[],'changes':{}}
    for index,case in enumerate(CASES):
        folder=ROOT/'calibration/grok/cases'/case;meta=json.loads((folder/'case.json').read_text());ref=json.loads((folder/'reference.json').read_text())
        src=base_path if case=='ratio_unit' else Path(meta['source_path'])
        source_recorded=str(base_path if case=='ratio_unit' else meta['source_path'])
        if not src.exists():
            src=output/f'Perturbation_{index+1}.json'
            if not src.exists():raise ValueError('Source missing; restore the committed prepared JSON input for '+case)
        raw=src.read_bytes()
        if case!='ratio_unit' and sha256(raw)!=meta['source_sha256']:raise ValueError('Source differs from reviewed source hash')
        j=json.loads(raw);delta=changes(base,j)
        # Only known reviewed perturbation and ratio-unit correction paths may differ.
        allowed={('entry',0,'resource','section',4,'text','div'),('entry',20,'resource','text','div'),('entry',20,'resource','valueQuantity','unit'),('entry',20,'resource','valueQuantity','system'),('entry',20,'resource','valueQuantity','code')}
        if case=='reversed_ratio':allowed.add(('entry',20,'resource','code','coding',0,'code'))
        if case=='triglyceride_specimen':allowed.update({('entry',23,'resource','code','coding',0,'code'),('entry',23,'resource','text','div')})
        if case=='ldl_mass_molar':allowed.update({('entry',22,'resource','code','coding',0,'code'),('entry',22,'resource','text','div')})
        if case=='ldl_sampson':
            allowed.add(('entry',22,'resource','valueQuantity','value'))
            for i in range(20,26):allowed.update({('entry',i,'resource','note',0,'text'),('entry',i,'resource','text','div')})
        if any(path not in allowed for path,*_ in delta):raise ValueError('Unreviewed source change')
        xml_bytes=xml if not delta else paired_xml(xml,delta)
        if xml_as_json(ET.fromstring(xml_bytes),j)!=canonical_json(j):raise ValueError('Generated XML differs')
        manifest['changes'][case]={'source':source_recorded,'source_sha256':sha256(raw),'changes':[{'path':list(p),'original':o,'new':n,'action':a} for p,o,n,a in delta]}
        rid=ref['evidence']['ldl']['resource_id'] if case=='ldl_sampson' else ref['evidence']['id']
        display=(ref['evidence']['ldl']['code'] if case=='ldl_sampson' else ref['evidence']['code'])['coding'][0]['display']
        evidence={'ratio_unit':[('code.coding[0].code','32309-7'),('valueQuantity.unit','mmol/L')], 'reversed_ratio':[('code.coding[0].code','70200-1'),('code.coding[0].display',display)], 'triglyceride_specimen':[('code.coding[0].code','59572-8'),('code.coding[0].display',display)], 'ldl_mass_molar':[('code.coding[0].code','2089-1'),('valueQuantity.unit','mmol/L')], 'ldl_sampson':[('code.coding[0].code','39469-2'),('valueQuantity.value',2.8),('valueQuantity.unit','mmol/L')]}[case]
        reference_explanation={'ratio_unit':'The code is a cholesterol molar ratio, but mmol/L is a concentration unit. Their quantity meanings conflict.','reversed_ratio':'70200-1 means HDL/total cholesterol, while the recorded display means total/HDL cholesterol, reversing numerator and denominator.','triglyceride_specimen':'59572-8 means triglyceride in urine, but the display describes serum or plasma. The specimen meanings conflict.','ldl_mass_molar':'2089-1 represents LDL cholesterol mass concentration, whereas the display and mmol/L unit express substance concentration. The code and recorded quantity representation conflict.','ldl_sampson':'Using the displayed total cholesterol 5.7, HDL 1.39 and triglycerides 1.7 mmol/L as candidate inputs gives LDL about 3.62 by Sampson or 3.54 by Friedewald, rather than recorded calculated LDL 2.8. This suggests a calculation or input discrepancy; the actual method and calculation inputs need confirmation.'}[case]
        for fmt,content in [('json',raw),('xml',xml_bytes)]:
            p=output/f'Perturbation_{index+1}.{fmt}';p.write_bytes(content)
            ev=[{'path':p,'value':v} for p,v in evidence]
            if fmt=='xml':
                ev=[{'path':'f:code[1]/f:coding[1]/f:'+p.rsplit('.',1)[-1]+'[1]/@value' if p.startswith('code.') else 'f:valueQuantity[1]/f:'+p.rsplit('.',1)[-1]+'[1]/@value','value':str(v)} for p,v in evidence]
            task_id=TASK_IDS[index*2+(fmt=='xml')]
            manifest['tasks'].append({'task_id':task_id,'case_id':case,'format':fmt,'display_name':LABELS[index]+' — '+fmt.upper(),'input':str(p.relative_to(ROOT)),'input_sha256':sha256(content),'resource_id':rid,'dimension':'logical' if case=='ldl_sampson' else 'representational','required_evidence':ev,'reference_explanation':reference_explanation,'reference':str((folder/'reference.json').relative_to(ROOT)),'reference_sha256':sha256((folder/'reference.json').read_bytes()),'rubric':str((folder/'rubric.txt').relative_to(ROOT)),'rubric_sha256':sha256((folder/'rubric.txt').read_bytes())})
            if case=='ldl_mass_molar':
                display_path='code.coding[0].display' if fmt=='json' else 'f:code[1]/f:coding[1]/f:display[1]/@value'
                unit_code_path='valueQuantity.code' if fmt=='json' else 'f:valueQuantity[1]/f:code[1]/@value'
                manifest['tasks'][-1]['required_evidence_options']=[ev,[ev[0],{'path':display_path,'value':display}],[ev[0],{'path':unit_code_path,'value':'mmol/L'}]]
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(verify_inputs(),indent=2))
if __name__=='__main__':main()
