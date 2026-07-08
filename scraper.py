"""
scraper.py
──────────
Fetch articles from support.optisigns.com via Zendesk API.
"""

import logging
import requests
from typing import Generator, Dict

logger = logging.getLogger(__name__)

ZENDESK_URL = "https://support.optisigns.com"
API_ENDPOINT = f"{ZENDESK_URL}/api/v2/help_center/articles.json"


def fetch_articles(limit: int = 30) -> Generator[Dict, None, None]:
    """
    Fetch articles from OptiSigns Help Center (Zendesk).
    
    Yields:
        dict: {title, body, html_url, updated_at}
    """
    count = 0
    page = 1
    
    while count < limit:
        try:
            logger.info(f"Fetching articles page {page}...")
            response = requests.get(
                API_ENDPOINT,
                params={"page": page, "per_page": 100},
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            articles = data.get("articles", [])
            
            if not articles:
                logger.info("Done fetching articles.")
                break
            
            for article in articles:
                if count >= limit:
                    break
                
                yield {
                    "title": article.get("title", ""),
                    "body": article.get("body", ""),
                    "html_url": article.get("html_url", ""),
                    "updated_at": article.get("updated_at", ""),
                    "id": article.get("id", ""),
                }
                count += 1
            
            page += 1
            
        except Exception as e:
            logger.error(f"Error fetching page {page}: {e}")
            break
