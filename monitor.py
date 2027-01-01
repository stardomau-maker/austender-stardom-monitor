#!/usr/bin/env python3
"""
Daily AusTender monitor for Stardom building material packages.
Filters Australian government contract notices and (when available) open tenders
for relevance to steel framing, windows & doors, kitchens, bathrooms, flooring,
modular/prefabricated housing, and building material packages.
"""

import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any
import os

# Keywords relevant to Stardom's business (building material packages for Australian housing)
KEYWORDS = [
    "steel framing", "light gauge steel", "lgs", "steel frame",
    "window", "windows", "door", "doors", "window and door",
    "kitchen", "bathroom", "vanity", "flooring", "floor finish",
    "modular", "prefabricated", "prefab", "building material",
    "housing package", "building system", "envelope", "cladding",
    "joinery", "benchtop", "plumbing fixture", "structural steel",
    "aluminium window", "aluminum window", "sliding door",
]

UNSPSC_PREFIXES = [
    "30",  # Structures and Building and Construction Components
    "72",  # Building and Facility Construction and Maintenance Services
    "3010", "3011", "3012", "3015", "3016", "3017",  # more specific materials
]

def fetch_json(url: str) -> Dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Stardom-AusTender-Monitor/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)

def fetch_rss(url: str) -> List[Dict]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Stardom-AusTender-Monitor/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            content = resp.read()
        root = ET.fromstring(content)
        items = []
        for item in root.findall(".//item"):
            title = item.findtext("title") or ""
            desc = item.findtext("description") or ""
            link = item.findtext("link") or ""
            pub = item.findtext("pubDate") or ""
            items.append({
                "type": "ATM",
                "title": title,
                "description": desc,
                "url": link,
                "date": pub,
                "source": "RSS"
            })
        return items
    except Exception as e:
        print(f"RSS fetch failed (may be offline): {e}")
        return []

def is_relevant(text: str, unspsc: str = "") -> bool:
    text_lower = text.lower()
    if any(kw in text_lower for kw in KEYWORDS):
        return True
    if unspsc and any(unspsc.startswith(p) for p in UNSPSC_PREFIXES):
        return True
    return False

def fetch_recent_contracts(days: int = 7) -> List[Dict]:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    start_str = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    end_str = end.strftime("%Y-%m-%dT%H:%M:%SZ")
    url = f"https://api.tenders.gov.au/ocds/findByDates/contractPublished/{start_str}/{end_str}"
    try:
        data = fetch_json(url)
        results = []
        for rel in data.get("releases", []):
            for contract in rel.get("contracts", []):
                title = contract.get("title", "")
                desc = contract.get("description", "")
                full_text = f"{title} {desc}"
                items = contract.get("items", [])
                unspsc = items[0].get("classification", {}).get("id", "") if items else ""
                if is_relevant(full_text, unspsc):
                    buyer = next((p["name"] for p in rel.get("parties", []) if "procuringEntity" in p.get("roles", [])), "Unknown")
                    supplier = next((p["name"] for p in rel.get("parties", []) if "supplier" in p.get("roles", [])), "Unknown")
                    value = contract.get("value", {})
                    results.append({
                        "type": "Contract Notice",
                        "title": title or desc[:80],
                        "description": desc,
                        "agency": buyer,
                        "supplier": supplier,
                        "value": f"{value.get('currency', 'AUD')} {value.get('amount', 'N/A')}",
                        "period": f"{contract.get('period', {}).get('startDate', '')[:10]} to {contract.get('period', {}).get('endDate', '')[:10]}",
                        "unspsc": unspsc,
                        "cn_id": contract.get("id", ""),
                        "url": f"https://www.tenders.gov.au/Cn/Show/{contract.get('id', '')}",
                        "date": rel.get("date", "")[:10],
                        "source": "OCDS API"
                    })
        return results
    except Exception as e:
        print(f"Contracts fetch failed: {e}")
        return []

def main():
    print("Fetching AusTender data for Stardom-related building materials...")
    contracts = fetch_recent_contracts(days=7)
    atms = fetch_rss("https://www.tenders.gov.au/public_data/rss/rss.xml")
    relevant_atms = [a for a in atms if is_relevant(f"{a['title']} {a['description']}")]

    all_relevant = contracts + relevant_atms

    today = datetime.now().strftime("%Y-%m-%d")
    report_path = f"reports/{today}.md"
    os.makedirs("reports", exist_ok=True)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# AusTender Update for Stardom Building Materials — {today}\n\n")
        f.write(f"Generated: {datetime.now().isoformat()}\n\n")
        f.write(f"**Relevant items found:** {len(all_relevant)}\n\n")
        f.write("Focus: steel framing, windows & doors, kitchens, bathrooms, flooring, modular/prefab housing, building material packages.\n\n")

        if not all_relevant:
            f.write("No new relevant tenders or contracts found in the last 7 days.\n")
            f.write("\n_Note: AusTender may be under planned shutdown (until ~3 Jan 2027). RSS for open ATMs returns when the site is back online._\n")
        else:
            for i, item in enumerate(all_relevant, 1):
                f.write(f"## {i}. [{item['type']}] {item['title']}\n\n")
                f.write(f"- **Agency:** {item.get('agency', 'N/A')}\n")
                if item.get("supplier"):
                    f.write(f"- **Supplier:** {item['supplier']}\n")
                if item.get("value"):
                    f.write(f"- **Value:** {item['value']}\n")
                if item.get("period"):
                    f.write(f"- **Period:** {item['period']}\n")
                if item.get("unspsc"):
                    f.write(f"- **UNSPSC:** {item['unspsc']}\n")
                f.write(f"- **Date:** {item.get('date', 'N/A')}\n")
                f.write(f"- **Link:** {item.get('url', 'N/A')}\n")
                if item.get("description"):
                    f.write(f"\n{item['description'][:500]}{'...' if len(item.get('description','')) > 500 else ''}\n")
                f.write("\n---\n\n")

    print(f"Report written to {report_path}")
    print(f"Found {len(all_relevant)} relevant items.")

    # Also write a latest.md symlink-style copy for easy access
    with open("reports/latest.md", "w", encoding="utf-8") as f:
        with open(report_path, "r", encoding="utf-8") as src:
            f.write(src.read())

if __name__ == "__main__":
    main()
