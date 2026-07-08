"""
converter.py
────────────
Convert HTML articles to clean Markdown and save to disk.
"""

import os
import logging
import re
from pathlib import Path
from datetime import datetime
import html2text

logger = logging.getLogger(__name__)

ARTICLES_DIR = "articles"


def slugify(title: str) -> str:
    """Convert title to slug."""
    slug = re.sub(r'[^\w\s-]', '', title.lower())
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug.strip('-')


def save_article(article: dict, articles_dir: str = ARTICLES_DIR) -> str:
    """
    Convert article HTML to Markdown and save to disk.
    
    Returns:
        str: saved filename
    """
    os.makedirs(articles_dir, exist_ok=True)
    
    title = article.get("title", "Untitled")
    html_body = article.get("body", "")
    url = article.get("html_url", "")
    updated_at = article.get("updated_at", "")
    
    # Generate slug from title
    slug = slugify(title)
    
    # Parse timestamp: "2025-09-04T15-39-32Z" → use as-is or extract date
    timestamp = updated_at.replace(":", "-") if updated_at else datetime.utcnow().isoformat()
    timestamp = timestamp.replace(".", "-").split("+")[0]  # Remove timezone info
    
    filename = f"{slug}_{timestamp}.md"
    filepath = os.path.join(articles_dir, filename)
    
    # Convert HTML to Markdown
    h = html2text.HTML2Text()
    h.ignore_links = False
    h.ignore_images = False
    h.body_width = 0  # No wrapping
    
    markdown_content = h.handle(html_body)
    
    # Add metadata header
    header = f"""# {title}

**Source:** [{url}]({url})
**Updated:** {updated_at}

---

"""
    
    full_content = header + markdown_content
    
    # Save to file
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(full_content)
        logger.debug(f"Saved: {filename}")
        return filename
    except Exception as e:
        logger.error(f"Error saving {filename}: {e}")
        raise
