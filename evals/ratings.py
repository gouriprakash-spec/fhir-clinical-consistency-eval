"""User-selected explanation scale and display aliases for immutable legacy logs."""
JUDGE_RATINGS = ('Correct', 'Partially correct', 'Incorrect', 'Explanation is insufficient')
NO_EXPLANATION = 'No explanation provided'
RATING_SCORES = dict(zip((*JUDGE_RATINGS, NO_EXPLANATION), (5, 4, 3, 2, 1)))
LEGACY_INSUFFICIENT = 'Insufficient to assess'

def display_rating(value):
    """Normalize display wording without changing an original stored verdict."""
    if value == LEGACY_INSUFFICIENT:
        return JUDGE_RATINGS[3]
    if value in ('Not applicable', 'Not Applicable'):
        return NO_EXPLANATION
    return value

def rating_score(value):
    """Local score mapping; pending/error/unassessed states have no score."""
    label = display_rating(value)
    return RATING_SCORES.get(label) if isinstance(label, str) else None

def rating_display(value):
    label = display_rating(value)
    points = rating_score(label)
    return f'{label} ({points})' if points is not None else label
