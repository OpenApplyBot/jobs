"""Static trigram-to-shard postings; no server, no per-user API quota."""
from collections import defaultdict
from functools import lru_cache
from versioning import json_asset

FIELDS=("title","company","location","location_search","department","level","work_mode")

@lru_cache(maxsize=4096)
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
            hay=" ".join(str(v or "") for v in [*(j.get(k) for k in FIELDS),*(j.get("skills") or [])])
            terms.update(trigrams(hay))
        idx=len(self.facets)
        for term in terms:
            self.postings[term].append(idx)
        self.facets.append({k:sorted({j.get(k) or ("Unknown" if k in ("work_mode","level","employment_type") else "Other / unclassified" if k=="category" else "") for j in rows}) for k in ("company","employment_type","work_mode","level","category")})
    def publish(self,out,prefix):
        buckets=[{} for _ in range(64)]
        for term,ids in self.postings.items():
            # A null posting means common (scan all); an absent term means absent.
            buckets[bucket(term)][term]=ids if len(ids)<len(self.facets)*.8 else None
        return dict(buckets=[json_asset(out,f"{prefix}-search-{i}.json",b,alias=False) if b else None for i,b in enumerate(buckets)],facets=self.facets)


# Filter and rank using compact rows; only matching page details are fetched.
SEARCH_FIELDS=("id","title","company","location","location_search","department","level",
               "work_mode","skills","employment_type","first_seen","last_seen","posted_at",
               "posted_date_verified","compensation","graduation_batches","off_campus",
               "visa_sponsorship","is_internship","location_choices","category")
def compact_rows(rows):
    return [[bool(j.get(k)) if k=="compensation" else j.get(k) for k in SEARCH_FIELDS] for j in rows]
