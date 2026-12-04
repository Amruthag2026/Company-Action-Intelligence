"""Fetches a few high-signal public pages of a company site and returns clean, source-tagged text."""
import ipaddress, socket, logging
from urllib.parse import urlparse, urljoin
import httpx
from bs4 import BeautifulSoup

log = logging.getLogger("cai.research")
PATHS = ["", "/about", "/about-us", "/company", "/products", "/product", "/careers", "/jobs", "/blog", "/news"]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; CompanyActionBot/0.1)"}

class UserError(Exception): ...        # safe to show to the user
class ResearchError(UserError): ...

def normalize_url(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw: raise UserError("Please enter a company website.")
    if not raw.startswith(("http://", "https://")): raw = "https://" + raw
    p = urlparse(raw)
    if not p.netloc or "." not in p.netloc: raise UserError("That doesn't look like a valid website URL.")
    return f"{p.scheme}://{p.netloc.lower()}"

def _is_public(host: str) -> bool:
    """SSRF guard: only allow hosts whose every IP address is a normal public internet address."""
    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
                return False
        return True
    except Exception:
        return False

MAX_REDIRECTS = 3

def _safe_get(client: httpx.Client, url: str):
    """GET that follows redirects ONE BY ONE and re-checks every hop (a public site must not redirect us to an internal address)."""
    for _ in range(MAX_REDIRECTS + 1):
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or not _is_public(parsed.hostname):
            raise ResearchError("We couldn't reach that website. Check the URL and try again.")
        r = client.get(url)
        if r.is_redirect and r.headers.get("location"):
            url = urljoin(url, r.headers["location"]); continue
        return r
    raise ResearchError("That website redirected too many times.")

def fetch_pages(base: str, max_chars=3500):
    if not _is_public(urlparse(base).hostname or ""):
        raise ResearchError("We couldn't reach that website. Check the URL and try again.")
    pages = []
    with httpx.Client(follow_redirects=False, timeout=8, headers=HEADERS) as c:
        for path in PATHS:
            url = urljoin(base + "/", path.lstrip("/"))
            try:
                r = _safe_get(c, url)
                if r.status_code != 200 or "html" not in r.headers.get("content-type", ""): continue
                soup = BeautifulSoup(r.text, "html.parser")
                for t in soup(["script", "style", "noscript", "svg", "nav", "footer"]): t.decompose()
                text = " ".join(soup.get_text(" ").split())
                if len(text) > 200: pages.append({"url": str(r.url), "text": text[:max_chars]})
            except ResearchError as e:
                log.warning("blocked/failed %s: %s", url, e)
            except Exception as e:
                log.info("fetch failed %s: %s", url, e)
    if not pages:
        raise ResearchError("We couldn't retrieve reliable information for this company. The site may block automated access or be unavailable.")
    return pages

def to_source_text(pages) -> str:
    return "\n\n".join(f"[SOURCE: {p['url']}]\n{p['text']}" for p in pages)
