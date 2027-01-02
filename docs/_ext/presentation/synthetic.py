"""Known visit probabilities in the illustrative homepage figure."""
from itertools import accumulate

# (without email, with email) as percentages for six groups of 50.
GROUPS = [(65, 67), (55, 63), (6, 38), (14, 32), (35, 31), (45, 29)]
GROUP_SIZE = 50
BASE_VISITORS = sum(GROUP_SIZE * p0 for p0, _ in GROUPS) / 100


def gain(group):
    return group[1] - group[0]


def totals(score):
    """Expected extra visitors after each group of 50 customers."""
    ranked = sorted(GROUPS, key=score, reverse=True)
    return list(accumulate((GROUP_SIZE * gain(group) / 100 for group in ranked), initial=0))


TOTALS = {'uplift': totals(gain), 'response': totals(lambda group: group[1])}
# Map 0–300 emails and 0–30 additional visitors to the 600 × 240 viewBox.
PATHS = {key: 'M' + 'L'.join(f'{2 * GROUP_SIZE * i} {240 - 8 * y:g}' for i, y in enumerate(values))
         for key, values in TOTALS.items()}
INITIAL_GAINS = {key: values[100 // GROUP_SIZE] for key, values in TOTALS.items()}
