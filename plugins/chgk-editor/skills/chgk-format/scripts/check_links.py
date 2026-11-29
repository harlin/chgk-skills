#!/usr/bin/env python3
"""Check that source links of a ЧГК question open.

Usage:
    python3 -I check_links.py URL [URL ...]

Prints one tab-separated line per URL: status, HTTP code or error, final URL, original URL.
Status is one of:
    ok       the page opened (2xx, possibly after redirects)
    broken   the page is gone: 404/410, unknown domain, invalid URL
    unclear  the site refused an automated client or did not answer (401/403/429/5xx, timeout);
             the link may still work in a browser

Politeness: one request at a time, a pause between requests, a HEAD first and a GET only
when HEAD is not allowed. Only the Python standard library is used.
"""

import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 15
PAUSE = 1.0  # seconds between requests
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) chgk-skills-link-check"


def to_ascii(url):
    """Turn an IRI (Cyrillic path, IDN domain) into a URL urllib can send."""
    p = urllib.parse.urlsplit(url)
    host = p.hostname.encode("idna").decode("ascii") if p.hostname else ""
    netloc = host + (f":{p.port}" if p.port else "")
    safe = "/%:@!$&'()*+,;=-._~"
    return urllib.parse.urlunsplit((
        p.scheme, netloc,
        urllib.parse.quote(p.path, safe=safe),
        urllib.parse.quote(p.query, safe=safe + "?"),
        urllib.parse.quote(p.fragment, safe=safe + "?"),
    ))


def request(url, method):
    req = urllib.request.Request(to_ascii(url), method=method, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.status, resp.geturl()


def check(url):
    if not url.startswith(("http://", "https://")):
        return "broken", "not an http(s) URL", url
    for method in ("HEAD", "GET"):
        try:
            code, final = request(url, method)
            return "ok", str(code), final
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (400, 403, 405, 501):
                time.sleep(PAUSE)
                continue  # some sites reject HEAD only
            if e.code in (404, 410):
                return "broken", str(e.code), url
            return "unclear", str(e.code), url
        except urllib.error.URLError as e:
            reason = e.reason
            if isinstance(reason, socket.gaierror):
                return "broken", "unknown domain", url
            if isinstance(reason, (socket.timeout, TimeoutError)):
                return "unclear", "timeout", url
            return "unclear", str(reason)[:80], url
        except (socket.timeout, TimeoutError):
            return "unclear", "timeout", url
        except ValueError as e:
            return "broken", f"invalid URL: {e}"[:80], url
    return "unclear", "no answer", url


def main(argv):
    urls = [u.strip().rstrip(".,;)") for u in argv if u.strip()]
    if not urls:
        sys.exit(__doc__)
    for i, url in enumerate(urls):
        if i:
            time.sleep(PAUSE)
        status, detail, final = check(url.replace("\\_", "_"))
        print(f"{status}\t{detail}\t{final}\t{url}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
