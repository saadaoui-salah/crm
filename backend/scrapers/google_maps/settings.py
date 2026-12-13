"""Minimal Scrapy settings for running the Google Maps spider standalone.

The original project relied on proxy and curl_cffi middlewares; the spider
itself only needs plain HTTP requests, so those are intentionally dropped.
"""

from .spider import BROWSER_UA

BOT_NAME = "leadora_google_maps"

ROBOTSTXT_OBEY = False
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"

USER_AGENT = BROWSER_UA
DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

DOWNLOAD_DELAY = 0.2
CONCURRENT_REQUESTS = 4
DOWNLOAD_TIMEOUT = 30
DOWNLOAD_MAXSIZE = 100 * 1024 * 1024

RETRY_TIMES = 3
RETRY_HTTP_CODES = [418, 429, 500, 502, 503, 504]

COOKIES_ENABLED = True
HTTPCACHE_ENABLED = False
TELNETCONSOLE_ENABLED = False
LOG_LEVEL = "INFO"

ITEM_PIPELINES = {
    "scrapers.google_maps.pipelines.JsonLinesPipeline": 300,
}
