"""Pure, offline target matching and format-aware evidence scoring."""
import json
import re
import xml.etree.ElementTree as ET
from .data import NS

DIMENSIONS={'logical','representational','temporal','cross-sectional'}

def schema_valid(d,prompt_version=None):
    if not isinstance(d,dict) or set(d)!={'findings'} or not isinstance(d['findings'],list):return False
    fields={'resource_id','dimension','evidence','explanation','certainty'}
    if prompt_version=='v3':fields.add('recommended_action')
    for f in d['findings']:
        if not isinstance(f,dict) or set(f)!=fields:return False
        if prompt_version=='v3' and not isinstance(f['recommended_action'],str):return False
        if not isinstance(f['resource_id'],str) or not f['resource_id']:return False
        if not isinstance(f['dimension'],str) or f['dimension'] not in DIMENSIONS:return False
        if not isinstance(f['certainty'],str) or f['certainty'] not in {'supported','uncertain'}:return False
        if not isinstance(f['explanation'],str) or not isinstance(f['evidence'],list):return False
        if any(not isinstance(e,dict) or set(e)!={'path','value'} or not isinstance(e['path'],str) for e in f['evidence']):return False
    return True

def parse_response(raw,prompt_version=None):
    strict=True;text=raw.strip()
    if text.startswith('```') and text.endswith('```'):
        text=re.sub(r'^```(?:json)?\s*','',text,flags=re.I)[:-3].strip();strict=False
    def no_duplicates(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('Duplicate key')
            d[k]=v
        return d
    def no_constant(value):raise ValueError('Invalid JSON constant')
    try:d=json.loads(text,object_pairs_hook=no_duplicates,parse_constant=no_constant)
    except (ValueError,TypeError):return None,0
    return d,int(strict and schema_valid(d,prompt_version))

def primary_resource(task):
    if task['format']=='json':
        found=[e['resource'] for e in json.loads(task['input_text'])['entry'] if e['resource'].get('id')==task['resource_id']]
    else:
        found=[r for e in ET.fromstring(task['input_text']).findall('f:entry/f:resource',NS) for r in e if r.find('f:id',NS) is not None and r.find('f:id',NS).get('value')==task['resource_id']]
    if len(found)!=1:raise ValueError('Target resource not unique')
    return found[0]

def resolve_evidence(task,path):
    node=primary_resource(task)
    if task['format']=='json':
        if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*(?:\[\d+\])?(?:\.[A-Za-z_][A-Za-z_0-9]*(?:\[\d+\])?)*',path):raise ValueError('Invalid JSON path')
        for key,index in re.findall(r'([A-Za-z_][A-Za-z_0-9]*)(?:\[(\d+)\])?',path):
            node=node[key]
            if index:node=node[int(index)]
        return node
    parts=path.removeprefix('./').split('/')
    for step in parts[:-1]:
        if not re.fullmatch(r'(f|xhtml):[A-Za-z_][A-Za-z_0-9]*\[[1-9]\d*\]',step):raise ValueError('Invalid XML step')
        node=node.find(step,NS)
        if node is None:raise ValueError('XML location absent')
    end=parts[-1]
    if re.fullmatch(r'@[A-Za-z_][A-Za-z_0-9]*',end):return node.attrib[end[1:]]
    m=re.fullmatch(r'text\(\)\[([1-9]\d*)\]',end)
    if m:
        texts=([node.text] if node.text is not None else [])+[c.tail for c in node if c.tail is not None]
        return texts[int(m[1])-1]
    raise ValueError('XML evidence must select attribute or text node')

def same_value(a,b):
    # XML lexical strings must not pass as JSON numeric values; booleans != numbers.
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(same_value(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(same_value(x,y) for x,y in zip(a,b))
    if isinstance(a,bool) or isinstance(b,bool):return type(a)==type(b) and a==b
    if isinstance(a,(float,int)) and isinstance(b,(float,int)):return a==b
    return type(a)==type(b) and a==b

def assess(raw,task):
    obj,fmt=parse_response(raw,task.get('prompt_version'))
    result={'format':fmt,'resource':None,'dimension':None,'evidence':None,'finding':None,'match_status':'unreadable'}
    if not isinstance(obj,dict) or not isinstance(obj.get('findings'),list):return result
    matches=[f for f in obj['findings'] if isinstance(f,dict) and f.get('resource_id')==task['resource_id']]
    if not matches:
        result.update(resource=0,dimension=0,evidence=0,match_status='absent');return result
    result['resource']=1
    if len(matches)>1:result['match_status']='ambiguous';return result
    f=matches[0];result.update(finding=f,match_status='matched',dimension=int(f.get('dimension')==task['dimension']))
    evidence=f.get('evidence')
    if not isinstance(evidence,list):return result
    valid=[]
    for e in evidence:
        if not isinstance(e,dict) or not isinstance(e.get('path'),str) or 'value' not in e:
            result['evidence']=0;return result
        try:actual=resolve_evidence(task,e['path'])
        except (ValueError,KeyError,TypeError,IndexError):result['evidence']=0;return result
        if not same_value(actual,e['value']):result['evidence']=0;return result
        valid.append(e)
    def covered(required):
        paths=[required['path']]
        if task['case_id'] in {'ratio_unit','ldl_mass_molar'}:
            alternative=required['path'].replace('valueQuantity.unit','valueQuantity.code').replace('f:unit[1]','f:code[1]')
            if alternative!=required['path']:paths.append(alternative)
        for e in valid:
            for path in paths:
                if e['path']==path and same_value(e['value'],required['value']):return True
                if task['format']=='json' and (path.startswith(e['path']+'.') or path.startswith(e['path']+'[')):
                    # The entire cited ancestor was already checked against the source.
                    if same_value(resolve_evidence(task,path),required['value']):return True
        return False
    options=task.get('required_evidence_options',[task['required_evidence']])
    result['evidence']=int(any(all(covered(required) for required in option) for option in options))
    return result
