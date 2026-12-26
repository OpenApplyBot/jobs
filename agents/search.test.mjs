import assert from 'node:assert/strict'
import {compileSearch} from './search.mjs'
const job={title:'Software Developer',company:'Example',level:'Entry level',location:'Pune, India',work_mode:'Hybrid',employment_type:'Full-time',skills:['Python']}
for(const query of ['Jobs in India for freshers','Show me full time software engineer roles in Pune','Remote or hybrid jobs in Pune or Bangalore','jobs in Pune with Python','Find roles at Example in India','junior positions near Pune']){
 assert.ok(compileSearch(query).test(job),query)
}
for(const query of ['Remote jobs in India','part time jobs','senior jobs','jobs in Bangalore','internships in India','jobs at Another'])assert.ok(!compileSearch(query).test(job),query)
assert.ok(!compileSearch('jobs in India').test({...job,location:'Indianapolis'}))
assert.ok(compileSearch('internships in Bangalore').test({...job,location:'Bengaluru',is_internship:true}))
