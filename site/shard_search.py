"""Static trigram-to-shard postings; no server, no per-user API quota."""
from collections import defaultdict
from versioning import json_asset

FIELDS=("title","company","location","location_search","department","level","work_mode")

def trigrams(text):
    # ASCII only for pruning: Unicode queries fall back to a full candidate scan.
    text=text.lower()
    return {text[i:i+3] for i in range(len(text)-2) if text[i:i+3].isascii()}

def bucket(term):
    return sum(ord(c) for c in term)%64

class ShardIndex:
    def __init__(self):
        self.postings=defaultdict(list)
        self.facets=[]
    def add(self, rows):
        terms=set()
        for j in rows:
            for value in [*(j.get(k) or "" for k in FIELDS),*(j.get("skills") or [])]:
                terms.update(trigrams(str(value)))
        idx=len(self.facets)
        for term in terms:
            self.postings[term].append(idx)
        self.facets.append({k:sorted({j.get(k) or ("Unknown" if k in ("work_mode","level") else "") for j in rows}) for k in ("company","employment_type","work_mode","level")})
    def publish(self,out,prefix):
        buckets=[{} for _ in range(64)]
        for term,ids in self.postings.items():
            # Common terms cannot prune much, so omit them. Missing postings
            # are deliberately treated as unknown rather than zero matches.
            if len(ids)<len(self.facets)*.8:
                buckets[bucket(term)][term]=ids
        return dict(buckets=[json_asset(out,f"{prefix}-search-{i}.json",b,alias=False) if b else None for i,b in enumerate(buckets)],facets=self.facets)
