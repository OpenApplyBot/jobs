"""Explicit internship classification shared by scrape, build and exports."""
import re
WORDS=r"\b(?:interns?|internships?|praktikum|praktikant(?:in|en)?|stagiaire|estágio|estagio|estagiári[oa]|prácticas|practicas|practicante|pasante|tirocinio|stagista)\b"
TITLE=re.compile(WORDS,re.I)
TYPE=re.compile(WORDS+r"|\bstage\b",re.I)
MANAGER=re.compile(r"\b(?:internship|intern)\s+(?:program|programme|recruiting|recruitment)\s+(?:manager|lead|director|coordinator|specialist)\b",re.I)
def is_internship(job):
    title=str(job.get("title") or "")
    return bool(TYPE.search(str(job.get("employment_type") or "")) or (TITLE.search(title) and not MANAGER.search(title)))
def classify(job):
    row=dict(job)
    row["is_internship"]=is_internship(row)
    if row["is_internship"]:
        row["employment_type"]="Internship"
        row["level"]="Internship"
    elif row.get("level")=="Internship":
        row["level"]="Unknown"
    return row
