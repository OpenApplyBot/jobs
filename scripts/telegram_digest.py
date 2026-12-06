#!/usr/bin/env python3
"""Opt-in channel digest. Dry run by default; token stays in environment."""
import argparse,json,os
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
STATE=Path.home()/".local/share/openapplybot/telegram-digest.sha256"
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--apply",action="store_true")
    args=p.parse_args()
    text=(ROOT/"data/collections/digest.txt").read_text()[:3800]
    if not args.apply:print(text);return
    token=os.environ.get("OPENAPPLY_TELEGRAM_TOKEN")
    channel=os.environ.get("OPENAPPLY_TELEGRAM_CHANNEL")
    if not token or not channel:raise SystemExit("Set OPENAPPLY_TELEGRAM_TOKEN and OPENAPPLY_TELEGRAM_CHANNEL privately.")
    fingerprint=sha256(text.encode()).hexdigest()
    if STATE.exists() and STATE.read_text().strip()==fingerprint:print("Digest already sent");return
    payload=json.dumps({"chat_id":channel,"text":text,"link_preview_options":{"is_disabled":True}}).encode()
    try:
        with urlopen(Request("https://api.telegram.org/bot"+token+"/sendMessage",data=payload,headers={"Content-Type":"application/json"},method="POST"),timeout=30) as r:
            result=json.load(r)
    except (HTTPError,URLError):raise SystemExit("Telegram request failed. Verify token, channel and bot permissions; no notification state changed.") from None
    if not result.get("ok"):raise SystemExit("Telegram did not accept message.")
    STATE.parent.mkdir(parents=True,exist_ok=True);STATE.write_text(fingerprint)
    print("Digest sent to authorized channel.")
if __name__=="__main__":main()
