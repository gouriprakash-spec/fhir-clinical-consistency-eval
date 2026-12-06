"""Display actual action text with explicit provenance; never infer an action."""
def action_text(metadata,scores):
    if 'target_recommended_action_text' in metadata:
        text=metadata['target_recommended_action_text']
        return (text,'recommended_action') if isinstance(text,str) else ('','not_assessed')
    score=(scores or {}).get('corrective_action_recommended')
    value=score.value if score is not None else None
    evidence=(score.metadata or {}).get('corrective_action_evidence','') if score is not None else ''
    explanation=metadata.get('target_explanation_text','')
    if value==1 and evidence and isinstance(explanation,str) and evidence in explanation:
        return evidence,'judge_excerpt_from_explanation'
    if value==0:return '','no_action'
    return '','not_assessed'
