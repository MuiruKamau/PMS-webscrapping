"""
Spider for MRI Software (mrisoftware.com).

MRI is an enterprise-focused PMS vendor with a broad product suite
covering residential, commercial, and investment management.
"""

import scrapy

from pms_scraper.spiders.base import BasePMSSpider


class MRISpider(BasePMSSpider):
    name = "mri"
    pms_name = "MRI Software"
    vendor = "MRI Software"
    allowed_domains = ["mrisoftware.com"]
    start_urls = [
        "https://www.mrisoftware.com/solutions/",
        "https://www.mrisoftware.com/products/",
        "https://www.mrisoftware.com/solutions/residential/",
        "https://www.mrisoftware.com/solutions/commercial/",
        "https://www.mrisoftware.com/solutions/corporate-occupier/",
    ]

    def parse(self, response):
        yield from self.parse_product_page(response)

        for href in response.css("a::attr(href)").getall():
            url = response.urljoin(href)
            if not self.should_follow_link(url):
                continue
            if any(p in url.lower() for p in ["/solutions/", "/products/", "/capabilities/"]):
                if url not in self.visited_urls:
                    yield scrapy.Request(url, callback=self.parse)
