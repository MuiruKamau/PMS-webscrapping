"""
Spider for Buildium (buildium.com).

Buildium is an SMB-focused PMS owned by RealPage, targeting
property managers with portfolios of up to a few thousand units.
"""

import scrapy

from pms_scraper.spiders.base import BasePMSSpider


class BuildiumSpider(BasePMSSpider):
    name = "buildium"
    pms_name = "Buildium"
    vendor = "Buildium (RealPage)"
    allowed_domains = ["buildium.com"]
    start_urls = [
        "https://www.buildium.com/features/",
        "https://www.buildium.com/features/accounting/",
        "https://www.buildium.com/features/leasing/",
        "https://www.buildium.com/features/maintenance/",
        "https://www.buildium.com/features/communications/",
        "https://www.buildium.com/features/reporting/",
        "https://www.buildium.com/integrations/",
    ]

    def parse(self, response):
        yield from self.parse_product_page(response)

        for href in response.css("a::attr(href)").getall():
            url = response.urljoin(href)
            if not self.should_follow_link(url):
                continue
            if any(p in url.lower() for p in ["/features/", "/integrations/"]):
                if url not in self.visited_urls:
                    yield scrapy.Request(url, callback=self.parse)
