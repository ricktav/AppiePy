import appiepy
import unittest
from unittest.mock import Mock, patch
from pprint import pprint
import json

class ProductTests(unittest.TestCase):
    def test_url_path(self):
        # given
        url = '/producten/product/wi395948/ah-kleintje-spinazie'

        # when
        product = appiepy.Product(url)

        # then
        self.assertEqual(product.url, url)
        self.assertIsInstance(product.id, str)
        self.assertIsInstance(product.brand, str)
        self.assertIsInstance(product.image_url, str)
        self.assertIsInstance(product.description, str)
        self.assertIsInstance(product.summary, str)
        self.assertIsInstance(product.unit_size, str)
        self.assertIsInstance(product.category, str)
        self.assertIsInstance(product.is_available, bool)
        self.assertIsInstance(product.price_current, float)
        self.assertIsInstance(product.is_discounted, bool)
        self.assertIsInstance(product.features, list)
        self.assertIsInstance(product.nutrition, dict)

    def test_full_url(self):
        # given
        url = 'https://www.ah.nl/producten/product/wi395948/ah-kleintje-spinazie'

        # when
        product = appiepy.Product(url)

        # then
        self.assertEqual(product.url, url)
        self.assertIsInstance(product.id, str)
        self.assertIsInstance(product.brand, str)
        self.assertIsInstance(product.image_url, str)
        self.assertIsInstance(product.description, str)
        self.assertIsInstance(product.summary, str)
        self.assertIsInstance(product.unit_size, str)
        self.assertIsInstance(product.category, str)
        self.assertIsInstance(product.is_available, bool)
        self.assertIsInstance(product.price_current, float)
        self.assertIsInstance(product.is_discounted, bool)
        self.assertIsInstance(product.features, list)
        self.assertIsInstance(product.nutrition, dict)

    def test_ingredients_parsed(self):
        # given
        url = '/producten/product/wi193679/lay-s-paprika'

        # when
        product = appiepy.Product(url)

        # then
        self.assertIsInstance(product.ingredients, list)

    def test_allergy_parsed(self):
        # given
        url = '/producten/product/wi33693/ah-halfvolle-melk'

        # when
        product = appiepy.Product(url)

        # then
        self.assertIsInstance(product.allergy, list)

    def test_nonexisting_product(self):
        # given
        url = '/producten/product/wi193679/'

        # then
        with self.assertRaises(appiepy.ProductNotFoundException) as context:
            # when
            product = appiepy.Product(url)


class SchemaOrgTests(unittest.TestCase):
    """
    Tests for schema.org data extraction.

    Note: Some tests use mocking due to anti-bot protection on ah.nl
    that blocks automated requests. Live tests may fail with 403 errors.
    """

    @patch('appiepy.__private.requests.Session')
    def test_schema_org_extraction_with_mock(self, mock_session_class):
        """Test schema.org extraction with mocked response"""
        # given
        mock_html = '''
        <html>
        <head>
            <script type="application/ld+json">
            {
                "@context": "https://schema.org",
                "@type": "Product",
                "name": "AH Boerenkool",
                "brand": {
                    "@type": "Brand",
                    "name": "AH"
                },
                "offers": {
                    "@type": "Offer",
                    "price": "1.99",
                    "priceCurrency": "EUR"
                }
            }
            </script>
        </head>
        <body></body>
        </html>
        '''

        # Mock the session and response
        mock_response = Mock()
        mock_response.ok = True
        mock_response.text = mock_html

        mock_session = Mock()
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session

        url = '/producten/product/wi51768/ah-boerenkool'

        # when
        schema_data = appiepy.get_schema_org_data(url)

        # then
        self.assertIsInstance(schema_data, list)
        self.assertEqual(len(schema_data), 1)
        self.assertEqual(schema_data[0]['@type'], 'Product')
        self.assertEqual(schema_data[0]['name'], 'AH Boerenkool')
        self.assertEqual(schema_data[0]['brand']['name'], 'AH')
        self.assertEqual(schema_data[0]['offers']['price'], '1.99')

    @patch('appiepy.__private.requests.Session')
    def test_schema_org_no_data(self, mock_session_class):
        """Test when page has no schema.org data"""
        # given
        mock_html = '<html><body>No schema.org data here</body></html>'

        mock_response = Mock()
        mock_response.ok = True
        mock_response.text = mock_html

        mock_session = Mock()
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session

        url = '/producten/product/wi51768/ah-boerenkool'

        # when
        schema_data = appiepy.get_schema_org_data(url)

        # then
        self.assertIsInstance(schema_data, list)
        self.assertEqual(len(schema_data), 0)

    @patch('appiepy.__private.requests.Session')
    def test_schema_org_multiple_blocks(self, mock_session_class):
        """Test extraction of multiple schema.org blocks"""
        # given
        mock_html = '''
        <html>
        <script type="application/ld+json">
        {"@type": "Product", "name": "Product 1"}
        </script>
        <script type="application/ld+json">
        {"@type": "BreadcrumbList", "itemListElement": []}
        </script>
        </html>
        '''

        mock_response = Mock()
        mock_response.ok = True
        mock_response.text = mock_html

        mock_session = Mock()
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session

        url = '/producten/product/wi51768/ah-boerenkool'

        # when
        schema_data = appiepy.get_schema_org_data(url)

        # then
        self.assertEqual(len(schema_data), 2)
        self.assertEqual(schema_data[0]['@type'], 'Product')
        self.assertEqual(schema_data[1]['@type'], 'BreadcrumbList')

    @patch('appiepy.__private.requests.Session')
    def test_schema_org_invalid_json(self, mock_session_class):
        """Test that invalid JSON in schema.org blocks is skipped"""
        # given
        mock_html = '''
        <html>
        <script type="application/ld+json">
        {"@type": "Product", "name": "Valid Product"}
        </script>
        <script type="application/ld+json">
        {invalid json here}
        </script>
        </html>
        '''

        mock_response = Mock()
        mock_response.ok = True
        mock_response.text = mock_html

        mock_session = Mock()
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session

        url = '/producten/product/wi51768/ah-boerenkool'

        # when
        schema_data = appiepy.get_schema_org_data(url)

        # then
        self.assertEqual(len(schema_data), 1)
        self.assertEqual(schema_data[0]['@type'], 'Product')

    @patch('appiepy.__private.requests.Session')
    def test_schema_org_404_error(self, mock_session_class):
        """Test that 404 errors raise ProductNotFoundException"""
        # given
        mock_response = Mock()
        mock_response.ok = False
        mock_response.status_code = 404

        mock_session = Mock()
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session

        url = '/producten/product/invalid/product'

        # then
        with self.assertRaises(appiepy.ProductNotFoundException):
            # when
            appiepy.get_schema_org_data(url)

    def test_schema_org_url_normalization(self):
        """Test that both relative and absolute URLs are handled"""
        # This test verifies URL normalization without making actual requests
        with patch('appiepy.__private.requests.Session') as mock_session_class:
            mock_response = Mock()
            mock_response.ok = True
            mock_response.text = '<html></html>'

            mock_session = Mock()
            mock_session.get.return_value = mock_response
            mock_session_class.return_value = mock_session

            # Test with relative URL
            appiepy.get_schema_org_data('/producten/product/wi51768/ah-boerenkool')
            call_args = mock_session.get.call_args
            self.assertTrue(call_args[0][0].startswith('https://www.ah.nl'))

            # Test with absolute URL
            appiepy.get_schema_org_data('https://www.ah.nl/producten/product/wi51768/ah-boerenkool')
            call_args = mock_session.get.call_args
            self.assertTrue(call_args[0][0].startswith('https://www.ah.nl'))


if __name__ == '__main__':
    unittest.main()
