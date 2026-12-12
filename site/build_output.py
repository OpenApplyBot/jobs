"""Build privately and publish only complete output; coordinate with deployment (Linux/macOS)."""
import atexit
import fcntl
import os
from hashlib import sha256
import shutil
import tempfile
from pathlib import Path

class BuildOutput:
    def __init__(self, site):
        self.site=Path(site)
        self.dist=self.site/"dist"
        self.lock=(self.site/".dist.lock").open("a")
        # Serialize builders, and never change output during an active upload.
        fcntl.flock(self.lock,fcntl.LOCK_EX)
        self.stage=Path(tempfile.mkdtemp(prefix=".build-",dir=self.site))
        self.output=self.stage/"output"
        self.previous=self.stage/"previous"
        self.output.mkdir()
        self.preserve=False
        self.reused=0
        self.written=0
        atexit.register(self.close)

    def reuse_digest(self, path, digest):
        rel=Path(path)
        if rel.is_absolute() or '..' in rel.parts:
            raise ValueError('invalid output path')
        old=self.dist/rel
        dst=self.output/rel
        if not old.is_file() or old.is_symlink() or sha256(old.read_bytes()).hexdigest()!=digest:
            return False
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        try:
            os.link(old,dst)
            self.reused+=1
            return True
        except OSError:
            return False

    def write_text(self, path, value):
        """Reuse byte-identical prior output; never modify the published inode."""
        rel = Path(path)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("invalid output path")
        dst = self.output / rel
        old = self.dist / rel
        data = value.encode("utf-8")
        dst.parent.mkdir(parents=True, exist_ok=True)
        # A path emitted twice must use copy-on-write, not truncate a hard link.
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        if old.is_file() and not old.is_symlink() and old.stat().st_size == len(data):
            try:
                if old.read_bytes() == data:
                    os.link(old, dst)
                    self.reused += 1
                    return sha256(data).hexdigest()
            except OSError:
                pass
        dst.write_bytes(data)
        self.written += 1
        return sha256(data).hexdigest()

    def publish(self):
        if not all((self.output/name).is_file() for name in ("index.html","404.html","_headers","_redirects","robots.txt","sitemap.xml","data/seo-report.json","data/indexnow-manifest.json")):
            raise ValueError("Refusing to publish incomplete build")
        if self.dist.exists():
            self.dist.rename(self.previous)
        try:
            self.output.rename(self.dist)
        except BaseException:
            if self.previous.exists():
                try:self.previous.rename(self.dist)
                except BaseException:
                    self.preserve=True
                    raise
            raise

    def close(self):
        if not self.preserve:shutil.rmtree(self.stage,ignore_errors=True)
        if not self.lock.closed:self.lock.close()
