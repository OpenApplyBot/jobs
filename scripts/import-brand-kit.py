#!/usr/bin/env python3
"""Import the exact reviewed v1.0 brand archive; no network or credentials."""
import argparse, hashlib, shutil, tempfile, zipfile
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
EXPECTED="ea275edf0d3e01feeabf3cb980513b28e57e30383741bf68a585e9e24633983e"
SELECT={
"01-brand/logos/horizontal-primary.svg":"horizontal-primary.svg",
"01-brand/logos/horizontal-reverse.svg":"horizontal-reverse.svg",
"01-brand/logos/symbol-primary.svg":"symbol-primary.svg",
"01-brand/logos/symbol-reverse.svg":"symbol-reverse.svg",
"01-brand/icons/favicon.svg":"favicon.svg",
"01-brand/icons/favicon.ico":"favicon.ico",
"01-brand/icons/icon-180.png":"icon-180.png",
"01-brand/icons/icon-192.png":"icon-192.png",
"01-brand/icons/icon-512.png":"icon-512.png",
"01-brand/icons/app-icon-violet-1024.png":"app-icon-violet.png",
"02-press/social/og-default-dark.png":"og-default-dark.png",
"02-press/social/og-default-light.png":"og-default-light.png",
"02-press/social/internships-og.png":"internships-og.png",
"02-press/social/companies-og.png":"companies-og.png",
"02-press/social/tracker-og.png":"tracker-og.png",
"02-press/social/github-social-preview.png":"github-social-preview.png",
}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("archive",type=Path)
    args=p.parse_args()
    raw=args.archive.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=EXPECTED:raise SystemExit("Archive does not match the reviewed brand kit. Use the original supplied ZIP.")
    with tempfile.TemporaryDirectory() as tmp:
        staging=Path(tmp)/"kit"
        staging.mkdir()
        with zipfile.ZipFile(args.archive) as z:
            if len(z.infolist())>100 or sum(i.file_size for i in z.infolist())>15*1024*1024:raise SystemExit("Unexpected archive size")
            for i in z.infolist():
                parts=PurePosixPath(i.filename).parts
                if len(parts)<2 or parts[0]!="OpenApplyBot-Kit" or ".." in parts or "\\" in i.filename or i.is_dir() or (i.external_attr>>16)&0o170000==0o120000:raise SystemExit("Unexpected archive entry")
                target=staging.joinpath(*parts[1:])
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(z.read(i))
        for name in SELECT:
            if not (staging/name).is_file():raise SystemExit("Missing asset "+name)
        dest=ROOT/"site/brand-kit"
        shutil.copytree(staging,dest,dirs_exist_ok=True)
        (dest/"OpenApplyBot-Brand-and-Press-Kit.zip").write_bytes(raw)
        assets=ROOT/"site/assets/brand"
        assets.mkdir(parents=True,exist_ok=True)
        for name,target in SELECT.items():shutil.copyfile(staging/name,assets/target)
    print("Imported all original kit files and ZIP, plus selected website assets. Review git status, build, and commit the files.")
if __name__=="__main__":main()
