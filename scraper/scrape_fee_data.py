#!/usr/bin/env python3
"""
Fee Data Scraper for Groww
Scrapes fee information from official Groww URLs and stores it for use in n8n workflows.
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
from typing import Dict, List, Any
import re

# Define all source URLs for scraping
LINKS = {
    "brokerage": [
        "https://groww.in/pricing/stocks",
        "https://groww.in/pricing/futures-and-options",
        "https://groww.in/pricing/mutual-funds",
        "https://groww.in/help/stocks,-f&o,-ipo-&-mtf/sx-demat-account/how-much-does-groww-charge-for-stocks-1",
        "https://groww.in/help/stocks,-f&o,-ipo-&-mtf/sx-margin/what-are-dp-charges-depository-participant-charges-1"
    ],
    "sip": [
        "https://groww.in/help/mutual-funds/mf-sip/how-to-cancel-my-sip",
        "https://groww.in/blog/how-to-cancel-a-mutual-fund-sip",
        "https://www.news18.com/business/savings-and-investments/cancel-sip-groww-zerodha-coin-amc-online-systematic-investment-plan-9182691.html"
    ]
}

def scrape_url(url: str, scenario: str) -> Dict[str, Any]:
    """Scrape a single URL and extract fee-related content."""
    print(f"Scraping: {url}")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        html_content = response.text
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Extract text content
        text_content = soup.get_text()
        # Clean up whitespace
        text_content = re.sub(r'\s+', ' ', text_content).strip()
        
        # Extract fee-related information using keyword matching
        fee_keywords = [
            'brokerage', 'charge', 'fee', '₹', 'Rs.', 'percent', '%',
            'STT', 'DP', 'depository', 'stamp duty', 'transaction',
            'cancellation', 'SIP', 'mandate', 'exit load', 'lock-in'
        ]
        
        # Find relevant sections
        relevant_sections = []
        sentences = re.split(r'[.!?]+', text_content)
        
        for sentence in sentences:
            lower_sentence = sentence.lower()
            if any(keyword.lower() in lower_sentence for keyword in fee_keywords):
                relevant_sections.append(sentence.strip())
        
        # Extract structured fee data
        extracted_fees = []
        
        # Pattern matching for common fee formats
        patterns = [
            r'(?:₹|Rs\.?)\s*([0-9,]+)',
            r'([0-9.]+)%',
            r'₹\s*([0-9,]+)\s*or\s*([0-9.]+)%'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text_content, re.IGNORECASE)
            for match in matches:
                extracted_fees.append(match.group(0))
        
        # Store extracted content (limit size)
        extracted_content = ' '.join(relevant_sections)[:5000]
        
        return {
            "url": url,
            "scenario": scenario,
            "rawContent": html_content[:10000],  # Store first 10k chars
            "extractedContent": extracted_content,
            "extractedFees": list(set(extracted_fees)),  # Remove duplicates
            "scrapedAt": datetime.utcnow().isoformat() + "Z",
            "textLength": len(text_content),
            "statusCode": response.status_code,
            "isValid": True
        }
        
    except requests.exceptions.RequestException as e:
        print(f"Error scraping {url}: {e}")
        return {
            "url": url,
            "scenario": scenario,
            "rawContent": "",
            "extractedContent": "",
            "extractedFees": [],
            "scrapedAt": datetime.utcnow().isoformat() + "Z",
            "textLength": 0,
            "statusCode": 0,
            "isValid": False,
            "error": str(e)
        }

def scrape_all_urls() -> Dict[str, Any]:
    """Scrape all URLs and organize by scenario."""
    aggregated_data = {
        "metadata": {
            "lastUpdated": datetime.utcnow().isoformat() + "Z",
            "version": "1.0",
            "scrapingStatus": "in-progress",
            "totalUrls": 0,
            "validUrls": 0,
            "invalidUrls": 0
        },
        "brokerage": {},
        "sip": {}
    }
    
    # Flatten all URLs with their scenario type
    all_urls = []
    for scenario, urls in LINKS.items():
        for url in urls:
            all_urls.append({"url": url, "scenario": scenario})
    
    aggregated_data["metadata"]["totalUrls"] = len(all_urls)
    
    # Scrape each URL
    for item in all_urls:
        url = item["url"]
        scenario = item["scenario"]
        
        scraped_data = scrape_url(url, scenario)
        
        # Store in appropriate scenario bucket
        if scenario == "brokerage":
            aggregated_data["brokerage"][url] = scraped_data
        elif scenario == "sip":
            aggregated_data["sip"][url] = scraped_data
        
        # Update counters
        if scraped_data["isValid"]:
            aggregated_data["metadata"]["validUrls"] += 1
        else:
            aggregated_data["metadata"]["invalidUrls"] += 1
        
        # Be nice to the server - add delay between requests
        time.sleep(1)
    
    aggregated_data["metadata"]["scrapingStatus"] = "success"
    
    return aggregated_data

def save_data(data: Dict[str, Any], filename: str = "fee-data.json"):
    """Save scraped data to JSON file."""
    filepath = f"data/{filename}"
    import os
    os.makedirs("data", exist_ok=True)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\nData saved to {filepath}")
    print(f"Total URLs: {data['metadata']['totalUrls']}")
    print(f"Valid URLs: {data['metadata']['validUrls']}")
    print(f"Invalid URLs: {data['metadata']['invalidUrls']}")

def main():
    """Main execution function."""
    print("=" * 60)
    print("Groww Fee Data Scraper")
    print("=" * 60)
    print(f"Starting scrape at {datetime.utcnow().isoformat()}")
    print()
    
    # Scrape all URLs
    data = scrape_all_urls()
    
    # Save to file
    save_data(data)
    
    print("\nScraping completed successfully!")
    print("=" * 60)

if __name__ == "__main__":
    main()

