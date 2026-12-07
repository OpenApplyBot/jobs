from unittest.mock import patch, Mock
from app.scrapers import public_feeds, auto
def test_identify_and_discover():
    assert public_feeds.identify("https://acme.jobs.personio.de/job/1")==("personio","https://acme.jobs.personio.de")
    assert public_feeds.identify("https://acme.breezy.hr.evil.example/") is None
    assert ("public_feed","https://acme.bamboohr.com") in auto._provider_targets("https://acme.org",'<a href="https://acme.bamboohr.com/careers">Jobs</a>')
def test_personio_feed():
    response=Mock(content=b"<workzag-jobs><position><id>42</id><name>Engineer</name><office>Pune, India</office><department>Engineering</department></position></workzag-jobs>")
    with patch.object(public_feeds,"get",return_value=response):
        jobs=public_feeds.scrape("https://acme.jobs.personio.de")
    assert len(jobs)==1 and jobs[0]["source_job_id"]=="42" and jobs[0]["location"]=="Pune, India"
def test_breezy_feed():
    response=Mock();response.json.return_value=[{"id":"1","name":"Engineer","url":"https://acme.breezy.hr/p/1","location":{"city":"Pune","state":"Maharashtra","country":"India","is_remote":True},"type":{"name":"Full-time"}}]
    with patch.object(public_feeds,"get",return_value=response):
        jobs=public_feeds.scrape("https://acme.breezy.hr")
    assert jobs[0]["raw_payload"]["work_mode"]=="Remote"
def test_bamboo_feed():
    response=Mock();response.json.return_value={"result":[{"id":"1","jobOpeningName":"Engineer","location":{"city":"Pune","country":"India"}}]}
    with patch.object(public_feeds,"get",return_value=response):
        jobs=public_feeds.scrape("https://acme.bamboohr.com")
    assert jobs[0]["url"]=="https://acme.bamboohr.com/careers/1"
def test_teamtailor_feed():
    response=Mock(content=b"<rss><channel><item><title>Engineer</title><link>https://acme.teamtailor.com/jobs/1</link><guid>1</guid></item></channel></rss>")
    with patch.object(public_feeds,"get",return_value=response):
        jobs=public_feeds.scrape("https://acme.teamtailor.com")
    assert jobs[0]["title"]=="Engineer"
def test_rippling_feed():
    response=Mock();response.json.return_value={"items":[{"id":"1","name":"Engineer","url":"https://ats.rippling.com/acme/jobs/1"}],"totalPages":1}
    with patch.object(public_feeds,"get",return_value=response):
        jobs=public_feeds.scrape("https://ats.rippling.com/acme/jobs")
    assert jobs[0]["source_job_id"]=="1"
