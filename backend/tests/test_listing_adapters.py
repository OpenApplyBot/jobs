from app.scrapers import eightfold, rapid7_com, northropgrumman_com, ptc_com
from app.scrapers import siemens_healthineers_com, sony_com, coca_colacompany_com

def test_eightfold_tenant_and_pagination(monkeypatch):
    calls=[]
    class Response:
        def __init__(self,p):self.p=p
        def json(self):return self.p
    def fake_get(url,params):
        calls.append((url,params))
        return Response({"data":{"count":2,"positions":[{"id":params["start"]+1,"name":"Engineer","positionUrl":"/careers/job/"+str(params["start"]+1),"locations":["Pune"]}]}})
    monkeypatch.setattr(eightfold,"get",fake_get)
    monkeypatch.setattr(eightfold.time,"sleep",lambda _:None)
    rows=northropgrumman_com.scrape()
    assert len(rows)==2
    assert [x[1]["start"] for x in calls]==[0,1]
    assert all(x[1]["domain"]=="ngc.com" for x in calls)
    assert calls[0][0]=="https://jobs.northropgrumman.com/api/pcsx/search"
    assert rows[0]["url"]=="https://jobs.northropgrumman.com/careers/job/1"

def test_ptc_and_workday_boards(monkeypatch):
    monkeypatch.setattr(ptc_com,"_scrape",lambda url,domain,company:(url,domain))
    assert ptc_com.scrape()[1]=="ptc.com"
    for module,expected in [(siemens_healthineers_com,"https://onehealthineers.wd3.myworkdayjobs.com/SHSJB"),(sony_com,"https://sonyglobal.wd1.myworkdayjobs.com/SonyGlobalCareers"),(coca_colacompany_com,"https://coke.wd1.myworkdayjobs.com/coca-cola-careers")]:
        monkeypatch.setattr(module,"_scrape",lambda url:url)
        assert module.scrape()==expected

def test_rapid7_table():
    html='<table><tr><td><a href="/jobs/senior-ai-engineer-pune-india-1fad6529-51e6-429e-9c78-4a8ff0bbd836">Senior AI Engineer</a></td><td>R12625</td><td>Product &amp; Engineering</td><td>Pune, India</td><td>Hybrid</td></tr></table><a href="/jobs/search?page=2">Next</a>'
    rows=list(rapid7_com.parse_page(html).values())
    assert len(rows)==1
    assert rows[0]["location"]=="Pune, India"
    assert rows[0]["department"]=="Product & Engineering"
