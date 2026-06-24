"""Parse a job posting URL to infer role metadata and extract posting text."""

import ipaddress
import re
from dataclasses import dataclass
from html import unescape
from urllib.parse import urlparse

import httpx

from app.models import Industry, Level, Role

ROLE_PATTERNS: list[tuple[Role, list[str]]] = [
    (Role.ml_engineer, ["ml engineer", "machine learning engineer", "mle"]),
    (Role.ai_engineer, ["ai engineer", "artificial intelligence engineer"]),
    (Role.data_engineer, ["data engineer", "analytics engineer"]),
    (Role.data_scientist, ["data scientist", "research scientist"]),
    (Role.data_analyst, ["data analyst", "analytics analyst"]),
    (Role.business_analyst, ["business analyst", "product analyst"]),
]

LEVEL_PATTERNS: list[tuple[Level, list[str]]] = [
    (Level.staff, ["staff", "principal", "distinguished", "lead"]),
    (Level.senior, ["senior", "sr.", "sr "]),
    (Level.mid, ["mid", "intermediate"]),
]

INDUSTRY_PATTERNS: list[tuple[Industry, list[str]]] = [
    (Industry.financial_services, ["finance", "bank", "fintech", "investment"]),
    (Industry.healthcare, ["health", "medical", "pharma", "biotech"]),
    (Industry.retail_ecommerce, ["retail", "ecommerce", "e-commerce"]),
    (Industry.consulting, ["consulting", "consultant"]),
    (Industry.government, ["government", "federal", "public sector"]),
    (Industry.education, ["university", "education", "school"]),
    (Industry.media, ["media", "entertainment", "streaming"]),
    (Industry.energy, ["energy", "oil", "gas", "utility"]),
    (Industry.telecommunications, ["telecom", "telecommunications"]),
    (Industry.manufacturing, ["manufacturing", "industrial"]),
]


@dataclass
class ParsedJobPosting:
    url: str
    title: str
    company_name: str | None
    role: Role
    level: Level
    industry: Industry
    summary: str


def _validate_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Job URL must start with http:// or https://")
    if not parsed.netloc:
        raise ValueError("Invalid job URL")

    host = parsed.hostname or ""
    if host in {"localhost", "127.0.0.1"}:
        raise ValueError("Local URLs are not allowed")

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local:
            raise ValueError("Private network URLs are not allowed")
    except ValueError:
        pass

    return url.strip()


def _strip_html(html: str) -> str:
    html = re.sub(r"(?is)<script.*?>.*?</script>", " ", html)
    html = re.sub(r"(?is)<style.*?>.*?</style>", " ", html)
    html = re.sub(r"(?is)<[^>]+>", " ", html)
    return unescape(re.sub(r"\s+", " ", html)).strip()


def _extract_title(html: str) -> str:
    match = re.search(r"(?is)<title[^>]*>(.*?)</title>", html)
    if match:
        return unescape(re.sub(r"\s+", " ", match.group(1))).strip()
    return "Job Posting"


def _extract_company(title: str, text: str) -> str | None:
    at_match = re.search(r"\bat\s+([A-Za-z0-9&.,' \-]+)", title, re.IGNORECASE)
    if at_match:
        return at_match.group(1).strip(" -|")

    for pattern in (r"company[:\s]+([^\n|]{2,60})", r"employer[:\s]+([^\n|]{2,60})"):
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    if "|" in title:
        parts = [part.strip() for part in title.split("|") if part.strip()]
        if len(parts) >= 2:
            return parts[-1]

    return None


def _match_enum(text: str, patterns: list[tuple], default):
    lowered = text.lower()
    for value, keywords in patterns:
        if any(keyword in lowered for keyword in keywords):
            return value
    return default


async def parse_job_url(url: str) -> ParsedJobPosting:
    validated = _validate_url(url)

    async with httpx.AsyncClient(
        timeout=20.0,
        follow_redirects=True,
        headers={"User-Agent": "DS-Interviewer/1.0 (+job-url-parser)"},
    ) as client:
        response = await client.get(validated)
        response.raise_for_status()
        html = response.text

    title = _extract_title(html)
    text = _strip_html(html)
    combined = f"{title}\n{validated}\n{text[:6000]}"

    role = _match_enum(combined, ROLE_PATTERNS, Role.data_scientist)
    level = _match_enum(combined, LEVEL_PATTERNS, Level.mid)
    industry = _match_enum(combined, INDUSTRY_PATTERNS, Industry.technology)
    company_name = _extract_company(title, text)

    summary_parts = [f"Job posting URL: {validated}", f"Title: {title}"]
    if company_name:
        summary_parts.append(f"Company: {company_name}")
    summary_parts.append("")
    summary_parts.append(text[:2500])

    return ParsedJobPosting(
        url=validated,
        title=title,
        company_name=company_name,
        role=role,
        level=level,
        industry=industry,
        summary="\n".join(summary_parts),
    )
