"""Conservative explicit preference changes, independent of provider availability.

Ambiguous new needs remain conversation context; they do not silently become
hard filters. Removal permission is scoped to the named requirement.
"""
import re
from decimal import Decimal

REMOVAL = r'(?:remove|clear|forget|drop|no longer|no (?:need|preference|limit)|don.t (?:need|care)|doesn.t matter|optional|unlimited|any price)'
TERMS = {
    'budget_cents': r'budget|price (?:cap|limit)|spending limit|any price|unlimited',
    'min_seats': r'seats?|seaters?|passengers?|seating',
    'max_mileage': r'mileage|mile (?:cap|limit)|miles',
    'body_style': r'body (?:style|type)|sedan|suv|hatchback|truck|coupe|wagon|van|crossover',
    'fuel_type': r'fuel (?:type|preference)|gasoline|diesel|hybrid|electric',
    'drivetrain': r'drivetrain|awd|fwd|rwd|4wd|all.wheel|four.wheel',
    'price': r'price|budget', 'mileage': r'mileage|miles',
    'space': r'space|cargo', 'fuel_economy': r'economy|mpg|efficiency',
}
BUDGET = re.compile(r'\b(?:my\s+(?:(?:vehicle[ -]price|vehicle|total|out.the.door)\s+)?budget\s*(?:is|to|of|:|=)?|(?:raise|increase|lower|change|set)\s+(?:my\s+)?(?:(?:vehicle[ -]price|vehicle|total)\s+)?budget\s+to)\s*\$?\s*(\d[\d,]{0,14}(?:\.\d{1,2})?)(k\b)?(?![\d,])', re.I)
WORDS = {'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12}
SEATS = re.compile(r'\b(?:need|require|at least|minimum(?: of)?|retain)\s+(?:at least\s+)?(\d{1,2}|'+'|'.join(WORDS)+r')[ -]+(?:seats?|seaters?|passengers?)\b',re.I)


def can_remove(message, field, features=(), value=None):
    text = message.casefold()
    if re.search(r'\b(?:clear|remove|forget|drop) (?:all|every) (?:my |the )?(?:requirements|preferences|filters)\b',text):
        return True
    # A feature called "heated seats" is not the minimum passenger count.
    if field == 'min_seats':
        for feature in features:
            text = text.replace(feature.casefold(), '')
    term = re.escape(value.casefold()) if value else TERMS[field]
    if field == 'budget_cents' and re.search(r'\b(?:any price|unlimited budget|no budget limit)\b', text):
        return True
    for clause in re.split(r'[.;!?]|\bbut\b',text):
        for target in re.finditer(r'\b(?:'+term+r')\b',clause):
            before=clause[:target.start()]
            actions=list(re.finditer(REMOVAL+r'|\b(?:keep|retain|preserve|without changing|still need|still require|any)\b',before))
            if actions:
                nearest=actions[-1].group()
                if re.fullmatch(REMOVAL+r'|any',nearest): return True
            after=clause[target.end():]
            if re.match(r'\s*(?:is |are )?(?:optional|unlimited|doesn.t matter|no longer (?:needed|required)|isn.t (?:needed|required))\b',after):
                return True
            if field in ('price','mileage','space','fuel_economy') and re.match(r'\s*(?:is )?less important',after):
                return True
    return False


def explicit_updates(previous, message):
    """Return only unambiguous, bounded edits; never infer demographics/filters."""
    updates = {}
    for field in ('budget_cents','min_seats','max_mileage','body_style','fuel_type','drivetrain'):
        if can_remove(message,field,previous.required_features):
            updates[field] = 'any' if field in ('body_style','fuel_type','drivetrain') else None
    amounts = {int(Decimal(m.group(1).replace(',','')) * (100000 if m.group(2) else 100)) for m in BUDGET.finditer(message)}
    if len(amounts)==1 and 0 <= next(iter(amounts)) <= 1000000000:
        updates['budget_cents']=next(iter(amounts))
        if re.search(r'out.the.door|all.in|total|including (?:tax|fees)',message,re.I): updates['budget_kind']='total'
        elif re.search(r'vehicle(?:[ -]price)? budget|before tax|excluding (?:tax|fees)',message,re.I): updates['budget_kind']='vehicle'
    seats=[]
    for m in SEATS.finditer(message):
        if re.search(r'not|never|no longer|don.t|may|might|maybe',message[max(0,m.start()-15):m.start()],re.I): continue
        value=m.group(1).lower(); seats.append(int(value) if value.isdigit() else WORDS[value])
    if len(set(seats))==1 and 1 <= seats[0] <= 15: updates['min_seats']=seats[0]
    mileage=re.findall(r'\b(?:maximum mileage(?: is| of)?|under|below|at most|no more than)\s+(\d[\d,]*)(k)?\s*miles\b',message,re.I)
    miles={int(n.replace(',',''))*(1000 if k else 1) for n,k in mileage}
    if len(miles)==1 and next(iter(miles)) <= 10000000: updates['max_mileage']=next(iter(miles))
    removed=[f for f in previous.required_features if can_remove(message,'required_features',value=f)]
    if removed: updates['required_features']=[f for f in previous.required_features if f not in removed]
    return updates
