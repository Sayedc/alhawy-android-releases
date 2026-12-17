#!/usr/bin/env python3
"""Ask YouTube for one ordinary video and say whether the answer is still usable.

This is the alarm that runs before people notice: a real request, the same shape the app sends, on
a fixed video. Three outcomes are told apart, because they mean different things:

  ok            the player answered, for the video that was asked, with formats
  ip_blocked    the answer is a wall aimed at the address (login required / not a bot), which says
                nothing about the app - GitHub's runners are datacenter addresses
  broken        the answer came back for a different video, or with no formats at all
"""
import json
import sys
import urllib.request

VIDEO = "dQw4w9WgXcQ"
KEY = "AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8"
BODY = {
    "context": {
        "client": {
            "clientName": "ANDROID_VR",
            "clientVersion": "1.65.10",
            "androidSdkVersion": 32,
            "osName": "Android",
            "osVersion": "12",
            "hl": "ar",
            "gl": "EG",
        }
    },
    "videoId": VIDEO,
    "contentCheckOk": True,
    "racyCheckOk": True,
}


def main():
    req = urllib.request.Request(
        f"https://www.youtube.com/youtubei/v1/player?key={KEY}&prettyPrint=false",
        data=json.dumps(BODY).encode(),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "com.google.android.apps.youtube.vr.oculus/1.65.10 (Linux; U; Android 12; "
                          "en_US; Quest 3 Build/SQ3A.220605.009.A1) gzip",
            "X-Goog-Api-Format-Version": "2",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code = r.status
            data = json.loads(r.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        print(f"broken: request failed: {exc}")
        return 2

    status = (data.get("playabilityStatus") or {}).get("status", "")
    reason = (data.get("playabilityStatus") or {}).get("reason", "")
    if status and status != "OK":
        low = (status + " " + reason).lower()
        if "login" in low or "bot" in low or "sign in" in low:
            print(f"ip_blocked: {status} {reason}")
            return 0
        print(f"broken: {status} {reason}")
        return 2
    details = data.get("videoDetails") or {}
    if details.get("videoId") != VIDEO:
        print(f"broken: asked {VIDEO}, answered {details.get('videoId')}")
        return 2
    formats = (data.get("streamingData") or {}).get("formats") or []
    adaptive = (data.get("streamingData") or {}).get("adaptiveFormats") or []
    if not formats and not adaptive:
        print("broken: no formats in the answer")
        return 2
    print(f"ok: {details.get('title', '')[:40]} formats={len(formats)} adaptive={len(adaptive)} http={code}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
