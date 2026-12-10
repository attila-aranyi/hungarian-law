#!/usr/bin/env python3
"""Download the Magyar Közlöny issues the pilot uses into .cache/mk/ (once; cached).

  python3 -I tools/fetch.py

Source: magyarkozlony.hu, the official gazette. Each file is checked against its SHA-256.
"""
import hashlib, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISSUES = {
    # Magyar Közlöny 2013. évi 31. szám (2013-02-26): 2013. évi V. törvény a Polgári Törvénykönyvről
    "2013-031.pdf": ("https://magyarkozlony.hu/hivatalos-lapok/e017bfae7e1b534fd9d81197dd02a31a7c73a1a6"
                     "/dokumentumok/edf92716b0c2b4fa3131ca42f6a5a8b328c9e91c/letoltes",
                     "92a6eb335f64665aaf5bd83432df1e7cf6144b5eb47ad07871a51606cdc59970"),
}


def main():
    d = os.path.join(ROOT, ".cache", "mk")
    os.makedirs(d, exist_ok=True)
    for name, (url, sha) in ISSUES.items():
        p = os.path.join(d, name)
        if not os.path.exists(p):
            req = urllib.request.Request(url, headers={"User-Agent": "hungarian-law research fetcher"})
            with urllib.request.urlopen(req, timeout=120) as r, open(p + ".part", "wb") as f:
                f.write(r.read())
            os.replace(p + ".part", p)
        got = hashlib.sha256(open(p, "rb").read()).hexdigest()
        if got != sha:
            sys.exit(f"{name}: SHA-256 {got}, expected {sha}")
        print(f"ok {name}")


if __name__ == "__main__":
    main()
