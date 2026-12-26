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
 take(/\b(remote|hybrid|on[ -]?site)\b(?:\s+or\s+(remote|hybrid|on[ -]?site)\b)?/g,q.match(/\b(remote|hybrid|on[ -]?site)\b/g)?.join(' or '),((modes)=>j=>modes.includes(norm(j.work_mode).replace(/[ -]/g,'')))((q.match(/\b(remote|hybrid|on[ -]?site)\b/g)||[]).map(x=>x.replace(/[ -]/g,''))))
 q=q.replace(/\b(?:find|show|give|list|please|me|i|want|looking|search|for|open|available|jobs?|roles?|positions?|opportunities|openings?|as|an?|the|with|using|and|only|that|are|can|you|work)\b/g,' ').replace(/\s+/g,' ').trim()
 q=q.replace(/\b(in|near|based in|at|from) (.+?)(?= (?:in|near|at|from) |$)/g,(_,prep,value)=>{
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
