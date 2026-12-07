import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from discovery_metadata import location_choices,job_category,catalog_facets
class DiscoveryFacetsTest(unittest.TestCase):
    def test_geography(self):
        self.assertEqual(set(location_choices({"location":"Seattle, WA, USA"})),{"Country|United States","State / region|Washington","City|Seattle"})
        self.assertEqual(set(location_choices({"location":"Pune"})),{"Country|India","State / region|Maharashtra","City|Pune"})
        self.assertEqual(location_choices({"location":"Remote"}),[])
    def test_category_and_company(self):
        self.assertEqual(job_category({"title":"Data Engineer"}),"Data & AI")
        self.assertEqual(job_category({"title":"Software Engineer"}),"Software & IT")
        rows=[{"company":"A","category":"Software & IT","location_choices":["City|Pune"]}]
        facets=catalog_facets(rows,[{"company_name":"A"},{"company_name":"B"}])
        self.assertEqual(facets["company"],["A","B"])
        self.assertEqual(facets["counts"]["company"]["B"],0)
