import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from growth_metadata import normalize, split_labeled_title
class DiscoveryTitleTest(unittest.TestCase):
    def test_labeled_title(self):
        row=normalize({"title":"Senior Analyst Data and Process Management Location: Hyderabad, India Category: Commercial Excellence","location":"","department":""})
        self.assertEqual(row["title"],"Senior Analyst Data and Process Management")
        self.assertEqual(row["location"],"Hyderabad, India")
        self.assertEqual(row["department"],"Commercial Excellence")
    def test_structured_fields_preserved(self):
        self.assertEqual(split_labeled_title("Engineer Location: London Category: IT","Pune","Engineering"),("Engineer","Pune","Engineering"))
        self.assertEqual(split_labeled_title("Location: Product Manager","",""),("Location: Product Manager","",""))
