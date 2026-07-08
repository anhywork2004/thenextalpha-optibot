"""
main.py
───────
OptiBot: Scrape → Convert → Upload
"""

import logging
import os
import sys
from dotenv import load_dotenv

from scraper import fetch_articles
from converter import save_article, ARTICLES_DIR
from openai_sync import sync, STATE_FILE

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)


def main():
    load_dotenv()
    
    articles_dir = os.getenv("ARTICLES_DIR", ARTICLES_DIR)
    state_file = os.getenv("STATE_FILE", STATE_FILE)
    
    # ── Step 1: Scrape & Convert ────────────────────────────────────────
    logger.info("=" * 70)
    logger.info("STEP 1: Scraping OptiSigns Help Center")
    logger.info("=" * 70)
    
    saved_count = 0
    for article in fetch_articles(limit=30):  # ≥30 articles as per spec
        save_article(article, articles_dir)
        saved_count += 1
    
    logger.info(f"Saved {saved_count} articles to '{articles_dir}/'")
    
    if saved_count == 0:
        logger.error("No articles scraped. Aborting.")
        sys.exit(1)
    
    # ── Step 2: Upload to OpenAI ────────────────────────────────────────
    logger.info("=" * 70)
    logger.info("STEP 2: Uploading to OpenAI Files API")
    logger.info("=" * 70)
    
    try:
        result = sync(articles_dir=articles_dir, state_file=state_file)
    except EnvironmentError as e:
        logger.error(f"{e}")
        sys.exit(1)
    
    # ── Step 3: Summary ─────────────────────────────────────────────────
    logger.info("=" * 70)
    logger.info("STEP 3: Summary")
    logger.info("=" * 70)
    logger.info(f"Articles scraped: {saved_count}")
    logger.info(
        f"Sync result — Added: {result.added} | Updated: {result.updated} | "
        f"Skipped: {result.skipped} | Errors: {len(result.errors)}"
    )
    
    if result.errors:
        sys.exit(1)
    
    logger.info("✅ Success!")
    sys.exit(0)


if __name__ == "__main__":
    main()
