"""Pinned study inputs and strict JSON-guided FHIR XML equivalence checks."""
import copy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
FHIR='http://hl7.org/fhir';XHTML='http://www.w3.org/1999/xhtml'
NS={'f':FHIR,'xhtml':XHTML}
CASES=['ratio_unit','reversed_ratio','triglyceride_specimen','ldl_mass_molar','ldl_sampson']
TASK_IDS=[f'T{i*2+j+1:02d}_{case}_{fmt}' for i,case in enumerate(CASES) for j,fmt in enumerate(['json','xml'])]
LABELS=['Ratio/unit mismatch','Reversed cholesterol ratio','Triglyceride specimen mismatch','LDL mass/molar mismatch','Sampson LDL calculation mismatch']

def sha256(data):return hashlib.sha256(data).hexdigest()
def canonical_xml(text):
    node=ET.fromstring(text);node.tail=None
    return ET.canonicalize(ET.tostring(node,encoding='unicode'),rewrite_prefixes=True)

def xml_as_json(node,template):
    """Use JSON shapes for arrays and primitive types; reject unexpected XML data."""
    if not isinstance(template,(dict,list)):
        if 'value' not in node.attrib:raise ValueError('Missing primitive value')
        v=node.attrib['value']
        if isinstance(template,bool):
            if v not in ['true','false']:raise ValueError('Invalid boolean')
            return v=='true'
        if isinstance(template,int):return int(v)
        if isinstance(template,float):return float(v)
        return v
    if not isinstance(template,dict):raise ValueError('Array requires its parent')
    result={};used=set()
    if 'resourceType' in template:
        if node.tag!='{'+FHIR+'}'+template['resourceType']:raise ValueError('Resource type mismatch')
        result['resourceType']=template['resourceType']
    for key,value in template.items():
        if key=='resourceType':continue
        if key in node.attrib:
            result[key]=node.attrib[key];used.add('@'+key);continue
        element_key=key[1:] if key.startswith('_') else key
        children=[c for c in node if c.tag=='{'+(XHTML if key=='div' else FHIR)+'}'+element_key]
        if not children:raise ValueError('Missing XML key '+key)
        used.update(id(c) for c in children)
        def convert(child,guide):
            if key.startswith('_'):
                child=copy.deepcopy(child);child.attrib.pop('value',None)
                return xml_as_json(child,guide)
            if key!='div' and not isinstance(guide,(dict,list)) and (len(child) or set(child.attrib)!={'value'}) and '_'+key not in template:
                raise ValueError('Unexpected primitive metadata '+key)
            if key=='div':return canonical_xml(ET.tostring(child,encoding='unicode'))
            if isinstance(guide,dict) and 'resourceType' in guide:
                if len(child)!=1:raise ValueError('Expected resource wrapper')
                return xml_as_json(child[0],guide)
            return xml_as_json(child,guide)
        if isinstance(value,list):
            if len(children)!=len(value):raise ValueError('Array length mismatch '+key)
            result[key]=[convert(c,g) for c,g in zip(children,value)]
        else:
            if len(children)!=1:raise ValueError('Duplicate singleton '+key)
            result[key]=convert(children[0],value)
    if any(id(c) not in used for c in node):raise ValueError('Unexpected XML element in '+node.tag)
    if any('@'+a not in used for a in node.attrib):raise ValueError('Unexpected XML attribute')
    return result

def canonical_json(data):
    if isinstance(data,list):return [canonical_json(v) for v in data]
    if isinstance(data,dict):return {k:canonical_xml(v) if k=='div' and isinstance(v,str) else canonical_json(v) for k,v in data.items()}
    return data

def changes(a,b,path=()):
    if isinstance(a,dict) and isinstance(b,dict):
        out=[]
        for k in sorted(a.keys()|b.keys()):
            if k not in b:out.append((path+(k,),a[k],None,'remove'))
            elif k not in a:raise ValueError('Unexpected added field '+k)
            else:out+=changes(a[k],b[k],path+(k,))
        return out
    if isinstance(a,list) and isinstance(b,list):
        if len(a)!=len(b):raise ValueError('Resource/list count changed')
        return sum((changes(x,y,path+(i,)) for i,(x,y) in enumerate(zip(a,b))),[])
    return [(path,a,b,'replace')] if a!=b else []

def xml_parent(root,path):
    node=root;i=0
    while i<len(path)-1:
        key=path[i]
        if key=='resource':node=list(node.find('f:resource',NS))[0];i+=1;continue
        children=node.findall('f:'+key,NS)
        index=path[i+1] if i+1<len(path) and isinstance(path[i+1],int) else 0
        node=children[index];i+=2 if i+1<len(path) and isinstance(path[i+1],int) else 1
    return node

def paired_xml(baseline_xml,delta):
    tree=ET.fromstring(baseline_xml)
    for path,old,new,action in delta:
        parent=xml_parent(tree,path);key=path[-1]
        child=parent.find(('xhtml:' if key=='div' else 'f:')+key,NS)
        if child is None:raise ValueError('XML change path missing '+str(path))
        if action=='remove':parent.remove(child)
        elif key=='div':
            index=list(parent).index(child);tail=child.tail;parent.remove(child);n=ET.fromstring(new);n.tail=tail;parent.insert(index,n)
        else:
            if child.get('value')!=str(old):raise ValueError('Original XML value differs')
            child.set('value',str(new))
    ET.register_namespace('',FHIR);ET.register_namespace('xhtml',XHTML)
    return ET.tostring(tree,encoding='utf-8',xml_declaration=True)

def load_task(task_id,prompt_version=None):
    manifest=json.loads((ROOT/'input/study/manifest.json').read_text());spec=next(t for t in manifest['tasks'] if t['task_id']==task_id)
    spec=copy.deepcopy(spec);p=ROOT/spec['input'];raw=p.read_bytes()
    if sha256(raw)!=spec['input_sha256']:raise ValueError('Input hash changed: '+task_id)
    for key in ['reference','rubric']:
        f=ROOT/spec[key]
        if sha256(f.read_bytes())!=spec[key+'_sha256']:raise ValueError(key+' hash changed')
        spec[key+'_text']=f.read_text()
    active_version=manifest.get('prompt_version','v1')
    selected=prompt_version or active_version
    if selected==active_version:
        prompt_path=ROOT/'evals/prompt.txt';prompt_hash=manifest['prompt_sha256']
    else:
        variant=manifest.get('prompt_variants',{}).get(selected)
        if variant is None:raise ValueError('Unknown prompt version: '+selected)
        prompt_path=ROOT/variant['path'];prompt_hash=variant['sha256']
    prompt=prompt_path.read_bytes()
    if sha256(prompt)!=prompt_hash:raise ValueError('Prompt hash changed; review manifest')
    if 'task_context' in spec:raise ValueError('Case-specific model hints are not permitted; regenerate manifest')
    spec['prompt_version']=selected
    spec['task_prompt_text']=prompt.decode()
    spec['effective_prompt_sha256']=sha256(prompt)
    spec['prompt_sha256']=prompt_hash;spec['input_path']=p;spec['input_text']=raw.decode();spec['prompt_text']=prompt.decode();spec['reference_data']=json.loads(spec['reference_text'])
    return spec

def verify_inputs(prompt_version=None):
    report={'tasks':[],'pairs':[]}
    for tid in TASK_IDS:
        t=load_task(tid,prompt_version);report['tasks'].append(tid)
        if t['format']=='json':
            x=load_task(tid.replace('_json','_xml').replace(tid[:3],f'T{int(tid[1:3])+1:02d}',1),prompt_version)
            j=json.loads(t['input_text']);converted=xml_as_json(ET.fromstring(x['input_text']),j)
            if canonical_json(j)!=converted:raise ValueError('JSON/XML content differs: '+t['case_id'])
            report['pairs'].append(t['case_id'])
    return report
