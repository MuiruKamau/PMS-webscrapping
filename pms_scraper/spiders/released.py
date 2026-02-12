"""
Spider for Re-Leased (re-leased.com).

Re-Leased is a cloud-based commercial property management platform
originally from New Zealand, strong in lease management and compliance.
"""

import scrapy

from pms_scraper.spiders.base import BasePMSSpider


class ReleasedSpider(BasePMSSpider):
    name = "released"
    pms_name = "Re-Leased"
    vendor = "Re-Leased Software"
    allowed_domains = ["re-leased.com"]
    start_urls = [
        "https://www.re-leased.com/features/",
        "https://www.re-leased.com/integrations/",
        "https://www.re-leased.com/features/lease-management/",
        "https://www.re-leased.com/features/financial-management/",
        "https://www.re-leased.com/features/maintenance-management/",
        "https://www.re-leased.com/features/reporting/",
    ]

    def parse(self, response):
        yield from self.parse_product_page(response)

        for href in response.css("a::attr(href)").getall():
            url = response.urljoin(href)
            if not self.should_follow_link(url):
                continue
            if any(p in url.lower() for p in ["/features/", "/integrations/", "/solutions/"]):
                if url not in self.visited_urls:
                    yield scrapy.Request(url, callback=self.parse)
