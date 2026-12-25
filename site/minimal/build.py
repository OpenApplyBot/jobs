#!/usr/bin/env python3
"""Build the deliberately minimal OpenApplyBot job-title/apply-link website."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).resolve().parent
OUT = SOURCE / "dist"
API_BASE = os.environ.get("OPENAPPLYBOT_API_BASE", "").strip().rstrip("/")

if API_BASE and not API_BASE.startswith("https://"):
    raise SystemExit("OPENAPPLYBOT_API_BASE must be an HTTPS URL or empty for same-origin API.")

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)

for name in ("index.html", "app.js", "style.css"):
    shutil.copy2(SOURCE / name, OUT / name)

(OUT / "config.js").write_text(
    "window.OPENAPPLYBOT_API_BASE = " + json.dumps(API_BASE) + ";\n",
    encoding="utf-8",
)
(OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
(OUT / "_headers").write_text(
    "/*\n"
    "  X-Content-Type-Options: nosniff\n"
    "  Referrer-Policy: strict-origin-when-cross-origin\n"
    "  X-Frame-Options: DENY\n"
    "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
    "  Cache-Control: public, max-age=0, must-revalidate\n"
    "/app.js\n"
    "  Cache-Control: public, max-age=3600\n"
    "/style.css\n"
    "  Cache-Control: public, max-age=86400\n",
    encoding="utf-8",
)

print("Built minimal OpenApplyBot site at %s" % OUT)
print("API base: %s" % (API_BASE or "same origin"))
