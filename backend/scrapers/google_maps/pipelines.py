"""Item pipeline that prints each scraped item as one JSON line.

The Scrapers page reads a run's stdout and auto-detects these lines to build
a table with one column per field. Any future scraper can reuse this pipeline.
"""

import json


class JsonLinesPipeline:
    def process_item(self, item, spider):
        print(json.dumps(dict(item), ensure_ascii=False, default=str), flush=True)
        return item
