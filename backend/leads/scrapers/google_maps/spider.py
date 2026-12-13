"""Google Maps business listings spider (plain Scrapy HTTP, no browser).

Search page (20 listings per call):
    https://www.google.com/search?tbm=map&authuser=0&hl=en&gl=us&q=...&pb=...
Pagination is the observed ``!8i<offset>`` token inserted after ``!7i20`` in
the ``pb`` parameter.

Email and WhatsApp exist nowhere in the Google Maps payload; they are only
filled when a mailto:/wa.me link is present, or when ``enrich_contacts`` is on
and the business website exposes one. Missing values stay empty, never invented.

Arguments
---------
query             Search phrase (default: coffee shops).
location          Human-readable location, geocoded with Nominatim.
max_places        Max unique listings to emit (default 50; 0 = no cap).
max_pages         Max search pages of 20 (default 5).
download_images   Download the single cover image (default false).
enrich_contacts   Fetch business websites for email/WhatsApp/phone (default true).
image_dir         Image output directory.
lat, lng          Optional coordinates that bypass geocoding.
hl, gl            Google language/country (default en/us).
"""

import os
import re
from urllib.parse import quote, quote_plus, urlencode, urlparse

import scrapy
from scrapy import Request

from .extract import (
    as_bool,
    as_int,
    load_payload,
    parse_entry,
    pick_email,
    pick_phone,
    pick_whatsapp,
)
from .search_pb import SEARCH_PB_TEMPLATE

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"
)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_UA = "leadora-google-maps/1.0"
DEFAULT_CENTER = (39.8283, -98.5795)  # geographic centre of the contiguous US

CONTACT_HINTS = (
    "contact",
    "about",
    "impressum",
    "find-us",
    "findus",
    "locations",
    "support",
)
CONTACT_BLOCKLIST = (
    "privacy",
    "terms",
    "login",
    "cart",
    "checkout",
    "careers",
    "jobs",
    "faq",
    "blog",
    "news",
    "menu",
)
HTTP_ERRORS = [401, 403, 404, 410, 429, 500, 502, 503, 504]


class GoogleMapsSpider(scrapy.Spider):
    name = "google_maps"
    PAGE_SIZE = 20

    def __init__(
        self,
        query="coffee shops",
        location="Austin, TX",
        max_places=50,
        max_pages=5,
        download_images="false",
        enrich_contacts="true",
        hl="en",
        gl="us",
        lat=None,
        lng=None,
        image_dir="images/google_maps",
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.query = " ".join(str(query).split())
        if not self.query:
            raise ValueError("query must not be empty")
        self.location = " ".join(str(location).split()) if location else ""
        self.max_places = max(0, as_int(max_places, 50))
        self.max_pages = max(1, as_int(max_pages, 5))
        self.download_images = as_bool(download_images)
        self.enrich_contacts = as_bool(enrich_contacts)
        self.hl = str(hl or "en")
        self.gl = str(gl or "us")
        self.image_dir = os.path.abspath(
            os.path.expanduser(str(image_dir or "images/google_maps"))
        )

        self.center = None
        if lat is not None and lng is not None:
            try:
                self.center = (float(lat), float(lng))
            except (TypeError, ValueError):
                self.logger.warning(
                    "Invalid lat/lng (%r, %r); falling back to geocoding", lat, lng
                )

        self._seen = set()
        self._pending = {}
        self._pages_fetched = 0

        if self.download_images:
            os.makedirs(self.image_dir, exist_ok=True)

    # ------------------------------------------------------------------ setup
    async def start(self):
        """Scrapy 2.13+ entry point; start_requests is kept for older versions."""
        for request in self.start_requests():
            yield request

    def start_requests(self):
        if self.center is not None:
            yield self._search_request(0)
            return
        if self.location:
            yield Request(
                NOMINATIM_URL
                + "?"
                + urlencode({"q": self.location, "format": "json", "limit": 1}),
                callback=self.parse_geocode,
                errback=self.geocode_error,
                headers={
                    "User-Agent": NOMINATIM_UA,
                    "Accept": "application/json",
                    "Referer": "https://www.openstreetmap.org/",
                },
                meta={"download_timeout": 20, "max_retry_times": 2},
                dont_filter=True,
            )
            return
        self.logger.warning(
            "No location or lat/lng supplied; using default centre %s", DEFAULT_CENTER
        )
        self.center = DEFAULT_CENTER
        yield self._search_request(0)

    def parse_geocode(self, response):
        self.center = DEFAULT_CENTER
        if response.status == 200:
            try:
                data = response.json()
            except Exception:
                data = None
            if isinstance(data, list) and data:
                try:
                    self.center = (float(data[0]["lat"]), float(data[0]["lon"]))
                    self.logger.info(
                        "Geocoded %r -> %.6f, %.6f", self.location, *self.center
                    )
                except (KeyError, TypeError, ValueError):
                    self.logger.warning(
                        "Unexpected Nominatim response for %r", self.location
                    )
        if self.center == DEFAULT_CENTER:
            self.logger.warning(
                "Could not geocode %r; using default centre %s",
                self.location,
                DEFAULT_CENTER,
            )
        yield self._search_request(0)

    def geocode_error(self, failure):
        self.center = DEFAULT_CENTER
        self.logger.warning(
            "Geocoding failed for %r (%s); using default centre %s",
            self.location,
            failure.value,
            DEFAULT_CENTER,
        )
        yield self._search_request(0)

    # -------------------------------------------------------------- search URL
    def _effective_query(self):
        """Keep the location in the query so results stay local if geocoding fails."""
        query = self.query.replace("!", " ")
        location = self.location.replace("!", " ")
        if location and location.lower() not in query.lower():
            return f"{query} {location}"
        return query

    def _search_headers(self):
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.google.com/maps/",
        }

    def _search_request(self, offset):
        query = self._effective_query()
        lat, lng = self.center
        pb = SEARCH_PB_TEMPLATE.format(query=query, lng=lng, lat=lat)
        if offset:
            pb = pb.replace("!7i20", f"!7i20!8i{offset}", 1)

        url = (
            "https://www.google.com/search?tbm=map&authuser=0"
            f"&hl={quote_plus(self.hl)}&gl={quote_plus(self.gl)}"
            f"&q={quote_plus(query)}&pb={quote(pb, safe='!')}"
        )
        return Request(
            url,
            callback=self.parse,
            errback=self.parse_search_error,
            headers=self._search_headers(),
            meta={"offset": offset, "download_timeout": 30, "max_retry_times": 3},
            dont_filter=True,
        )

    def parse_search_error(self, failure):
        self.logger.error("Search request failed: %s", failure.value)

    # ------------------------------------------------------------------- parse
    def parse(self, response):
        offset = response.meta.get("offset", 0)
        self._pages_fetched += 1

        payload = load_payload(response.text)
        if payload is None:
            content_type = response.headers.get("Content-Type", b"").decode("latin-1")
            self.logger.warning(
                "Search offset=%s returned non-JSON (status=%s, type=%r, %d bytes)",
                offset,
                response.status,
                content_type,
                len(response.body),
            )
            return
        entries = (
            payload[64]
            if isinstance(payload, list)
            and len(payload) > 64
            and isinstance(payload[64], list)
            else []
        )
        self.logger.info("Search offset=%s returned %d entries", offset, len(entries))
        if not entries:
            self.logger.info("No entries at offset=%s; stopping pagination", offset)
            return

        new_count = 0
        for entry in entries:
            item = parse_entry(
                entry,
                hl=self.hl,
                gl=self.gl,
                query=self.query,
                location=self.location,
                download_images=self.download_images,
            )
            if item is None:
                continue
            key = (
                item.get("place_id")
                or item.get("feature_id")
                or f"{item.get('name')}|{item.get('address')}"
            )
            if key in self._seen:
                continue
            self._seen.add(key)
            new_count += 1
            yield from self._dispatch(item)

            if self.max_places and len(self._seen) >= self.max_places:
                self.logger.info("Reached max_places=%s; stopping", self.max_places)
                return

        self.logger.info(
            "Offset=%s new=%d total_unique=%d", offset, new_count, len(self._seen)
        )
        if new_count == 0:
            self.logger.info(
                "No new unique entries at offset=%s; stopping pagination", offset
            )
            return
        if self._pages_fetched >= self.max_pages:
            self.logger.info("Reached max_pages=%s; stopping pagination", self.max_pages)
            return
        yield self._search_request(offset + self.PAGE_SIZE)

    # ------------------------------------------------------- request dispatch
    def _dispatch(self, item):
        key = (
            item.get("place_id")
            or item.get("feature_id")
            or f"{item.get('name')}|{item.get('address')}"
        )
        tasks = set()
        requests = []

        if self.download_images and item.get("image_url"):
            tasks.add("image")
            requests.append(
                Request(
                    item["image_url"],
                    callback=self.parse_image,
                    errback=self.parse_image_error,
                    headers={
                        "User-Agent": BROWSER_UA,
                        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                        "Referer": "https://www.google.com/maps/",
                    },
                    meta={
                        "pending_key": key,
                        "task": "image",
                        "image_basename": self._image_basename(item),
                        "download_timeout": 30,
                        "download_maxsize": 15_000_000,
                        "max_retry_times": 2,
                    },
                    dont_filter=True,
                )
            )

        if self.enrich_contacts and item.get("website"):
            tasks.add("contacts")
            requests.append(
                Request(
                    item["website"],
                    callback=self.parse_website,
                    errback=self.parse_website_error,
                    headers=self._website_headers(),
                    meta={
                        "pending_key": key,
                        "task": "contacts",
                        "download_timeout": 15,
                        "download_maxsize": 5_000_000,
                        "max_retry_times": 0,
                        "handle_httpstatus_list": HTTP_ERRORS,
                    },
                    dont_filter=True,
                )
            )

        if not tasks:
            yield item
            return

        self._pending[key] = {"item": item, "remaining": tasks}
        for request in requests:
            yield request

    def _image_basename(self, item):
        key = item.get("place_id") or item.get("feature_id") or "listing"
        key = re.sub(r"[^A-Za-z0-9._-]+", "_", str(key)).strip("._-")[:80]
        name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(item.get("name") or "")).strip(
            "._-"
        )[:40]
        key = key or "listing"
        return f"{key}_{name}" if name else key

    def parse_image(self, response):
        key = response.meta.get("pending_key")
        if not key:
            return
        content_type = response.headers.get("Content-Type", b"").decode("latin-1").lower()
        if response.status != 200:
            yield from self._complete(key, "image", image_status=f"http_{response.status}")
            return
        if not content_type.startswith("image/"):
            yield from self._complete(key, "image", image_status="not_an_image")
            return
        if not response.body:
            yield from self._complete(key, "image", image_status="empty_body")
            return

        extension = ".jpg"
        if "png" in content_type:
            extension = ".png"
        elif "webp" in content_type:
            extension = ".webp"
        elif "gif" in content_type:
            extension = ".gif"
        elif "avif" in content_type:
            extension = ".avif"

        filename = response.meta["image_basename"] + extension
        path = os.path.join(self.image_dir, filename)
        try:
            os.makedirs(self.image_dir, exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(response.body)
        except OSError as exc:
            yield from self._complete(
                key, "image", image_status=f"write_failed:{type(exc).__name__}"
            )
            return

        relative = os.path.relpath(path, os.getcwd()).replace("\\", "/")
        yield from self._complete(
            key, "image", image_file=relative, image_status="downloaded"
        )

    def parse_image_error(self, failure):
        key = failure.request.meta.get("pending_key")
        if key:
            reason = str(failure.value)[:160].replace("\n", " ")
            yield from self._complete(key, "image", image_status=f"download_error:{reason}")

    @staticmethod
    def _website_headers():
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def parse_website(self, response):
        key = response.meta.get("pending_key")
        if not key:
            return
        state = self._pending.get(key)
        if not state:
            return
        item = state["item"]
        item.update(self._extract_contacts(response, item))

        # If the homepage did not expose an email or phone, try one same-site
        # contact/about page. Do not follow more than one level.
        if (not item.get("email") or not item.get("phone")) and not response.meta.get(
            "contact_followed"
        ):
            contact_url = self._find_contact_url(response)
            if contact_url:
                self.logger.debug("Following contact page %s", contact_url)
                yield Request(
                    contact_url,
                    callback=self.parse_website,
                    errback=self.parse_website_error,
                    headers=self._website_headers(),
                    meta={
                        "pending_key": key,
                        "task": "contacts",
                        "contact_followed": True,
                        "download_timeout": 15,
                        "download_maxsize": 5_000_000,
                        "max_retry_times": 0,
                        "handle_httpstatus_list": HTTP_ERRORS,
                    },
                    dont_filter=True,
                )
                return
        yield from self._complete(key, "contacts")

    def _extract_contacts(self, response, item):
        if response.status != 200:
            return {}
        content_type = response.headers.get("Content-Type", b"").decode("latin-1").lower()
        if content_type and not any(
            marker in content_type for marker in ("text", "html", "xml", "json")
        ):
            return {}
        text = response.text
        if len(text) > 5_000_000:
            text = text[:5_000_000]

        updates = {}
        if not item.get("email"):
            email = pick_email(text)
            if email:
                updates["email"] = email
                updates["email_source"] = "website"
        if not item.get("whatsapp"):
            whatsapp = pick_whatsapp(text)
            if whatsapp:
                updates["whatsapp"] = whatsapp
                updates["whatsapp_source"] = "website"
        if not item.get("phone"):
            phone, phone_e164 = pick_phone(text)
            if phone:
                updates["phone"] = phone
                updates["phone_source"] = "website"
                if phone_e164:
                    updates["phone_e164"] = phone_e164
        return updates

    @staticmethod
    def _find_contact_url(response):
        if response.status != 200:
            return None
        base = urlparse(response.url)
        base_host = base.netloc.lower()
        if base_host.startswith("www."):
            base_host = base_host[4:]

        best_url = None
        best_score = 99
        for link in response.css("a[href]"):
            href = (link.attrib.get("href") or "").strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            absolute = response.urljoin(href)
            parsed = urlparse(absolute)
            host = parsed.netloc.lower()
            if host.startswith("www."):
                host = host[4:]
            if parsed.scheme not in ("http", "https") or host != base_host:
                continue
            if parsed.path.rstrip("/") == base.path.rstrip("/") and not parsed.query:
                continue
            label = " ".join(link.css("::text").getall()).lower()
            label += " " + (link.attrib.get("aria-label") or "").lower()
            label += " " + (link.attrib.get("title") or "").lower()
            blob = f"{parsed.path} {label}"
            if any(word in blob for word in CONTACT_BLOCKLIST):
                continue
            if not any(word in blob for word in CONTACT_HINTS):
                continue
            if "contact" in blob or "impressum" in blob:
                score = 0
            elif "support" in blob:
                score = 1
            elif "about" in blob:
                score = 2
            elif "locations" in blob or "find-us" in blob or "findus" in blob:
                score = 3
            else:
                continue
            if score < best_score:
                best_score = score
                best_url = absolute
        return best_url

    def parse_website_error(self, failure):
        key = failure.request.meta.get("pending_key")
        if key:
            self.logger.debug(
                "Website fetch failed for %s: %s",
                failure.request.url[:160],
                failure.value,
            )
            yield from self._complete(key, "contacts")

    def _complete(self, key, task, **updates):
        state = self._pending.get(key)
        if not state:
            return
        if updates:
            state["item"].update(updates)
        state["remaining"].discard(task)
        if not state["remaining"]:
            self._pending.pop(key, None)
            yield state["item"]

    def closed(self, reason):
        if self._pending:
            self.logger.warning(
                "Spider closed (%s) with %d pending items: %s",
                reason,
                len(self._pending),
                list(self._pending)[:3],
            )
