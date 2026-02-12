"""
Spider for Entrata (entrata.com).

Entrata is a large multifamily-focused PMS with a broad product suite
covering leasing, accounting, maintenance, and resident services.
"""

import scrapy

from pms_scraper.spiders.base import BasePMSSpider


class EntrataSpider(BasePMSSpider):
    name = "entrata"
    pms_name = "Entrata"
    vendor = "Entrata Inc."
    allowed_domains = ["entrata.com"]
    start_urls = [
        "https://www.entrata.com/products",
        "https://www.entrata.com/products/accounting",
        "https://www.entrata.com/products/leasing-and-rents",
        "https://www.entrata.com/products/maintenance",
        "https://www.entrata.com/products/resident-services",
        "https://www.entrata.com/solutions",
    ]

    def parse(self, response):
        yield from self.parse_product_page(response)

        for href in response.css("a::attr(href)").getall():
            url = response.urljoin(href)
            if not self.should_follow_link(url):
                continue
            if any(p in url.lower() for p in ["/products/", "/products", "/solutions/", "/solutions", "/platform/"]):
                if url not in self.visited_urls:
                    yield scrapy.Request(url, callback=self.parse)
