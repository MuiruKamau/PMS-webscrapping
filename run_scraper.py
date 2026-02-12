"""
Runner script for the PMS web scraper.

Usage (from Anaconda Prompt on Windows or any terminal):
    python run_scraper.py                    # Run all spiders
    python run_scraper.py --spider yardi     # Run a single spider
    python run_scraper.py --list             # List available spiders
    python run_scraper.py --spider yardi --loglevel DEBUG

Designed to run from the project root directory.
"""

import argparse
import json
import os
import sys

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings


SPIDERS = {
    "yardi": "pms_scraper.spiders.yardi.YardiSpider",
    "mri": "pms_scraper.spiders.mri.MRISpider",
    "appfolio": "pms_scraper.spiders.appfolio.AppFolioSpider",
    "buildium": "pms_scraper.spiders.buildium.BuildiumSpider",
    "released": "pms_scraper.spiders.released.ReleasedSpider",
    "entrata": "pms_scraper.spiders.entrata.EntrataSpider",
}


def import_spider_class(dotted_path):
    """Import a spider class from its dotted module path."""
    module_path, class_name = dotted_path.rsplit(".", 1)
    import importlib
    module = importlib.import_module(module_path)
    return getattr(module, class_name)


def print_summary():
    """Print a summary of all scraped data."""
    output_dir = "output"
    if not os.path.exists(output_dir):
        print("No output directory found. Run a scrape first.")
        return

    print("\n" + "=" * 60)
    print("  PMS Scraping Summary")
    print("=" * 60)

    for fname in sorted(os.listdir(output_dir)):
        if fname.endswith("_summary.json"):
            path = os.path.join(output_dir, fname)
            with open(path, encoding="utf-8") as f:
                summary = json.load(f)
            print(f"\n  {summary['pms_name']} ({summary['vendor']})")
            print(f"  Total items: {summary['total_items']}")
            for item_type, count in summary.get("item_counts", {}).items():
                print(f"    - {item_type}: {count}")

    print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="PMS Web Scraper - Extract product info from PMS vendor websites"
    )
    parser.add_argument(
        "--spider",
        choices=list(SPIDERS.keys()),
        help="Run a specific spider (default: run all)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available spiders and exit",
    )
    parser.add_argument(
        "--loglevel",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Set log level (default: INFO)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable HTTP cache (refetch all pages)",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print summary of previously scraped data and exit",
    )

    args = parser.parse_args()

    if args.list:
        print("Available spiders:")
        for name, path in SPIDERS.items():
            spider_cls = import_spider_class(path)
            print(f"  {name:12s} - {spider_cls.pms_name} ({spider_cls.vendor})")
        return

    if args.summary:
        print_summary()
        return

    # Load Scrapy settings
    settings = get_project_settings()
    settings.set("LOG_LEVEL", args.loglevel)

    if args.no_cache:
        settings.set("HTTPCACHE_ENABLED", False)

    process = CrawlerProcess(settings)

    if args.spider:
        spider_cls = import_spider_class(SPIDERS[args.spider])
        process.crawl(spider_cls)
        print(f"Running spider: {args.spider} ({spider_cls.pms_name})")
    else:
        for name, path in SPIDERS.items():
            spider_cls = import_spider_class(path)
            process.crawl(spider_cls)
        print(f"Running all {len(SPIDERS)} spiders...")

    process.start()

    # Print summary after completion
    print_summary()


if __name__ == "__main__":
    main()
