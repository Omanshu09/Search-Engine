from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse


@dataclass(frozen=True)
class TrustedSource:
    label: str
    category: str


_TRUSTED_DOMAINS = {
    "wikipedia.org": ("Wikipedia", "Encyclopedia"),
    "britannica.com": ("Britannica", "Encyclopedia"),
    "microsoft.com": ("Microsoft", "Company"),
    "google.com": ("Google", "Company"),
    "research.google": ("Google Research", "Research"),
    "blog.google": ("Google", "Company"),
    "deepmind.google": ("Google DeepMind", "Research"),
    "adobe.com": ("Adobe", "Company"),
    "ibm.com": ("IBM", "Company"),
    "nvidia.com": ("NVIDIA", "Company"),
    "aws.amazon.com": ("Amazon", "Company"),
    "amazon.science": ("Amazon Science", "Research"),
    "apple.com": ("Apple", "Company"),
    "oracle.com": ("Oracle", "Company"),
    "salesforce.com": ("Salesforce", "Company"),
    "intel.com": ("Intel", "Company"),
    "cisco.com": ("Cisco", "Company"),
    "redhat.com": ("Red Hat", "Company"),
    "meta.com": ("Meta", "Company"),
    "openai.com": ("OpenAI", "Company"),
    "anthropic.com": ("Anthropic", "Company"),
    "mozilla.org": ("Mozilla", "Company"),
    "python.org": ("Python", "Documentation"),
    "w3.org": ("W3C", "Documentation"),
    "kubernetes.io": ("Kubernetes", "Documentation"),
    "docker.com": ("Docker", "Documentation"),
    "pytorch.org": ("PyTorch", "Documentation"),
    "tensorflow.org": ("TensorFlow", "Documentation"),
    "nature.com": ("Nature", "Research"),
    "science.org": ("Science", "Research"),
    "arxiv.org": ("arXiv", "Research"),
    "ieee.org": ("IEEE", "Research"),
    "acm.org": ("ACM", "Research"),
    "springer.com": ("Springer", "Research"),
    "sciencedirect.com": ("ScienceDirect", "Research"),
    "jstor.org": ("JSTOR", "Research"),
    "who.int": ("World Health Organization", "Government"),
    "un.org": ("United Nations", "Government"),
    "europa.eu": ("European Union", "Government"),
    "worldbank.org": ("World Bank", "Government"),
    "oecd.org": ("OECD", "Government"),
    "reuters.com": ("Reuters", "News"),
    "apnews.com": ("Associated Press", "News"),
    "bbc.com": ("BBC", "News"),
    "bbc.co.uk": ("BBC", "News"),
}

_TRUSTED_SUFFIXES = {
    ".edu": "University",
    ".ac.uk": "University",
    ".ac.in": "University",
    ".edu.au": "University",
    ".gov": "Government",
    ".gov.uk": "Government",
    ".gov.in": "Government",
    ".nic.in": "Government",
    ".gov.au": "Government",
}

_EXCLUDED_HOSTS = {
    "sites.google.com",
    "groups.google.com",
    "docs.google.com",
    "drive.google.com",
    "play.google.com",
    "maps.google.com",
    "mail.google.com",
    "accounts.google.com",
    "photos.google.com",
    "news.google.com",
}

DISCOVERY_DOMAINS = (
    "wikipedia.org",
    "britannica.com",
    "ibm.com",
    "microsoft.com",
    "google.com",
    "aws.amazon.com",
    "adobe.com",
    "nvidia.com",
    "mit.edu",
    "nature.com",
    "nih.gov",
    "oracle.com",
)


def _host(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
    except ValueError:
        return ""
    host = host.lower()
    return host[4:] if host.startswith("www.") else host


def classify(url: str) -> Optional[TrustedSource]:
    host = _host(url)
    if not host or host in _EXCLUDED_HOSTS:
        return None

    parts = host.split(".")
    for start in range(len(parts) - 1):
        candidate = ".".join(parts[start:])
        if candidate in _TRUSTED_DOMAINS:
            label, category = _TRUSTED_DOMAINS[candidate]
            return TrustedSource(label=label, category=category)

    for suffix, category in _TRUSTED_SUFFIXES.items():
        if host.endswith(suffix) and len(host) > len(suffix):
            registrable = ".".join(host[: -len(suffix)].split(".")[-1:]) + suffix
            return TrustedSource(label=registrable, category=category)

    return None
