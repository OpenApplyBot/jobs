import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from growth_metadata import normalize

class ProductMetadataTests(unittest.TestCase):
    def test_employment_variants(self):
        for value in ("FULL_TIME","FullTime","Full time","Full-Time"):
            self.assertEqual(normalize({"employment_type":value})["employment_type"],"Full-time")
        self.assertEqual(normalize({"employment_type":"Regular"})["employment_type"],"Regular")

    def test_location_artifacts(self):
        self.assertEqual(normalize({"location":"undefined, in"})["location"],"India")
        self.assertEqual(normalize({"location":"Stockholm, Stockholm County,SE, {'@type': 'Country', 'name': 'SE'}"})["location"],"Stockholm, Stockholm County, Sweden")
        self.assertEqual(normalize({"location":"undefined"})["location"],"")

if __name__=="__main__":
    unittest.main()
