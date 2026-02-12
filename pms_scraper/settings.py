"""
Scrapy settings for pms_scraper project.

Configured for polite, resilient scraping of public PMS marketing sites.
Designed to run on Windows with Anaconda.
"""

BOT_NAME = "pms_scraper"
SPIDER_MODULES = ["pms_scraper.spiders"]
NEWSPIDER_MODULE = "pms_scraper.spiders"

# --- Politeness & Rate Limiting ---
# Obey robots.txt (critical for ethical scraping)
ROBOTSTXT_OBEY = True

# Download delay between requests to the same domain (seconds)
DOWNLOAD_DELAY = 3

# Randomize delay between 0.5x and 1.5x of DOWNLOAD_DELAY
RANDOMIZE_DOWNLOAD_DELAY = True

# Max concurrent requests globally
CONCURRENT_REQUESTS = 8

# Max concurrent requests per domain (keep low for politeness)
CONCURRENT_REQUESTS_PER_DOMAIN = 2

# Max concurrent requests per IP
CONCURRENT_REQUESTS_PER_IP = 2

# --- Depth & Scope ---
# Limit crawl depth to avoid going too deep into sites
DEPTH_LIMIT = 4

# Prioritize breadth-first to get overview pages before deep-dives
DEPTH_PRIORITY = 1
SCHEDULER_DISK_QUEUE = "scrapy.squeues.PickleFifoDiskQueue"
SCHEDULER_MEMORY_QUEUE = "scrapy.squeues.FifoMemoryQueue"

# --- Timeouts & Resilience ---
DOWNLOAD_TIMEOUT = 30

# Retry configuration
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# --- User-Agent ---
USER_AGENT = (
    "PMSResearchBot/1.0 (+https://github.com/MuiruKamau/PMS-webscrapping; "
    "research purposes only)"
)

# --- Middlewares ---
DOWNLOADER_MIDDLEWARES = {
    # Disable default UA middleware in favor of our rotating one
    "scrapy.downloadermiddlewares.useragent.UserAgentMiddleware": None,
    "pms_scraper.middlewares.RotatingUserAgentMiddleware": 400,
    # Replace default retry with polite exponential backoff
    "scrapy.downloadermiddlewares.retry.RetryMiddleware": None,
    "pms_scraper.middlewares.PoliteRetryMiddleware": 500,
    # Error tracking
    "pms_scraper.middlewares.ErrorTrackingMiddleware": 510,
    # Robots.txt compliance logging
    "pms_scraper.middlewares.RobotsTxtComplianceMiddleware": 520,
}

# --- Pipelines ---
ITEM_PIPELINES = {
    "pms_scraper.pipelines.CleanupPipeline": 100,
    "pms_scraper.pipelines.DeduplicationPipeline": 200,
    "pms_scraper.pipelines.JSONExportPipeline": 300,
}

# --- Caching (useful during development to avoid re-fetching) ---
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 86400  # 24 hours
HTTPCACHE_DIR = ".scrapy/httpcache"
HTTPCACHE_STORAGE = "scrapy.extensions.httpcache.FilesystemCacheStorage"
HTTPCACHE_POLICY = "scrapy.extensions.httpcache.DummyPolicy"

# --- Logging ---
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s [%(name)s] %(levelname)s: %(message)s"

# --- AutoThrottle (adaptive rate limiting) ---
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 3
AUTOTHROTTLE_MAX_DELAY = 30
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
AUTOTHROTTLE_DEBUG = False

# --- Feeds (additional built-in export) ---
# The JSONExportPipeline handles per-type exports, but we also export
# a combined feed as a backup.
FEEDS = {
    "output/%(name)s_all.jsonl": {
        "format": "jsonlines",
        "encoding": "utf-8",
        "overwrite": True,
    },
}

# --- DNS Cache ---
DNSCACHE_ENABLED = True
DNSCACHE_SIZE = 10000

# --- Request fingerprinting ---
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"
