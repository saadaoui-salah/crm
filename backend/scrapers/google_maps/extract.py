"""Pure parsing helpers for the Google Maps listings payload.

Everything here works on plain dicts/lists/text so it can be unit-tested
without a Scrapy reactor. The spider only handles requests and dispatch.
"""

import json
import re
from datetime import datetime, timezone
from urllib.parse import quote, quote_plus, unquote

from .items import GoogleMapsListing

EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")
WHATSAPP_RE = re.compile(
    r"(?:wa\.me/|(?:api\.)?whatsapp\.com/send\?phone=|whatsapp://send\?phone=)"
    r"(\+?\d[\d\s().-]{6,}\d)",
    re.I,
)
TEL_RE = re.compile(r"tel:([+()\d][\d\s().-]{5,}\d)", re.I)
SCHEMA_PHONE_RE = re.compile(r'"telephone"\s*:\s*"([^"]{5,40})"', re.I)
BLOCKED_EMAIL_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "domain.com",
    "email.com",
    "yourdomain.com",
    "test.com",
    "localhost",
    "sentry.io",
    "wixpress.com",
    "sentry-next.wixpress.com",
    "sentry.wixpress.com",
    "wix.com",
    "squarespace.com",
    "shopify.com",
    "wordpress.com",
    "godaddy.com",
    "cloudflare.com",
}
PREFERRED_EMAIL_PREFIXES = (
    "info@",
    "contact@",
    "hello@",
    "sales@",
    "office@",
    "admin@",
    "support@",
    "enquiries@",
    "inquiries@",
)
LOW_PRIORITY_EMAIL_PREFIXES = (
    "jobs@",
    "careers@",
    "recruiting@",
    "privacy@",
    "noreply@",
    "no-reply@",
    "donotreply@",
    "webmaster@",
    "press@",
)


def at(obj, index, default=None):
    if isinstance(obj, (list, tuple)) and 0 <= index < len(obj):
        return obj[index]
    return default


def as_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def as_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def load_payload(text):
    """Strip Google's anti-JSON prefix and decode the payload, or None."""
    if text.startswith("\ufeff"):
        text = text[1:]
    if text.startswith(")]}'"):
        text = text[4:]
        if text.startswith("\n"):
            text = text[1:]
    if text.lstrip().startswith("<"):
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def upscale_image(url):
    """Turn a Google thumbnail URL into a full-size one (verified =w1600-h1600)."""
    if not isinstance(url, str) or not url.strip():
        return None
    url = url.strip()
    if url.startswith("//"):
        url = "https:" + url
    if not url.startswith(("http://", "https://")):
        return None
    return re.sub(r"=w\d+-h\d+.*$", "=w1600-h1600", url)


def parse_image(meta):
    photo_block = at(meta, 37)
    image_url = None
    image_count = None
    if isinstance(photo_block, list):
        if len(photo_block) > 1 and isinstance(photo_block[1], (int, float)):
            image_count = int(photo_block[1])
        group = at(photo_block, 0)
        first_photo = at(group, 0) if isinstance(group, list) else None
        photo_urls = at(first_photo, 6) if isinstance(first_photo, list) else None
        if isinstance(photo_urls, list) and photo_urls:
            image_url = photo_urls[0]
            if image_count is None:
                count_text = at(photo_urls, 1)
                if isinstance(count_text, str):
                    match = re.search(r"([\d,]+)\s*Photos?", count_text, re.I)
                    if match:
                        image_count = int(match.group(1).replace(",", ""))
    return upscale_image(image_url), image_count


def parse_hours(block):
    days = at(block, 0)
    if not isinstance(days, list):
        return None
    parts = []
    for day in days:
        day_name = at(day, 0)
        slots = at(day, 3)
        texts = []
        if isinstance(slots, list):
            for slot in slots:
                text = at(slot, 0)
                if isinstance(text, str) and text.strip():
                    text = (
                        text.replace("\u202f", " ")
                        .replace("\u00a0", " ")
                        .replace("\u2009", " ")
                        .replace("\u2013", "-")
                        .replace("\u2014", "-")
                    )
                    texts.append(re.sub(r"[ \t]+", " ", text).strip())
        if day_name and texts:
            parts.append(f"{day_name}: {', '.join(texts)}")
    return "; ".join(parts) or None


def pick_email(text):
    if not text:
        return None
    candidates = []
    for match in re.finditer(r"mailto:([^\"'<>\s?&]+)", text, re.I):
        for part in re.split(r"[,;]", unquote(match.group(1))):
            candidates.append(part)
    candidates.extend(match.group(1) for match in EMAIL_RE.finditer(text))

    cleaned = []
    for candidate in candidates:
        email = clean_email(candidate)
        if email and email not in cleaned:
            cleaned.append(email)
    if not cleaned:
        return None
    general = [
        email for email in cleaned if not email.startswith(LOW_PRIORITY_EMAIL_PREFIXES)
    ]
    if general:
        cleaned = general
    for prefix in PREFERRED_EMAIL_PREFIXES:
        for email in cleaned:
            if email.startswith(prefix):
                return email
    return cleaned[0]


def clean_email(value):
    if not value:
        return None
    email = str(value).strip().strip(".,;:()[]<>\"'-+").lower()
    if not email or len(email) > 320 or ".." in email or not EMAIL_RE.fullmatch(email):
        return None
    local, _, domain = email.partition("@")
    if not local or not domain:
        return None
    if local in {"1x", "2x", "3x", "u003"}:
        return None
    if domain.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".css", ".js")):
        return None
    if domain in BLOCKED_EMAIL_DOMAINS:
        return None
    if any(domain.endswith("." + blocked) for blocked in BLOCKED_EMAIL_DOMAINS):
        return None
    if "wixpress" in domain:
        return None
    return email


def pick_whatsapp(text):
    if not text:
        return None
    for match in WHATSAPP_RE.finditer(unquote(text)):
        raw = match.group(1).strip()
        digits = re.sub(r"\D", "", raw)
        if not 8 <= len(digits) <= 15:
            continue
        return "+" + digits
    return None


def format_phone(raw):
    raw = str(raw).strip()
    digits = re.sub(r"\D", "", raw)
    if not 10 <= len(digits) <= 15:
        return None, None
    display = re.sub(r"\s+", " ", raw)
    if raw.startswith("+"):
        e164 = "+" + digits
    elif len(digits) == 10:
        e164 = "+1" + digits
    elif len(digits) == 11 and digits.startswith("1"):
        e164 = "+" + digits
    else:
        e164 = None
    return display, e164


def pick_phone(text):
    if not text:
        return None, None
    text = unquote(text)
    for pattern in (TEL_RE, SCHEMA_PHONE_RE):
        for match in pattern.finditer(text):
            phone, e164 = format_phone(match.group(1))
            if phone:
                return phone, e164
    return None, None


def contacts_from_meta(meta):
    parts = []
    for index in (32, 7, 96):
        value = at(meta, index)
        if value:
            parts.append(json.dumps(value, ensure_ascii=False))
    text = " ".join(parts)
    return pick_email(text), pick_whatsapp(text)


def parse_entry(entry, *, hl, gl, query, location, download_images=False):
    """Build a GoogleMapsListing from one payload entry, or None."""
    meta = at(entry, 1)
    if not isinstance(meta, list):
        return None

    name = at(meta, 11)
    if not isinstance(name, str) or not name.strip():
        return None
    name = name.strip()

    ids_block = at(meta, 227)
    ids = at(ids_block, 0) if isinstance(ids_block, list) else None
    feature_id = at(meta, 10) or at(ids, 0)
    place_id = at(meta, 78) or at(ids, 4)
    feature_id = str(feature_id) if feature_id else None
    place_id = str(place_id) if place_id else None

    address = at(meta, 39)
    if not address:
        parts = at(meta, 2)
        if isinstance(parts, list):
            address = ", ".join(str(p) for p in parts if p)
    address = str(address).strip() if address else None

    website_block = at(meta, 7)
    website = at(website_block, 0) if isinstance(website_block, list) else None
    if website:
        website = str(website).strip()
        if website.startswith("//"):
            website = "https:" + website
        elif not website.startswith(("http://", "https://")):
            website = "https://" + website
    else:
        website = None

    phone_block = at(meta, 178)
    phone = None
    phone_e164 = None
    if isinstance(phone_block, list) and phone_block:
        first_phone = phone_block[0]
        if isinstance(first_phone, list):
            phone = at(first_phone, 0)
            phone_e164 = at(first_phone, 3)
        elif isinstance(first_phone, str):
            phone = first_phone
    phone = str(phone).strip() if phone else None
    phone_e164 = str(phone_e164).strip() if phone_e164 else None
    if not phone and phone_e164:
        phone = phone_e164

    rating_block = at(meta, 4)
    rating = at(rating_block, 7) if isinstance(rating_block, list) else None
    reviews_count = at(rating_block, 8) if isinstance(rating_block, list) else None
    rating = float(rating) if isinstance(rating, (int, float)) else None
    reviews_count = int(reviews_count) if isinstance(reviews_count, (int, float)) else None

    categories_block = at(meta, 13)
    categories = (
        [str(c) for c in categories_block if c] if isinstance(categories_block, list) else []
    )
    category = categories[0] if categories else None

    description_block = at(meta, 32)
    short_description = None
    long_description = None
    if isinstance(description_block, list):
        short_description = at(at(description_block, 0), 1)
        long_description = at(at(description_block, 1), 1)
    description = long_description or short_description
    description = str(description).strip() if description else None

    image_url, image_count = parse_image(meta)

    coords = at(meta, 9)
    latitude = at(coords, 2) if isinstance(coords, list) else None
    longitude = at(coords, 3) if isinstance(coords, list) else None
    latitude = float(latitude) if isinstance(latitude, (int, float)) else None
    longitude = float(longitude) if isinstance(longitude, (int, float)) else None

    email, whatsapp = contacts_from_meta(meta)

    listing_url = None
    if feature_id and latitude is not None and longitude is not None:
        listing_url = (
            f"https://www.google.com/maps/place/{quote(name, safe='')}"
            f"/@{latitude},{longitude},17z/data=!4m2!3m1!1s{feature_id}"
            f"?hl={quote_plus(hl)}&gl={quote_plus(gl)}"
        )
    elif place_id:
        listing_url = f"https://www.google.com/maps/place/?q=place_id:{place_id}"

    item = GoogleMapsListing()
    item["place_id"] = place_id
    item["feature_id"] = feature_id
    item["name"] = name
    item["category"] = category
    item["categories"] = "; ".join(categories) if categories else None
    item["description"] = description
    item["address"] = address
    item["phone"] = phone
    item["phone_e164"] = phone_e164
    item["phone_source"] = "google_maps" if phone else None
    item["whatsapp"] = whatsapp
    item["website"] = website
    item["email"] = email
    item["rating"] = rating
    item["reviews_count"] = reviews_count
    item["hours"] = parse_hours(at(meta, 203))
    item["latitude"] = latitude
    item["longitude"] = longitude
    item["image_url"] = image_url
    item["image_count"] = image_count
    item["image_file"] = None
    if not image_url:
        item["image_status"] = "no_image"
    elif download_images:
        item["image_status"] = "pending"
    else:
        item["image_status"] = "not_requested"
    item["listing_url"] = listing_url
    item["query"] = query
    item["location"] = location or None
    item["email_source"] = "google_maps" if email else None
    item["whatsapp_source"] = "google_maps" if whatsapp else None
    item["scraped_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return item
