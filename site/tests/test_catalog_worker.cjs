const assert = require("node:assert/strict");
const { matcher, locationMatches } = require("../assets/catalog-worker.js");

const now = Date.now();
const filters = {
  q: "jobs in India", location: "", skill: "", company: [], kind: [], mode: [],
  level: [], age: 0, postedAge: 0, unapplied: false, unviewed: false,
  salary: false, batch: "", offcampus: false, visa: false, since: 0,
  savedOnly: false, watchedOnly: false, hidden: [], viewed: [], watched: [],
  saved: [], applied: [], sort: "relevance", scope: "", now
};
const job = {
  id: "india-job", title: "Software Engineer", company: "Example",
  location: "Bengaluru, India", location_search: "Bengaluru India Bangalore",
  work_mode: "Hybrid", employment_type: "Full-time", level: "Entry level",
  skills: ["Python"], last_seen: new Date(now).toISOString(),
  first_seen: new Date(now).toISOString()
};
const indianapolis = {
  ...job, id: "us-job", location: "Indianapolis, United States",
  location_search: "Indianapolis United States"
};

assert.equal(locationMatches(job.location_search, "India"), true);
assert.equal(locationMatches(indianapolis.location_search, "India"), false);
assert.notEqual(matcher(filters)(job), null);
assert.equal(matcher(filters)(indianapolis), null);
assert.equal(matcher({ ...filters, q: "", location: "India" })(indianapolis), null);
assert.notEqual(matcher({ ...filters, q: "", location: "India" })(job), null);
console.log("catalog worker location/NLP tests passed");
