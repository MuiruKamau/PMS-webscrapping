"""
Spider for AppFolio (appfolio.com).

AppFolio targets small-to-mid-size property management companies
with a cloud-based platform. Strong SMB feature set.
"""

import scrapy

from pms_scraper.spiders.base import BasePMSSpider


class AppFolioSpider(BasePMSSpider):
    name = "appfolio"
    pms_name = "AppFolio Property Manager"
    vendor = "AppFolio Inc."
    allowed_domains = ["appfolio.com"]
    start_urls = [
        "https://www.appfolio.com/property-management",
        "https://www.appfolio.com/property-management/features",
        "https://www.appfolio.com/property-management/features/accounting",
        "https://www.appfolio.com/property-management/features/maintenance",
        "https://www.appfolio.com/property-management/features/leasing",
        "https://www.appfolio.com/property-management/features/communication",
    ]

    def parse(self, response):
        yield from self.parse_product_page(response)

        for href in response.css("a::attr(href)").getall():
            url = response.urljoin(href)
            if not self.should_follow_link(url):
                continue
            if any(p in url.lower() for p in ["/property-management/features", "/property-management/solutions"]):
                if url not in self.visited_urls:
                    yield scrapy.Request(url, callback=self.parse)
