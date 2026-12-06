"""Ten independently named Inspect AI tasks; construction never invokes providers."""
from inspect_ai import Task,task
from inspect_ai.dataset import Sample
from inspect_ai.model import GenerateConfig
from inspect_ai.solver import generate
from evals.data import TASK_IDS,load_task
from evals.config import TRIALS,TRIAL_GAP_SECONDS
from evals.scheduling import paced_generate
from evals.scorers import format_compliance,resource_identification,dimension_classification,evidence_localization,explanation_correctness,corrective_action_recommended

def make_task(task_id,trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=None,previous_completed_at=None):
    t=load_task(task_id,prompt_version)
    metadata={k:t[k] for k in ['task_id','case_id','format','input_sha256','prompt_version','prompt_sha256','reference_sha256','rubric_sha256','effective_prompt_sha256']}
    sample=Sample(id=task_id,input=t['task_prompt_text']+t['input_text'],target='',metadata=metadata)
    return Task(name=task_id,display_name=t['display_name'],dataset=[sample],epochs=TRIALS,solver=paced_generate(trial_gap_seconds,previous_completed_at) if trial_gap_seconds else generate(cache=False),config=GenerateConfig(max_tokens=16000,cache=False),scorer=[format_compliance(),resource_identification(),dimension_classification(),evidence_localization(),explanation_correctness(),corrective_action_recommended()],metadata={'study':'clinical-consistency-json-xml-v4','trial_gap_seconds':trial_gap_seconds,**metadata},version=4)

@task
def T01_ratio_unit_json(prompt_version=None):return make_task(TASK_IDS[0],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
@task
def T02_ratio_unit_xml(prompt_version=None):return make_task(TASK_IDS[1],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
@task
def T03_reversed_ratio_json(prompt_version=None):return make_task(TASK_IDS[2],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
@task
def T04_reversed_ratio_xml(prompt_version=None):return make_task(TASK_IDS[3],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
@task
def T05_triglyceride_specimen_json(prompt_version=None):return make_task(TASK_IDS[4],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
@task
def T06_triglyceride_specimen_xml(prompt_version=None):return make_task(TASK_IDS[5],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)

@task
def T07_ldl_mass_molar_json(prompt_version=None):return make_task(TASK_IDS[6],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
@task
def T08_ldl_mass_molar_xml(prompt_version=None):return make_task(TASK_IDS[7],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)

@task
def T09_ldl_sampson_json(prompt_version=None):return make_task(TASK_IDS[8],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
@task
def T10_ldl_sampson_xml(prompt_version=None):return make_task(TASK_IDS[9],trial_gap_seconds=TRIAL_GAP_SECONDS,prompt_version=prompt_version)
