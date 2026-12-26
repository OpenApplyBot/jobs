// Compile common job-search phrases once per query, shared by Pages and the Worker.
export function compileSearch(input=''){
 const norm=s=>String(s||'').toLowerCase().replace(/\b(?:bengaluru|banglore)\b/g,'bangalore').replace(/\b(?:gurugram)\b/g,'gurgaon').replace(/\b(back|front|full)[ -](end|stack)\b/g,'$1$2')
 const rules=[], labels=[]
 let q=norm(input).replace(/\b(engineer|developer|designer|analyst|manager)s\b/g,'$1').replace(/[?,!]/g,' ').replace(/\b(work from home|wfh|remotely)\b/g,'remote')
 function take(pattern,label,match){
   if(pattern.test(q)){
     q=q.replace(pattern,' ')
     labels.push(label)
     rules.push(match)
   }
 }
 take(/\b(?:excluding|except|no|not) (?:senior|sr)\b/g,'Exclude senior',j=>!/(^|\W)(sr|senior|staff|principal|lead)\b/i.test(j.title+' '+j.level))
 take(/\b(?:internships?|interns?)\b/g,'Internship',j=>j.is_internship||/\bintern(ship)?\b/i.test(j.title))
 take(/\b(?:entry[ -]level|freshers?|junior|new grads?|new graduates?)\b/g,'Entry level',j=>/\b(entry|junior|graduate|new grad|fresher|jr)\b/i.test(j.level+' '+j.title))
 const modes=q.match(/\b(remote|hybrid|on[ -]?site)\b/g)||[]
 if(modes.length){
   const clean=x=>norm(x).replace(/[ -]/g,'')
   const accepted=modes.map(clean)
   take(/\b(remote|hybrid|on[ -]?site)\b(?:\s+or\s+(remote|hybrid|on[ -]?site)\b)?/g,modes.join(' or '),j=>accepted.includes(clean(j.work_mode)))
 }
 take(/\b(?:full[ -]time)\b/g,'Full-time',j=>/full[ -]?time/i.test(j.employment_type))
 take(/\b(?:part[ -]time)\b/g,'Part-time',j=>/part[ -]?time/i.test(j.employment_type))
 take(/\b(?:senior|sr)\b/g,'Senior',j=>/\b(sr|senior)\b/i.test(j.title+' '+j.level))
 q=q.replace(/\b(?:i'm|i am|i’d like|i'd like|based out of|based in|located in)\b/g,v=>v.endsWith('in')||v.endsWith('of')?'in':' ')
 q=q.replace(/\b(?:with|using|requiring|for)\s+([^]+)$/g,(all,tail)=>/\b(?:in|near|at)\s+/.test(q.slice(0,q.indexOf(all)))?' | '+tail:all)
 q=q.replace(/\b(?:find|show|give|list|please|me|i|want|looking|search|for|open|available|jobs?|roles?|positions?|opportunities|openings?|as|an?|the|with|using|and|only|that|are|can|you|work)\b/g,' ').replace(/\s+/g,' ').trim()
 q=q.replace(/\s*\|\s*$/,'')
 q=q.replace(/\b(in|near|based in|at|from) (.+?)(?= (?:in|near|at|from|\|) |$)/g,(_,prep,value)=>{
   const choices=value.trim().split(/ or /)
   const company=prep==='at'
   labels.push(value.trim())
   rules.push(j=>choices.some(v=>{
     if(company)return norm(j.company).includes(v)
     const location=norm(j.location_search||j.location).replace(/[^a-z0-9\u0080-\uffff]+/g,' ')
     return (' '+location+' ').includes(' '+v.replace(/[-.]/g,' ')+' ')
   }))
   return ' '
 })
 q=q.replace(/\|/g,' ').replace(/\s+/g,' ').trim()
 const groups=q.trim().split(/\s+or\s+/).map(part=>part.split(/\s+/).filter(Boolean))
 if(q.trim())labels.unshift(q.trim())
 return {labels,test(j){
   if(!rules.every(fn=>fn(j)))return false
   const text=norm(j.text||[j.title,j.company,j.department,j.employment_type,...(j.skills||[])].join(' '))
   return groups.some(group=>group.every(w=>{
     if(w==='swe'||w==='sde')return /software (development )?(engineer|developer)|\bs[wd]e\b/.test(text)
     if(w==='developer'||w==='engineer')return /developer|engineer/.test(text)
     return text.includes(w)||norm(j.location_search||j.location).includes(w)
   }))
 }}
}
