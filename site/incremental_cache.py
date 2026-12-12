"""Disposable private caches; public output always comes from validated build inputs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import zlib


def fingerprint(value):
    return sha256(json.dumps(value, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()


class IncrementalCache:
    def __init__(self, path):
        self.db = None
        self.page_hits = self.term_hits = self.term_misses = 0
        try:
            fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
            os.close(fd)
            self.db = sqlite3.connect(path)
            self.db.execute("PRAGMA synchronous=NORMAL")
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS rendered(path TEXT PRIMARY KEY, fingerprint TEXT, digest TEXT);
                CREATE TABLE IF NOT EXISTS terms(key TEXT PRIMARY KEY, value BLOB NOT NULL);
            """)
        except (OSError, sqlite3.Error):
            self.disable()

    def disable(self):
        if self.db is not None:
            try:
                self.db.close()
            except sqlite3.Error:
                pass
        self.db = None

    def reuse(self, output, path, key):
        if self.db is None:
            return False
        try:
            row = self.db.execute("SELECT digest FROM rendered WHERE path=? AND fingerprint=?",(str(path),key)).fetchone()
            if row and output.reuse_digest(path,row[0]):
                self.page_hits += 1
                return True
        except (OSError, sqlite3.Error):
            self.disable()
        return False

    def remember(self, path, key, digest):
        if self.db is not None:
            try:
                self.db.execute("INSERT OR REPLACE INTO rendered VALUES(?,?,?)",(str(path),key,digest))
            except sqlite3.Error:
                self.disable()

    def search_terms(self, texts, version, compute):
        texts = set(texts)
        if self.db is None:
            return set().union(*(compute(t) for t in texts))
        by_key = {fingerprint([version,t]):t for t in texts}
        found = {}
        try:
            keys = list(by_key)
            for i in range(0,len(keys),500):
                batch = keys[i:i+500]
                if batch:
                    for key,value in self.db.execute("SELECT key,value FROM terms WHERE key IN ("+",".join("?"*len(batch))+")",batch):
                        terms=json.loads(zlib.decompress(value))
                        if not isinstance(terms,list) or any(not isinstance(t,str) or len(t)!=3 or not t.isascii() for t in terms):
                            raise ValueError("invalid cached terms")
                        found[key]=terms
            result=set()
            additions=[]
            for key,text in by_key.items():
                if key in found:
                    self.term_hits+=1
                    result.update(found[key])
                else:
                    self.term_misses+=1
                    terms=compute(text)
                    result.update(terms)
                    additions.append((key,zlib.compress(json.dumps(sorted(terms),separators=(",",":")).encode(),1)))
            self.db.executemany("INSERT OR IGNORE INTO terms VALUES(?,?)",additions)
            return result
        except (sqlite3.Error, ValueError, TypeError, zlib.error):
            self.disable()
            return set().union(*(compute(t) for t in texts))

    def finish(self):
        if self.db is None:
            return
        try:
            # The cache is disposable and bounded; never delete public content.
            self.db.execute("DELETE FROM terms WHERE rowid IN (SELECT rowid FROM terms ORDER BY rowid DESC LIMIT -1 OFFSET 1000000)")
            self.db.execute("DELETE FROM rendered WHERE rowid IN (SELECT rowid FROM rendered ORDER BY rowid DESC LIMIT -1 OFFSET 30000)")
            self.db.commit()
        except sqlite3.Error:
            pass
        finally:
            self.disable()
