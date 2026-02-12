"""
Custom Scrapy middlewares for resilience, politeness, and error handling.
"""

import logging
import random
import time

from scrapy import signals
from scrapy.downloadermiddlewares.retry import RetryMiddleware
from scrapy.utils.response import response_status_message

logger = logging.getLogger(__name__)


class RotatingUserAgentMiddleware:
    """Rotate User-Agent strings to reduce likelihood of being blocked."""

    USER_AGENTS = [
        # Chrome on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        # Chrome on Mac
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        # Firefox on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        # Firefox on Mac
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
        # Edge on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    ]

    def process_request(self, request, spider):
        request.headers["User-Agent"] = random.choice(self.USER_AGENTS)


class PoliteRetryMiddleware(RetryMiddleware):
    """
    Extends default retry with exponential backoff and logging.
    Respects the site by waiting longer between retries.
    """

    def _retry(self, request, reason, spider):
        retry_times = request.meta.get("retry_times", 0)
        # Exponential backoff: 5s, 15s, 45s
        wait = min(5 * (3 ** retry_times), 120)
        logger.warning(
            f"Retry #{retry_times + 1} for {request.url} "
            f"(reason: {reason}), waiting {wait}s"
        )
        time.sleep(wait)
        return super()._retry(request, reason, spider)


class RobotsTxtComplianceMiddleware:
    """Log when robots.txt blocks a request (Scrapy handles this natively,
    but this adds visibility)."""

    @classmethod
    def from_crawler(cls, crawler):
        middleware = cls()
        crawler.signals.connect(middleware.spider_opened, signal=signals.spider_opened)
        return middleware

    def spider_opened(self, spider):
        logger.info(f"RobotsTxt compliance active for {spider.name}")

    def process_response(self, request, response, spider):
        if response.status == 403:
            logger.warning(
                f"403 Forbidden for {request.url} - may be blocked by robots.txt or WAF"
            )
        return response


class ErrorTrackingMiddleware:
    """Track and log HTTP errors for monitoring scrape health."""

    def __init__(self):
        self.error_counts = {}

    @classmethod
    def from_crawler(cls, crawler):
        middleware = cls()
        crawler.signals.connect(middleware.spider_closed, signal=signals.spider_closed)
        return middleware

    def process_response(self, request, response, spider):
        if response.status >= 400:
            key = f"{response.status}"
            self.error_counts[key] = self.error_counts.get(key, 0) + 1
            logger.warning(
                f"HTTP {response.status} for {request.url}: "
                f"{response_status_message(response.status)}"
            )
        return response

    def spider_closed(self, spider):
        if self.error_counts:
            logger.info(
                f"Error summary for {spider.name}: {self.error_counts}"
            )
