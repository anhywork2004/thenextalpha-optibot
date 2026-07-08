"""
openai_sync.py
──────────────
Upload articles to OpenAI Files API and manage vector store.
"""

import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from openai import OpenAI, RateLimitError

logger = logging.getLogger(__name__)

STATE_FILE = "state.json"

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


@dataclass
class SyncResult:
    """Result of sync operation."""
    added: int = 0
    updated: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)
    
    def log_summary(self) -> None:
        logger.info(
            "Sync complete — Added: %d | Updated: %d | Skipped: %d | Errors: %d",
            self.added, self.updated, self.skipped, len(self.errors),
        )
        for err in self.errors:
            logger.error("  Error: %s", err)


def _load_state(state_file: str) -> dict:
    """Load state from disk: {slug: {file_id, updated_at}}"""
    if os.path.exists(state_file):
        with open(state_file, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def _save_state(state: dict, state_file: str) -> None:
    """Save state to disk."""
    with open(state_file, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2)


def _upload_file(client: OpenAI, filepath: str, display_name: str) -> str:
    """Upload file to OpenAI Files API. Returns file_id."""
    try:
        with open(filepath, "rb") as fh:
            response = client.files.create(
                file=(display_name, fh, "text/plain"),
                purpose="assistants",
            )
        logger.debug(f"Uploaded: {display_name} → {response.id}")
        return response.id
    except RateLimitError:
        logger.warning("Rate limit hit, retrying...")
        time.sleep(5)
        return _upload_file(client, filepath, display_name)
    except Exception as e:
        logger.error(f"Upload failed for {display_name}: {e}")
        raise


def _delete_file(client: OpenAI, file_id: str) -> None:
    """Delete file from OpenAI."""
    try:
        client.files.delete(file_id)
        logger.debug(f"Deleted: {file_id}")
    except Exception as e:
        logger.warning(f"Could not delete {file_id}: {e}")


def sync(articles_dir: str = "articles", state_file: str = STATE_FILE) -> SyncResult:
    """
    Sync articles to OpenAI Files API with delta tracking.
    
    Delta strategy:
      - Not in state → ADD
      - Same timestamp → SKIP
      - Different timestamp → UPDATE (delete old, upload new)
      - Missing locally → DELETE
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY is not set.")
    
    client = OpenAI(api_key=api_key)
    state = _load_state(state_file)
    local_files = sorted(Path(articles_dir).glob("*.md"))
    local_slugs = set()
    result = SyncResult()
    
    for filepath in local_files:
        fname = filepath.name  # e.g., "slug_timestamp.md"
        parts = fname.rsplit("_", 1)
        slug = parts[0] if len(parts) == 2 else fname.replace(".md", "")
        timestamp = parts[1].replace(".md", "") if len(parts) == 2 else ""
        local_slugs.add(slug)
        
        existing = state.get(slug)
        
        # SKIP: unchanged file
        if existing and existing.get("updated_at") == timestamp:
            try:
                client.files.retrieve(existing["file_id"])
                logger.debug(f"SKIP: {fname}")
                result.skipped += 1
                continue
            except:
                logger.info(f"Re-uploading: {fname}")
                del state[slug]
                existing = None
        
        # UPDATE: same slug, new timestamp
        if existing:
            logger.info(f"UPDATE: {fname}")
            try:
                if old_file_id := existing.get("file_id"):
                    _delete_file(client, old_file_id)
                file_id = _upload_file(client, str(filepath), fname)
                state[slug] = {"file_id": file_id, "updated_at": timestamp}
                result.updated += 1
                time.sleep(1)  # Rate limit
            except Exception as e:
                result.errors.append(f"Update failed for {fname}: {e}")
        else:
            # ADD: new article
            logger.info(f"ADD: {fname}")
            try:
                file_id = _upload_file(client, str(filepath), fname)
                state[slug] = {"file_id": file_id, "updated_at": timestamp}
                result.added += 1
                time.sleep(1)  # Rate limit
            except Exception as e:
                result.errors.append(f"Upload failed for {fname}: {e}")
    
    # DELETE: orphaned articles
    orphaned = [s for s in state.keys() if s not in local_slugs]
    for slug in orphaned:
        logger.info(f"DELETE: {slug}")
        if file_id := state[slug].get("file_id"):
            _delete_file(client, file_id)
        del state[slug]
    
    _save_state(state, state_file)
    result.log_summary()
    return result


def ask_optibot(question: str, state_file: str = STATE_FILE) -> str:
    """
    Ask OptiBot a question using uploaded files.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY is not set.")
    
    client = OpenAI(api_key=api_key)
    state = _load_state(state_file)
    
    if not state:
        return "No files uploaded yet. Run main.py first."
    
    file_ids = [info["file_id"] for info in state.values() if "file_id" in info]
    if not file_ids:
        return "No files in OpenAI. Run main.py to upload."
    
    try:
        # Create assistant
        assistant = client.beta.assistants.create(
            name="OptiBot",
            model="gpt-4o",
            instructions=SYSTEM_PROMPT,
            tools=[{"type": "file_search"}],
        )
        
        # Create thread
        thread = client.beta.threads.create()
        
        # Add message with file attachments (limit 10)
        client.beta.threads.messages.create(
            thread_id=thread.id,
            role="user",
            content=question,
            attachments=[
                {"file_id": fid, "tools": [{"type": "file_search"}]}
                for fid in file_ids[:10]
            ],
        )
        
        # Run assistant
        run = client.beta.threads.runs.create(
            thread_id=thread.id,
            assistant_id=assistant.id,
        )
        
        # Wait for completion
        while run.status != "completed":
            if run.status == "failed":
                return f"Run failed: {run.last_error}"
            time.sleep(1)
            run = client.beta.threads.runs.retrieve(
                thread_id=thread.id,
                run_id=run.id,
            )
        
        # Get response
        messages = client.beta.threads.messages.list(thread_id=thread.id)
        for msg in messages.data:
            if msg.role == "assistant":
                for content in msg.content:
                    if hasattr(content, "text"):
                        return content.text
        
        # Cleanup
        client.beta.assistants.delete(assistant.id)
        
        return "No response from assistant."
    
    except Exception as e:
        logger.error(f"Error: {e}")
        return f"Error: {e}"
