"""SSRF-resistant page download. Disabled unless UXPOSED_ALLOW_FETCH=1."""
import http.client
import ipaddress
import os
import socket
import ssl
from urllib.parse import urljoin, urlsplit

MAX_BYTES, TIMEOUT, MAX_REDIRECTS = 2_000_000, 8, 3

def enabled():
    return os.environ.get("UXPOSED_ALLOW_FETCH") == "1"

def check_url(url):
    """Validate the URL and return (parts, ip). The connection is pinned to that ip."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https"):
        raise ValueError("Only http and https URLs are allowed.")
    if not parts.hostname or parts.username or parts.password:
        raise ValueError("URL must have a host and no credentials.")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    if port not in (80, 443):
        raise ValueError("Only ports 80 and 443 are allowed.")
    try:
        ips = {info[4][0] for info in socket.getaddrinfo(parts.hostname, port, type=socket.SOCK_STREAM)}
    except (socket.gaierror, UnicodeError):
        raise ValueError("Host name could not be resolved.")
    for ip in ips:
        address = ipaddress.ip_address(ip.split("%")[0])
        address = getattr(address, "ipv4_mapped", None) or address
        if not address.is_global or address.is_multicast:
            raise ValueError("Private, local or reserved network addresses are blocked.")
    return parts, sorted(ips)[0]

def _request(parts, ip):
    secure = parts.scheme == "https"
    port = parts.port or (443 if secure else 80)
    conn = http.client.HTTPConnection(parts.hostname, port, timeout=TIMEOUT)
    sock = socket.create_connection((ip, port), TIMEOUT)   # no second DNS lookup
    if secure:
        sock = ssl.create_default_context().wrap_socket(sock, server_hostname=parts.hostname)
    conn.sock = sock
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    conn.request("GET", path, headers={"User-Agent": "UXPosed/1.0", "Accept": "text/html", "Accept-Encoding": "identity"})
    return conn, conn.getresponse()

def fetch(url):
    if not enabled():
        raise ValueError("URL fetching is disabled. Upload or paste HTML, or set UXPOSED_ALLOW_FETCH=1 on a machine you control.")
    for _ in range(MAX_REDIRECTS + 1):
        parts, ip = check_url(url)
        try:
            conn, res = _request(parts, ip)
            try:
                if res.status in (301, 302, 303, 307, 308):
                    url = urljoin(url, res.getheader("Location", ""))
                    continue
                if res.status != 200:
                    raise ValueError(f"The server answered with status {res.status}.")
                if "text/html" not in res.getheader("Content-Type", ""):
                    raise ValueError("That address did not return an HTML page.")
                body = res.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError("Page is larger than 2 MB.")
                return body.decode(res.headers.get_content_charset() or "utf-8", errors="replace")
            finally:
                conn.close()
        except (OSError, http.client.HTTPException, LookupError) as e:
            raise ValueError(f"Could not fetch the page ({type(e).__name__}).")
    raise ValueError("Too many redirects.")
