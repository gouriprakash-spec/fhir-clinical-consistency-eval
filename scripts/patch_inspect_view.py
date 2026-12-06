"""Version-guarded native Inspect 0.3.287 pilot layout. Source logs stay unchanged."""
from pathlib import Path
import inspect_ai
from prepare_inspect_view import COLUMNS
asset=Path(inspect_ai.__file__).parent/'_view/dist/assets/index.js'
backup=asset.with_suffix('.js.micro1-original')
source=backup.read_text() if backup.exists() else asset.read_text()
columns=''
for key,label in COLUMNS:
    full=key in ['target_explanation','judge_rationale','corrective_action_text']
    cell='(0,import_jsx_runtime.jsxs)("details",{children:[(0,import_jsx_runtime.jsx)("summary",{children:String(getValue() ?? "—").slice(0,90)}),(0,import_jsx_runtime.jsx)("div",{style:{whiteSpace:"pre-wrap",minWidth:360,maxHeight:400,overflow:"auto"},children:String(getValue() ?? "—")})]})' if full else 'String(getValue() ?? "—")'
    columns+='\n'+f'{{id:{key!r},header:{label!r},size:{420 if full else 190},minSize:120,accessorFn:row=>row[{key!r}],textValue:row=>String(row[{key!r}] ?? ""),cell:({{getValue}})=>{cell}}},'
order=['type','view_status','review_status','task','input_format','vendor','model','trial']+[k for k,_ in COLUMNS if k not in ['view_status','review_status','input_format','trial']]
visibility={'score':False,'taskArgs':False,'status':False,'vendor':True,**{k:True for k,_ in COLUMNS}}
visibility.update({'score_corrective_action_recommended/assessed_mean':False,'score_corrective_action_recommended/assessed_count':False})
# Hide duplicate dynamic score columns, including category counts.
from inspect_ai.log import read_eval_log
for p in Path('logs').rglob('*.eval'):
    results=read_eval_log(str(p)).results
    for score in results.scores if results else []:
        for metric in score.metrics: visibility[f'score_{score.name}/{metric}']=False
import json
replacements=[('const baseColumns = [','const baseColumns = ['+columns),('task: item.type === "file" ? log?.task ?? void 0 : item.name,','task: item.type === "file" ? details?.eval?.task_display_name ?? log?.task_display_name ?? log?.task : item.name,'),('taskArgsRaw: taskArgsSource ?? void 0,','taskArgsRaw: taskArgsSource ?? void 0,\n ...(details?.eval?.metadata?.micro1_view ?? log?.micro1_view),'),('listing: {\n\t\tcolumnVisibility: {},','listing: {\n columnVisibility: '+json.dumps(visibility)+','),('var DB_NAME = "InspectAI";','var DB_NAME = "InspectAI_micro1_clean_v2";')]
# Both SDK preview producers must carry the display projection: the list does
# not require a full log to be opened. Keep it through cache/database round trips.
for indent in ['\t\t','\t\t\t']:
    old='\n'+indent+'task: header.eval.task,'
    new=old+'\n'+indent+'task_display_name: header.eval.task_display_name,'+'\n'+indent+'micro1_view: header.eval.metadata?.micro1_view,'
    replacements.append((old,new))
replacements.append(('\tprimary_metric: preview.primary_metric\n',
    '\tprimary_metric: preview.primary_metric,\n'
    '\t...(preview.task_display_name !== undefined ? {task_display_name:preview.task_display_name} : {}),\n'
    '\t...(preview.micro1_view !== undefined ? {micro1_view:preview.micro1_view} : {})\n'))
model_helpers='''var micro1ModelInfo = (value) => {
    const id = value ?? "";
    const known = {
        "google/gemini-4-argon": {vendor: "Google", name: "Gemini 4 Argon", rank: 0},
        "openai/gpt-6-astra": {vendor: "OpenAI", name: "GPT-6 Astra", rank: 1},
        "anthropic/claude-fable-5-1": {vendor: "Anthropic", name: "Claude Fable 5.1", rank: 2}
    };
    if (known[id]) return known[id];
    const split = id.indexOf("/");
    return {vendor: split < 0 ? "—" : id.slice(0, split), name: split < 0 ? id : id.slice(split + 1), rank: 99};
};
var micro1ModelCompare = (a, b) => {
    const rank = (name) => ({"Gemini 4 Argon": 0, "GPT-6 Astra": 1, "Claude Fable 5.1": 2})[name] ?? 99;
    return rank(a) - rank(b) || String(a ?? "").localeCompare(String(b ?? ""));
};
var micro1TaskCompare = (a, b) => {
    const labels = ["Ratio/unit mismatch", "Reversed cholesterol ratio", "Triglyceride specimen mismatch", "LDL mass/molar mismatch", "Sampson LDL calculation mismatch"];
    const rank = (value) => {
        const text = String(value ?? "");
        const format = /JSON$/.test(text) ? 0 : /XML$/.test(text) ? 1 : 2;
        const index = labels.findIndex(label => text.startsWith(label + " — "));
        return [format, index < 0 ? 99 : index];
    };
    const x = rank(a), y = rank(b);
    return x[0] - y[0] || x[1] - y[1] || String(a ?? "").localeCompare(String(b ?? ""));
};
var micro1DefaultSorting = [{id:"task",desc:false},{id:"model",desc:false},{id:"trial",desc:false}];
'''
replacements.append(('var primaryModelValue = (row) => {',model_helpers+'var primaryModelValue = (row) => {'))
replacements.append(('const baseColumns = [','''const baseColumns = [
    {id:"vendor", header:"Vendor", size:140, minSize:100,
     accessorFn:row=>micro1ModelInfo(primaryModelValue(row)).vendor,
     textValue:row=>micro1ModelInfo(primaryModelValue(row)).vendor,
     cell:({getValue})=>String(getValue() ?? "—")},'''))
replacements.extend([
    ('id: "task",\n\t\t\t\theader: "Task",','id: "task",\n                meta: {sortComparator: micro1TaskCompare},\n\t\t\t\theader: "Task",'),
    ('accessorFn: (row_4) => primaryModelValue(row_4),','meta: {sortComparator: micro1ModelCompare},\n accessorFn: (row_4) => micro1ModelInfo(primaryModelValue(row_4)).name,'),
    ('children: item_0.model\n','children: micro1ModelInfo(item_0.model).name\n'),
    ('t2 = scopeKey ? gridStateByScope[scopeKey]?.sorting ?? [] : [];','t2 = scopeKey ? gridStateByScope[scopeKey]?.sorting ?? micro1DefaultSorting : micro1DefaultSorting;'),
    ('initializeStore(capabilities, applicationStorage);','''initializeStore(capabilities, applicationStorage);
// Apply the explicitly requested order once; subsequent user sorting persists.
try {
    if (!localStorage.getItem("micro1-format-case-model-layout-v3")) {
        const state = storeImplementation.getState();
        state.logsActions.setLogsColumnVisibility({...state.logs.listing.columnVisibility, vendor:true, model:true});
        for (const scope of Object.keys(state.logs.listing.gridStateByScope)) {
            state.logsActions.patchLogsGridState(scope, {sorting: micro1DefaultSorting});
        }
        localStorage.setItem("micro1-format-case-model-layout-v3", "1");
    }
    if (!localStorage.getItem("micro1-review-status-layout-v1")) {
        const state = storeImplementation.getState();
        state.logsActions.setLogsColumnVisibility({...state.logs.listing.columnVisibility, view_status:true, review_status:true});
        for (const [scope, grid] of Object.entries(state.logs.listing.gridStateByScope)) {
            if (grid.columnOrder?.length) {
                const order = grid.columnOrder.filter(id => id !== "review_status");
                const index = order.indexOf("view_status");
                order.splice(index >= 0 ? index + 1 : 0, 0, "review_status");
                state.logsActions.patchLogsGridState(scope, {columnOrder:order});
            }
        }
        localStorage.setItem("micro1-review-status-layout-v1", "1");
    }
    if (!localStorage.getItem("micro1-action-text-layout-v1")) {
        const state = storeImplementation.getState();
        state.logsActions.setLogsColumnVisibility({...state.logs.listing.columnVisibility, corrective_action_text:true});
        for (const [scope, grid] of Object.entries(state.logs.listing.gridStateByScope)) {
            if (grid.columnOrder?.length) {
                const order = grid.columnOrder.filter(id => id !== "corrective_action_text");
                const index = order.indexOf("corrective_action_recommended");
                order.splice(index >= 0 ? index + 1 : order.length, 0, "corrective_action_text");
                state.logsActions.patchLogsGridState(scope, {columnOrder:order});
            }
        }
        localStorage.setItem("micro1-action-text-layout-v1", "1");
    }
    if (!localStorage.getItem("micro1-presence-layout-v1")) {
        const state = storeImplementation.getState();
        state.logsActions.setLogsColumnVisibility({...state.logs.listing.columnVisibility, corrective_action_recommended:true});
        localStorage.setItem("micro1-presence-layout-v1", "1");
    }
} catch (error) {console.warn("Could not apply model display preferences", error);}
''')
])
start=source.index('const tasksFieldOrder = [');end=source.index('];',start)+2
replacements.append((source[start:end],'const tasksFieldOrder = '+json.dumps(order+['tags','completedAt','totalSamples','totalTokens','duration'])+';'))
replacements.append(('removeItem: (name) => webviewStorage.removeItem(name)\n} : void 0;','''removeItem: (name) => webviewStorage.removeItem(name)
} : {getItem:(name)=>{try {const raw=localStorage.getItem("micro1-clean-"+name);return raw===null?null:import_dist.default.parse(raw);}catch{return null;}},setItem:(name,value)=>localStorage.setItem("micro1-clean-"+name,import_dist.default.stringify(value)),removeItem:(name)=>localStorage.removeItem("micro1-clean-"+name)};'''))
for old,new in replacements:
    if source.count(old)!=1: raise SystemExit('Unsupported viewer; no changes written: '+old[:80])
    source=source.replace(old,new)
if not backup.exists(): backup.write_bytes(asset.read_bytes())
asset.write_text('// micro1 study native layout v7\n'+source)
print('Patched native viewer; pristine backup:',backup)
