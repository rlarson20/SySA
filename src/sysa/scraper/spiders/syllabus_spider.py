import scrapy
import logging
import re
from urllib.parse import urljoin, urlparse

from sysa.config.logging_config import setup_logging

# Configure logging for the scraper component
# TODO: Integrate this better with Scrapy's logging if needed
setup_logging()
logger = logging.getLogger(__name__)


class SyllabusSpider(scrapy.Spider):
    """
    A Scrapy spider to discover and potentially download syllabus files
    from target university domains.
    """
    name = "syllabus_spider"

    # TODO: Replace with actual target domains/start URLs from config
    allowed_domains = ["example.com"]
    start_urls = ["https://example.com/"]

    # TODO: Define patterns to identify syllabus links/files
    # Example: Look for links ending in .pdf, .docx containing 'syllabus'
    syllabus_link_patterns = [
        r".*syllabus.*\.pdf$",
        r".*course.*outline.*\.docx$",
        # Add more patterns as needed
    ]
    # TODO: Define patterns for file extensions to download
    file_extensions_to_download = {".pdf", ".docx", ".html"} # Add .doc?

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # TODO: Load configuration (target sites, patterns) here
        logger.info(f"Initialized SyllabusSpider for domains: {self.allowed_domains}")

    def parse(self, response):
        """
        Parses the response (HTML page) to find links to follow or
        potential syllabus files to download.
        """
        logger.debug(f"Parsing page: {response.url}")

        # Find all links on the page
        links = response.css('a::attr(href)').getall()

        for link in links:
            absolute_link = response.urljoin(link)
            parsed_link = urlparse(absolute_link)

            # Ensure we stay within allowed domains
            if parsed_link.netloc not in self.allowed_domains:
                # logger.debug(f"Skipping external link: {absolute_link}")
                continue

            # Check if the link matches syllabus patterns or is a potential file
            is_potential_syllabus = any(
                re.match(pattern, absolute_link, re.IGNORECASE)
                for pattern in self.syllabus_link_patterns
            )
            is_downloadable_file = any(
                absolute_link.lower().endswith(ext)
                for ext in self.file_extensions_to_download
            )

            if is_potential_syllabus or is_downloadable_file:
                # TODO: Implement download logic (FR2)
                # This might involve yielding a Request for the file
                # or directly downloading it here (less ideal for Scrapy)
                # For now, just log it
                logger.info(f"Found potential syllabus link/file: {absolute_link}")
                # yield scrapy.Request(absolute_link, callback=self.save_file) # Example download trigger
            elif parsed_link.scheme in ['http', 'https']:
                # If it's a regular link within the domain, follow it
                # logger.debug(f"Following link: {absolute_link}")
                yield scrapy.Request(absolute_link, callback=self.parse)
            else:
                # logger.debug(f"Skipping non-HTTP(S) link: {absolute_link}")
                pass

    # TODO: Implement file saving logic (FR2)
    # def save_file(self, response):
    #     """
    #     Handles the response from downloading a potential syllabus file.
    #     Saves the file and potentially publishes a 'parse_file' task.
    #     """
    #     # TODO: Determine filename, save path (Raw File Storage - G4)
    #     # TODO: Check response status and content type
    #     # TODO: Save the file content (response.body)
    #     # TODO: Publish 'parse_file' task to queue (Component B/C interface)
    #     file_path = "..." # Determine path
    #     logger.info(f"Downloaded and saved file: {response.url} to {file_path}")
    #     # yield {'file_path': file_path, 'source_url': response.url} # Example item or task message

    # TODO: Implement robots.txt handling (LEC1) - Scrapy does this by default (ROBOTSTXT_OBEY=True)
    # TODO: Implement rate limiting (LEC2) - Scrapy settings: DOWNLOAD_DELAY, AUTOTHROTTLE_ENABLED

    # TODO: Integrate with Task Queue (Component B/C interface) for triggering parse tasks
    # This might happen in save_file or via a Scrapy Pipeline
