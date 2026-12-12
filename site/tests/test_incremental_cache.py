import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_output import BuildOutput
from incremental_cache import IncrementalCache
from shard_search import ShardIndex


class IncrementalCacheTests(unittest.TestCase):
    def test_render_hit_and_changed_output_miss(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp)
            cache_path=site/"cache.sqlite3"
            out=BuildOutput(site)
            cache=IncrementalCache(cache_path)
            digest=out.write_text("example.html","original")
            cache.remember("example.html","version1",digest)
            cache.finish()
            out.output.rename(out.dist)
            out.close()
            second=BuildOutput(site)
            cache=IncrementalCache(cache_path)
            try:
                self.assertTrue(cache.reuse(second,"example.html","version1"))
                self.assertFalse(cache.reuse(second,"example.html","version2"))
                second.write_text("example.html","changed")
                self.assertEqual((second.dist/"example.html").read_text(),"original")
                (second.dist/"example.html").write_text("corrupted")
                self.assertFalse(cache.reuse(second,"example.html","version1"))
            finally:
                cache.finish()
                second.close()

    def test_search_equivalence_and_cross_shard_reuse(self):
        rows=[{"title":"Python Engineer","company":"Example","skills":["SQL"]},
              {"title":"Développeur","company":"Other","location":"Pune"}]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"cache.sqlite3"
            cache=IncrementalCache(path)
            first=ShardIndex(cache)
            first.add(rows)
            self.assertEqual(cache.term_misses,2)
            cache.finish()
            cache=IncrementalCache(path)
            second=ShardIndex(cache)
            direct=ShardIndex()
            for batch in ([rows[1]],[rows[0]]):
                second.add(batch)
                direct.add(batch)
            self.assertEqual(second.postings,direct.postings)
            self.assertEqual(second.facets,direct.facets)
            self.assertEqual(cache.term_hits,2)
            self.assertEqual(cache.term_misses,0)
            cache.finish()
