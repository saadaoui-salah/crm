"""One Google Maps business listing with one cover image.

Email and WhatsApp are only populated when they are actually present in
Google Maps data or on the listing's own website; otherwise they stay None.
"""

import scrapy


class GoogleMapsListing(scrapy.Item):
    place_id = scrapy.Field()
    feature_id = scrapy.Field()
    name = scrapy.Field()
    category = scrapy.Field()
    categories = scrapy.Field()
    description = scrapy.Field()
    address = scrapy.Field()
    phone = scrapy.Field()
    phone_e164 = scrapy.Field()
    phone_source = scrapy.Field()
    whatsapp = scrapy.Field()
    website = scrapy.Field()
    email = scrapy.Field()
    rating = scrapy.Field()
    reviews_count = scrapy.Field()
    hours = scrapy.Field()
    latitude = scrapy.Field()
    longitude = scrapy.Field()
    image_url = scrapy.Field()
    image_count = scrapy.Field()
    image_file = scrapy.Field()
    image_status = scrapy.Field()
    listing_url = scrapy.Field()
    query = scrapy.Field()
    location = scrapy.Field()
    email_source = scrapy.Field()
    whatsapp_source = scrapy.Field()
    scraped_at = scrapy.Field()
