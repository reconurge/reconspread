import unittest
from unittest.mock import patch, Mock
from reconspread import Crawler, UrlItem


class TestCrawler(unittest.TestCase):
    
    def test_crawler_initialization(self):
        """Test that Crawler initializes correctly."""
        crawler = Crawler("https://example.com")
        self.assertEqual(crawler.url, "https://example.com")
        self.assertEqual(crawler.max_pages, 50)
        self.assertEqual(crawler.timeout, 30)
        self.assertEqual(crawler.delay, 1.0)
        self.assertEqual(crawler.final_url, "https://example.com")
        self.assertEqual(len(crawler.visited_urls), 0)
        self.assertEqual(len(crawler.results.internal), 0)
        self.assertEqual(len(crawler.results.external), 0)
    
    def test_ensure_protocol(self):
        """Test URL protocol handling."""
        crawler = Crawler("example.com")
        self.assertEqual(crawler._ensure_protocol("example.com"), "https://example.com")
        self.assertEqual(crawler._ensure_protocol("https://example.com"), "https://example.com")
        self.assertEqual(crawler._ensure_protocol("http://example.com"), "http://example.com")
    
    def test_extract_urls_from_text(self):
        """Test URL extraction from text."""
        crawler = Crawler("https://example.com")
        text = "Visit https://example.com/page and https://another.com/path for more info"
        urls = crawler._extract_urls_from_text(text)
        self.assertIn("https://example.com/page", urls)
        self.assertIn("https://another.com/path", urls)
        self.assertEqual(len(urls), 2)
    
    def test_url_item(self):
        """Test UrlItem dataclass."""
        item = UrlItem(url="https://example.com/contact")
        self.assertEqual(item.url, "https://example.com/contact")
    
    @patch('requests.head')
    def test_get_final_url(self, mock_head):
        """Test final URL resolution."""
        mock_response = Mock()
        mock_response.url = "https://example.com/final"
        mock_head.return_value = mock_response
        
        crawler = Crawler("https://example.com")
        final_url = crawler._get_final_url("https://example.com")
        self.assertEqual(final_url, "https://example.com/final")
    
    def test_is_same_domain(self):
        """Test domain comparison."""
        crawler = Crawler("https://example.com")
        self.assertTrue(crawler._is_same_domain("https://example.com/page", "https://example.com"))
        self.assertTrue(crawler._is_same_domain("https://sub.example.com/page", "https://sub.example.com"))
        self.assertFalse(crawler._is_same_domain("https://other.com/page", "https://example.com"))

    def test_url_deduplication(self):
        """Test that duplicate URLs are properly removed."""
        crawler = Crawler("https://example.com")
        
        # Test URL deduplication
        self.assertFalse(crawler._is_duplicate("https://example.com/page"))
        crawler._add_result("https://example.com/page", "https://example.com")
        self.assertTrue(crawler._is_duplicate("https://example.com/page"))
        
        # Test that different URLs are not considered duplicates
        self.assertFalse(crawler._is_duplicate("https://example.com/different"))
        
        # Verify results contain only unique items
        self.assertEqual(len(crawler.results.internal), 1)
        self.assertEqual(crawler.results.internal[0].url, "https://example.com/page")

    def test_add_result_internal_vs_external(self):
        """Test that URLs are properly categorized as internal or external."""
        crawler = Crawler("https://example.com", same_domain_only=False)
        
        # Add internal URL
        crawler._add_result("https://example.com/page", "https://example.com")
        self.assertEqual(len(crawler.results.internal), 1)
        self.assertEqual(len(crawler.results.external), 0)
        
        # Add external URL
        crawler._add_result("https://other.com/page", "https://example.com")
        self.assertEqual(len(crawler.results.internal), 1)
        self.assertEqual(len(crawler.results.external), 1)

    def test_same_domain_only_filtering(self):
        """Test that same_domain_only setting filters external URLs."""
        # Test with same_domain_only=True (default)
        crawler = Crawler("https://example.com", same_domain_only=True)
        
        # Add internal URL - should be added
        crawler._add_result("https://example.com/page", "https://example.com")
        self.assertEqual(len(crawler.results.internal), 1)
        
        # Add external URL - should be ignored
        crawler._add_result("https://other.com/page", "https://example.com")
        self.assertEqual(len(crawler.results.external), 0)
        
        # Test with same_domain_only=False
        crawler2 = Crawler("https://example.com", same_domain_only=False)
        
        # Add external URL - should be added
        crawler2._add_result("https://other.com/page", "https://example.com")
        self.assertEqual(len(crawler2.results.external), 1)

    @patch('requests.get')
    def test_process_page_basic(self, mock_get):
        """Test basic page processing functionality."""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = '''
        <html>
        <body>
        <a href="https://example.com/page1">Page 1</a>
        <a href="https://external.com/page">External</a>
        <p>Visit https://text-url.com for more info</p>
        </body>
        </html>
        '''
        mock_get.return_value = mock_response
        
        crawler = Crawler("https://example.com", same_domain_only=False)
        result = crawler._process_page("https://example.com")
        
        # Should find URLs from both links and text
        self.assertIsInstance(result["urls"], list)
        self.assertGreater(len(result["urls"]), 0)

    def test_normalize_url(self):
        """Test URL normalization function."""
        crawler = Crawler("https://example.com")
        
        # Test basic normalization
        self.assertEqual(
            crawler._normalize_url("https://example.com/page"),
            "https://example.com/page"
        )
        
        # Test trailing slash removal
        self.assertEqual(
            crawler._normalize_url("https://example.com/page/"),
            "https://example.com/page"
        )
        
        # Test case normalization
        self.assertEqual(
            crawler._normalize_url("HTTPS://EXAMPLE.COM/PAGE"),
            "https://example.com/page"
        )
        
        # Test query parameter removal
        self.assertEqual(
            crawler._normalize_url("https://example.com/page?param=value"),
            "https://example.com/page"
        )
        
        # Test fragment removal
        self.assertEqual(
            crawler._normalize_url("https://example.com/page#section"),
            "https://example.com/page"
        )

    def test_get_results(self):
        """Test that get_results returns the Results object."""
        crawler = Crawler("https://example.com")
        results = crawler.get_results()
        
        # Should return the Results object
        self.assertEqual(results, crawler.results)
        self.assertIsInstance(results.internal, list)
        self.assertIsInstance(results.external, list)


if __name__ == '__main__':
    unittest.main()
