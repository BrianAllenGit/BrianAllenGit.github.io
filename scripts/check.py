#!/usr/bin/env python3
"""Head and policy checker for one public page. Exit 0 only if every check passes.
Usage: check.py URL            live or local URL (must return 200 with no redirect)
       check.py --file PATH --base URL   check saved HTML (fixtures); skips the HTTP check
Standard library only."""
import sys, re, json, urllib.request, urllib.error, urllib.parse, html as H

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None

def fetch(url):
    op = urllib.request.build_opener(NoRedirect)
    try:
        r = op.open(urllib.request.Request(url, headers={"User-Agent": "seo-check/1"}), timeout=20)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""

def main(argv):
    base = None; path = None; args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--file": path = argv[i + 1]; i += 2
        elif argv[i] == "--base": base = argv[i + 1]; i += 2
        else: args.append(argv[i]); i += 1
    if path:
        status, page = 200, open(path, encoding="utf-8").read(); url = base
    else:
        url = args[0]; status, page = fetch(url); base = url
    res = []
    def ok(c, m): res.append((bool(c), m))
    ok(status == 200, f"HTTP {status} with no redirect")
    head = page[:page.find("</head>")] if "</head>" in page else page
    t = re.search(r"<title>(.*?)</title>", head, re.S)
    title = H.unescape(t.group(1)).strip() if t else ""
    ok(30 <= len(title) <= 65, f"title {len(title)} chars (30-65): {title[:70]}")
    def meta(attr, name):
        m = re.search(r'<meta\s+%s="%s"\s+content="([^"]*)"' % (attr, re.escape(name)), head)
        return H.unescape(m.group(1)) if m else None
    d = meta("name", "description")
    ok(d and 120 <= len(d) <= 165, f"meta description {len(d or '')} chars (120-165)")
    c = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    ok(c and c.group(1).startswith("https://"), f"canonical {c.group(1) if c else None}")
    for l in ("es", "en", "x-default"):
        ok(re.search(r'<link rel="alternate" hreflang="%s" href="https://[^"]+"' % l, head), f"hreflang {l}")
    for p in ("og:title", "og:description", "og:type", "og:url", "og:image", "og:image:alt", "og:locale", "og:locale:alternate", "og:site_name", "og:image:width", "og:image:height"):
        ok(meta("property", p), p)
    oi = meta("property", "og:image"); ok(oi and oi.startswith("https://"), "og:image absolute https")
    ok(meta("name", "twitter:card") == "summary_large_image", "twitter:card summary_large_image")
    for n in ("twitter:title", "twitter:description", "twitter:image", "twitter:image:alt"): ok(meta("name", n), n)
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', head, re.S)
    ok(blocks, "JSON-LD present")
    for b in blocks:
        try: json.loads(b); ok(True, "JSON-LD parses")
        except Exception as e: ok(False, f"JSON-LD parses: {e}")
    host = urllib.parse.urlparse(base).netloc if base else ""
    bad = []
    for m in re.finditer(r"<(?:script|link|img|iframe)\b[^>]*?\b(?:src|href)=\"(https?://[^\"]+)\"", page):
        tag = m.group(0)
        if tag.startswith("<link") and 'rel="stylesheet"' not in tag and 'rel="preload"' not in tag: continue
        if urllib.parse.urlparse(m.group(1)).netloc != host: bad.append(m.group(1))
    ok(not bad, "no off-host script, stylesheet, image or frame" + (": " + ", ".join(bad) if bad else ""))
    fails = 0
    for good, m in res:
        print(("PASS " if good else "FAIL ") + m)
        fails += not good
    print(f"{len(res) - fails}/{len(res)} passed")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
