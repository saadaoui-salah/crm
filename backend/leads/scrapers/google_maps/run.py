"""Run the Google Maps listings spider from inside the Leadora repo.

Examples:
    python backend/leads/scrapers/google_maps/run.py --query "coffee shops" --location "Austin, TX"
    python backend/leads/scrapers/google_maps/run.py --query "dentists" --location "Miami, FL" \
        --max_places 100 --enrich_contacts false

Results are written as one JSON file per run under ``backend/output/google_maps/``
(override with ``--output_dir``). Cover images, when requested, go to
``<output_dir>/images``.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[3]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _bool(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def build_parser():
    parser = argparse.ArgumentParser(description="Scrape Google Maps business listings.")
    parser.add_argument("--query", required=True, help="Search phrase, e.g. 'coffee shops'")
    parser.add_argument("--location", default="", help="Location, e.g. 'Austin, TX'")
    parser.add_argument("--max_places", type=int, default=50, help="Max listings (0 = no cap)")
    parser.add_argument("--max_pages", type=int, default=5, help="Max search pages of 20")
    parser.add_argument(
        "--download_images",
        nargs="?",
        const=True,
        default=False,
        type=_bool,
        help="Download each listing's cover image",
    )
    parser.add_argument(
        "--enrich_contacts",
        nargs="?",
        const=True,
        default=True,
        type=_bool,
        help="Fetch business websites for email/WhatsApp/phone",
    )
    parser.add_argument("--hl", default="en", help="Google language")
    parser.add_argument("--gl", default="us", help="Google country")
    parser.add_argument("--lat", default=None, help="Latitude (skips geocoding)")
    parser.add_argument("--lng", default=None, help="Longitude (skips geocoding)")
    parser.add_argument("--output_dir", default="", help="Output directory for JSON results")
    parser.add_argument("--image_dir", default="", help="Image output directory")
    parser.add_argument("--log_level", default="INFO", help="Scrapy log level")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    from scrapy.crawler import CrawlerProcess
    from scrapy.settings import Settings

    from leads.scrapers.google_maps import settings as gmaps_settings
    from leads.scrapers.google_maps.spider import GoogleMapsSpider

    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir
        else BACKEND_DIR / "output" / "google_maps"
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    feed_path = output_dir / f"google_maps_{datetime.now():%Y%m%d_%H%M%S}.json"
    image_dir = (
        Path(args.image_dir).expanduser().resolve()
        if args.image_dir
        else output_dir / "images"
    )

    settings = Settings()
    settings.setmodule(gmaps_settings, priority="project")
    settings.set(
        "FEEDS",
        {str(feed_path): {"format": "json", "encoding": "utf8", "overwrite": True}},
        priority="cmdline",
    )
    settings.set("LOG_LEVEL", str(args.log_level).upper(), priority="cmdline")

    process = CrawlerProcess(settings)
    process.crawl(
        GoogleMapsSpider,
        query=args.query,
        location=args.location,
        max_places=args.max_places,
        max_pages=args.max_pages,
        download_images=args.download_images,
        enrich_contacts=args.enrich_contacts,
        hl=args.hl,
        gl=args.gl,
        lat=args.lat,
        lng=args.lng,
        image_dir=str(image_dir),
    )
    process.start()
    print(f"Results written to {feed_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
