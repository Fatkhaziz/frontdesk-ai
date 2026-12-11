"""Bind concrete inventory specifications to their subject, field and revision.

This checks inventory assertions, not subjective suitability. Advice about what
someone might prefer/inspect remains free prose. It is not a semantic truth
proof: supported fact templates are preferred to open-ended factual wording.
"""
import re
from .ai_rejection import Rejection

NUMBER = r'(\d[\d,]*(?:\.\d+)?)(k\b)?'
WORDS = {'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12}
NUMERIC = [
    ('price', r'\$\s*'+NUMBER, 100),
    ('price', NUMBER+r'\s*(?:USD|dollars)\b', 100),
    ('mpge_combined', NUMBER+r'\s*(?:combined\s+)?MPGe\b', 1),
    ('mpg_combined', NUMBER+r'\s*(?:combined\s+)?MPG\b', 1),
    ('mileage', NUMBER+r'\s*miles?\b', 1),
    ('cargo_cubic_feet', NUMBER+r'\s*(?:cu\.?\s*ft\.?|cubic\s*feet)\b', 1),
    ('seats', r'(\d{1,2}|'+'|'.join(WORDS)+r')()[ -]+(?:seats?|seaters?|passengers?)\b', 1),
]
CATEGORIES = {
    'drivetrain': {'awd':r'AWD|all[ -]wheel(?: drive)?', 'fwd':r'FWD|front[ -]wheel(?: drive)?',
                   'rwd':r'RWD|rear[ -]wheel(?: drive)?', '4wd':r'4WD|four[ -]wheel(?: drive)?'},
    'fuel_type': {'gasoline':r'gasoline', 'diesel':r'diesel', 'hybrid':r'(?<!plug-in )(?<!plug in )hybrid',
                  'electric':r'(?<!hybrid )electric', 'plug_in_hybrid':r'plug[ -]in hybrid'},
    'body_style': {v:re.escape(v) for v in ('sedan','suv','hatchback','truck','coupe','wagon','van')},
    'transmission': {'automatic':r'automatic', 'manual':r'manual'},
}


def check_inventory_claims(text, data, refs, allowed, output_field):
    cars=data['listings']
    if not cars: return list(refs)
    aliases={}
    for car in cars:
        f=car['facts']
        for name in (f"{f['year']} {f['make']} {f['model']}",f"{f['make']} {f['model']}",f"{f['year']} {f['model']}", f['model']):
            aliases.setdefault(name.casefold(),set()).add(car['id'])
    # Models are often shortened conversationally (Civic Hatchback EX -> Civic).
    # Only register prefixes identifying exactly one selected listing.
    prefixes={}
    for car in cars:
        f=car['facts']; words=f['model'].split()
        for length in range(1,len(words)):
            short=' '.join(words[:length])
            for name in (short, f"{f['make']} {short}", f"{f['year']} {f['make']} {short}"):
                prefixes.setdefault(name.casefold(),set()).add(car['id'])
    for name, identities in prefixes.items():
        if len(identities)==1 and name not in aliases:
            aliases[name]=identities
    pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(a) for a in sorted(aliases,key=len,reverse=True))+r')(?!\w)',re.I)
    inventory={c['id']:c for c in cars}
    resolved=list(refs)
    cited={allowed[r].get('listing_id') for r in refs if allowed[r].get('listing_id')}
    previous_subjects=set()
    def validate(subjects, field, value, plural=False, negate=False):
        candidates=subjects or {allowed[r]['listing_id'] for r in resolved
            if allowed[r].get('listing_id') and r.endswith(':'+field)}
        if not candidates:
            raise Rejection('claims','unsupported_number' if isinstance(value,(int,float)) else 'unsupported_fact',output_field)
        if not subjects and plural:
            candidates = {identity for identity in candidates if inventory[identity]['facts'].get(field) == value}
            if not candidates:
                raise Rejection('claims','unsupported_number',output_field)
        for identity in candidates:
            car=inventory[identity]
            expected=car['facts'].get(field)
            if expected is None or (expected == value if negate else expected != value):
                raise Rejection('claims','unsupported_number' if isinstance(value,(int,float)) else 'unsupported_fact',output_field)
            ref=f"listing:{identity}:r{car['revision']}:{field}"
            # Only recover omitted fields for a subject that was actually cited.
            if ref not in allowed or identity not in cited:
                raise Rejection('sources','unapproved_source',output_field)
            if ref not in resolved: resolved.append(ref)
    for sentence in re.split(r'(?<=[.!?])\s+|\n+',text):
        names=list(pattern.finditer(sentence))
        chunks=[]
        if names:
            if names[0].start():
                prefix=sentence[:names[0].start()]
                # A leading pronoun refers backwards, not to the comparison
                # target named later in this sentence.
                subjects=(previous_subjects if re.match(r'\s*(?:it|its|this (?:car|vehicle|model))\b',prefix,re.I)
                          else aliases[names[0].group().casefold()])
                chunks.append((subjects,prefix))
            for i,name in enumerate(names):
                subjects=aliases[name.group().casefold()]
                if chunks and re.fullmatch(r'\s*(?:,\s*)?(?:and|or)\s+(?:the\s+)?',chunks[-1][1],re.I):
                    subjects = subjects | chunks[-1][0]
                segment=sentence[name.end():names[i+1].start() if i+1<len(names) else len(sentence)]
                chunks.append((subjects,segment))
            previous_subjects=chunks[-1][0]
        else:
            if re.search(r'\b(?:lower[ -]priced|cheaper|least expensive) (?:option|car|vehicle)\b',sentence,re.I):
                prices=[inventory[i]['facts']['price'] for i in cited]
                previous_subjects={i for i in cited if inventory[i]['facts']['price']==min(prices)} if prices else set()
            elif re.search(r'\b(?:higher[ -]priced|more expensive) (?:option|car|vehicle)\b',sentence,re.I):
                prices=[inventory[i]['facts']['price'] for i in cited]
                previous_subjects={i for i in cited if inventory[i]['facts']['price']==max(prices)} if prices else set()
            chunks=[(previous_subjects if re.match(r'\s*(?:it|its|this (?:car|vehicle|model))\b',sentence,re.I) else set(), sentence)]
        for subjects,segment in chunks:
            # Customer needs, uncertainty, hypothetical advice and questions are
            # not assertions that a particular inventory vehicle has a spec.
            for field,regex,scale in NUMERIC:
                for match in re.finditer(regex,segment,re.I):
                    lead=segment[max(0,match.start()-65):match.start()]
                    tail=segment[match.end():match.end()+45]
                    if (re.search(r'\b(?:difference|gap|need|require)\b',lead,re.I)
                        or (not subjects and re.search(r'\bbudget\b',lead,re.I))
                        or re.match(r'\s*(?:(?:vehicle|total|vehicle.price)\s+)?budget\b',tail,re.I)
                        or re.match(r'\s*(?:and\s+[\d$,.]+\s*)?(?:MPG\s+)?difference\b',tail,re.I)
                        or (re.match(r'\s*(?:below|above)\b',tail,re.I) and not re.search(r'costs?|price (?:is|of)|asks?',lead,re.I))):
                        continue
                    labels={'price':r'price|cost', 'seats':r'seats|seat count', 'mileage':r'mileage',
                            'mpg_combined':r'MPG|fuel economy', 'mpge_combined':r'MPGe', 'cargo_cubic_feet':r'cargo (?:space|volume)'}
                    for named_field,label in labels.items():
                        if named_field != field and re.search(r'\b(?:'+label+r')\s*(?:is|are|of|:|=)\s*$',lead,re.I):
                            raise Rejection('claims','unsupported_fact',output_field)
                    word=match.group(1).lower()
                    value=WORDS[word] if word in WORDS else float(word.replace(',',''))*(1000 if match.group(2) else 1)
                    validate(subjects,field,round(value*scale,2),plural=bool(re.search(r'\b(?:prices|ratings|mileages|seat counts)\s+(?:are|of)\b',segment,re.I)))
            for field,values in CATEGORIES.items():
                for value,regex in values.items():
                    for match in re.finditer(r'\b(?:'+regex+r')\b',segment,re.I):
                        lead=segment[:match.start()]
                        if re.search(r'\b(?:if|whether|want|prefer|consider|need|require|confirm|check|unknown|unconfirmed|missing|not supplied)\b',lead,re.I) or sentence.rstrip().endswith('?'):
                            continue
                        # Named subjects or an explicit vehicle predicate are
                        # needed; "AWD is worth considering" remains advice.
                        if subjects or re.search(r'\b(?:has|have|is|are|uses|with|offers|features|comes)\b',lead,re.I):
                            validate(subjects,field,value,negate=bool(re.search(r'\b(?:not|isn.t|aren.t)\s*$',lead,re.I)))
            for state in re.finditer(r'\b(?:is|are|currently|marked|listed as)\s+(available|reserved|sold)\b',segment,re.I):
                validate(subjects,'availability',state.group(1).lower())
            for feature in re.finditer(r'\b(?:has|have|includes|comes with|features|equipped with)\s+([^,.;!?]+)',segment,re.I):
                phrase=feature.group(1).strip()
                # Typed numeric/categorical specs are checked above. Relative
                # judgments and comfort impressions remain conversational.
                if re.search(r'\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|lower|higher|less|more|better)\b',phrase,re.I):
                    continue
                if any(re.search(r'\b(?:'+regex+r')\b',phrase,re.I) for values in CATEGORIES.values() for regex in values.values()):
                    continue
                candidates=subjects or cited
                if not candidates: continue
                for identity in candidates:
                    documented=inventory[identity]['facts'].get('features') or []
                    if not any(re.fullmatch(r'(?:a |an |documented )?'+re.escape(value),phrase,re.I) for value in documented):
                        raise Rejection('claims','unsupported_fact',output_field)
                    reference=f"listing:{identity}:r{inventory[identity]['revision']}:features"
                    if reference not in allowed or identity not in cited:
                        raise Rejection('sources','unapproved_source',output_field)
                    if reference not in resolved: resolved.append(reference)
            # The inventory schema has no verified history/condition records.
            # Keep inspection advice and opinions, reject assertions of them.
            if re.search(r'\b(?:has|is|comes with|includes)\s+(?:a |an )?(?:clean title|clean history|no accidents|accident[ -]free|perfect condition|full warranty|warranty coverage|leather seats)\b',segment,re.I):
                raise Rejection('claims','unsupported_fact',output_field)
    return resolved
