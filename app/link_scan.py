import base64
import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit

import idna
import requests
import tldextract

VT_URLS = "https://www.virustotal.com/api/v3/urls"
# Use the bundled suffix list. Never fetch a suffix list during a scan.
SUFFIXES = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)
NONPUBLIC_SUFFIXES = {"localhost", "local", "internal", "test", "example", "invalid", "onion"}


def normalize_url(raw):
    value = raw.strip()
    if len(value) > 2048 or not value or re.search(r"[\s\\\x00-\x1f\x7f]", value):
        raise ValueError("Enter a URL of up to 2,048 characters without spaces or control characters.")
    if "://" not in value and re.match(r"^[\w.-]+(?::\d+)?(?:[/?#]|$)", value):
        value = "https://" + value
    try:
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError
        host = parsed.hostname.removesuffix(".")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
            host = idna.encode(host, uts46=True).decode("ascii")
        port = parsed.port
        if port == 0 or (address and "%" in host):
            raise ValueError
    except (ValueError, idna.IDNAError):
        raise ValueError("Enter a valid HTTP or HTTPS URL, such as https://example.com/.") from None
    if address is None and "." not in host and host != "localhost":
        raise ValueError("Enter a URL with a valid hostname or IP address.")
    return parsed, host, address, port


def assess_url(raw, api_key, consent=False):
    parsed, host, address, port = normalize_url(raw)
    suffix = SUFFIXES(host)
    evidence = []
    if address:
        evidence.append("Uses a numeric IP address instead of a domain name")
    if parsed.scheme == "http":
        evidence.append("Uses HTTP, which does not encrypt the connection")
    if "@" in parsed.netloc:
        evidence.append("Contains user information before the hostname")
    if any(part.startswith("xn--") for part in host.split(".")):
        evidence.append("Contains an internationalized hostname. Check visually similar characters.")
    if port not in (None, 80, 443):
        evidence.append("Uses a nonstandard web port")
    if raw.count("%") >= 4:
        evidence.append("Contains several encoded characters")
    risk = "suspicious" if evidence else "unknown"
    # Restrict external calls to explicitly approved public domain roots.
    # Paths, subdomains and URL parameters can contain private information.
    eligible = (
        not address and suffix.suffix and suffix.domain and not suffix.subdomain
        and not suffix.is_private and host.split(".")[-1] not in NONPUBLIC_SUFFIXES
        and host not in {"example.com", "example.org", "example.net"}
        and not any(part.startswith("xn--") for part in host.split("."))
        and "@" not in parsed.netloc and port is None and parsed.path in ("", "/")
        and "?" not in raw and "#" not in raw
    )
    if not eligible:
        reputation, detections = "Local only: external checks are limited to public domain roots without private URL details.", None
    elif not consent:
        reputation, detections = "Local only: external checking was not authorized.", None
    elif not api_key:
        reputation, detections = "VirusTotal is unavailable because no API key is configured.", None
    else:
        canonical = urlunsplit((parsed.scheme, host, "/", "", ""))
        reputation, detections = vt_reputation(canonical, api_key)
    if detections is not None:
        malicious, suspicious, reviewed = detections
        evidence.append(f"VirusTotal: {malicious} malicious and {suspicious} suspicious reports.")
        if malicious >= 2:
            risk = "high-risk"
        elif malicious or suspicious:
            risk = "suspicious"
        elif reviewed and not evidence[:-1]:
            risk = "low-risk"
    return {
        "risk": risk, "evidence": evidence, "reputation": reputation,
        "advice": "Keep the link closed while you verify the sender and visit the service using a known address.",
    }


def vt_reputation(url, api_key):
    encoded = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    options = {"headers": {"x-apikey": api_key}, "timeout": (3, 6), "allow_redirects": False}
    try:
        reply = requests.get(f"{VT_URLS}/{encoded}", **options)
        if reply.status_code == 404:
            reply = requests.post(VT_URLS, data={"url": url}, **options)
            if reply.status_code in (200, 201, 202):
                return "Submitted with consent. Analysis is pending; run the check again later.", None
        elif reply.status_code == 200:
            stats = reply.json()["data"]["attributes"]["last_analysis_stats"]
            values = tuple(stats.get(key, 0) for key in ("malicious", "suspicious", "harmless"))
            if any(type(value) is not int or value < 0 for value in values):
                raise ValueError
            return "Existing VirusTotal report retrieved.", values
        if reply.status_code == 429:
            return "VirusTotal rate limit reached. Try again later.", None
        if reply.status_code in (401, 403):
            return "VirusTotal did not authorize this request. Check the configured key and its permissions.", None
    except requests.Timeout:
        return "VirusTotal did not respond in time.", None
    except (requests.RequestException, ValueError, KeyError, AttributeError, TypeError):
        pass
    return "VirusTotal reputation is currently unavailable.", None
