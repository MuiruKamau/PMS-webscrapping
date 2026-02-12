"""
Item pipelines for processing, deduplicating, and exporting scraped PMS data.
"""

import hashlib
import json
import os
from datetime import datetime, timezone

from itemadapter import ItemAdapter


class DeduplicationPipeline:
    """Drop duplicate items based on a composite key of item type + pms + name/url."""

    def __init__(self):
        self.seen = set()

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        item_type = type(item).__name__

        # Build a dedup key based on item type
        if "module_name" in adapter:
            key = f"{item_type}:{adapter.get('pms_name')}:{adapter.get('module_name')}:{adapter.get('url')}"
        elif "entity_name" in adapter:
            key = f"{item_type}:{adapter.get('pms_name')}:{adapter.get('entity_name')}:{adapter.get('url')}"
        elif "integration_name" in adapter:
            key = f"{item_type}:{adapter.get('pms_name')}:{adapter.get('integration_name')}"
        elif "role_name" in adapter:
            key = f"{item_type}:{adapter.get('pms_name')}:{adapter.get('role_name')}:{adapter.get('url')}"
        elif "feature_name" in adapter:
            key = f"{item_type}:{adapter.get('pms_name')}:{adapter.get('feature_name')}:{adapter.get('category')}"
        elif "workflow_name" in adapter:
            key = f"{item_type}:{adapter.get('pms_name')}:{adapter.get('workflow_name')}:{adapter.get('url')}"
        else:
            key = f"{item_type}:{adapter.get('pms_name')}:{adapter.get('url')}"

        fingerprint = hashlib.md5(key.encode()).hexdigest()
        if fingerprint in self.seen:
            spider.logger.debug(f"Duplicate dropped: {key}")
            from scrapy.exceptions import DropItem
            raise DropItem(f"Duplicate: {key}")
        self.seen.add(fingerprint)
        return item


class CleanupPipeline:
    """Normalize and clean extracted data."""

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        # Strip all string fields
        for key, value in adapter.items():
            if isinstance(value, str):
                adapter[key] = value.strip()
            elif isinstance(value, list):
                adapter[key] = [
                    v.strip() if isinstance(v, str) else v
                    for v in value
                    if v  # remove empty entries
                ]

        # Ensure scraped_at is set
        if not adapter.get("scraped_at"):
            adapter["scraped_at"] = datetime.now(timezone.utc).isoformat()

        return item


class JSONExportPipeline:
    """
    Export items to per-PMS JSON files, grouped by item type.

    Output structure:
        output/{spider_name}_{item_type}.jsonl

    Also produces a combined summary file per spider.
    """

    def __init__(self):
        self.files = {}
        self.item_counts = {}
        self.output_dir = "output"

    def open_spider(self, spider):
        os.makedirs(self.output_dir, exist_ok=True)
        self.item_counts[spider.name] = {}

    def process_item(self, item, spider):
        item_type = type(item).__name__
        file_key = f"{spider.name}_{item_type}"

        if file_key not in self.files:
            path = os.path.join(self.output_dir, f"{file_key}.jsonl")
            self.files[file_key] = open(path, "w", encoding="utf-8")

        adapter = ItemAdapter(item)
        line = json.dumps(adapter.asdict(), ensure_ascii=False)
        self.files[file_key].write(line + "\n")

        # Track counts
        counts = self.item_counts.setdefault(spider.name, {})
        counts[item_type] = counts.get(item_type, 0) + 1

        return item

    def close_spider(self, spider):
        # Close all open files for this spider
        for key, f in list(self.files.items()):
            if key.startswith(spider.name):
                f.close()

        # Write summary
        counts = self.item_counts.get(spider.name, {})
        summary = {
            "spider": spider.name,
            "pms_name": getattr(spider, "pms_name", spider.name),
            "vendor": getattr(spider, "vendor", ""),
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "item_counts": counts,
            "total_items": sum(counts.values()),
        }
        summary_path = os.path.join(self.output_dir, f"{spider.name}_summary.json")
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

        spider.logger.info(
            f"Export complete for {spider.name}: {sum(counts.values())} items "
            f"across {len(counts)} types"
        )
