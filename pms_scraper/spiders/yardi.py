"""
Spider for Yardi Systems (yardi.com).

Yardi is one of the largest PMS vendors, offering Yardi Voyager (enterprise)
and Yardi Breeze (SMB). Targets product and solution pages only.
"""

import scrapy
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import Rule

from pms_scraper.spiders.base import BasePMSSpider


class YardiSpider(BasePMSSpider):
    name = "yardi"
    pms_name = "Yardi"
    vendor = "Yardi Systems"
    allowed_domains = ["yardi.com"]
    start_urls = [
        "https://www.yardi.com/products/",
        "https://www.yardi.com/products/yardi-voyager/",
        "https://www.yardi.com/products/yardi-breeze/",
        "https://www.yardi.com/products/yardi-breeze-premier/",
    ]

    # Yardi-specific selectors
    SELECTORS = {
        **BasePMSSpider.SELECTORS,
        "product_cards": ".product-card, .solution-card, [class*='product']",
        "feature_sections": ".feature-section, [class*='feature'], [class*='capability']",
    }

    # Paths we want to follow on yardi.com
    FOLLOW_PATTERNS = [
        r"/products/",
        r"/solutions/",
        r"/products/yardi-voyager",
        r"/products/yardi-breeze",
    ]

    def parse(self, response):
        """Entry parse: extract data and discover links."""
        yield from self.parse_product_page(response)

        # Follow links to deeper product/solution pages
        for href in response.css("a::attr(href)").getall():
            url = response.urljoin(href)
            if not self.should_follow_link(url):
                continue
            if any(pat in url.lower() for pat in ["/products/", "/solutions/"]):
                if url not in self.visited_urls:
                    yield scrapy.Request(url, callback=self.parse)

    def _extract_product_item(self, response):
        """Override to handle Yardi's specific page structure."""
        item = super()._extract_product_item(response)

        # Yardi often has product sub-brands in the URL
        url_lower = response.url.lower()
        if "voyager" in url_lower:
            item["pms_name"] = "Yardi Voyager"
        elif "breeze-premier" in url_lower:
            item["pms_name"] = "Yardi Breeze Premier"
        elif "breeze" in url_lower:
            item["pms_name"] = "Yardi Breeze"

        return item
