import requests as requests
from urllib.parse import urlparse as urlparse
from xml.etree import ElementTree as ElementTree
import re
import json

def _get_request_url(product_url):
    path = urlparse(product_url).path
    request_url = 'https://www.ah.nl/service/rest/delegate?url={}'.format(path)
    return request_url

def _parse_nutrition(string):
    string=string.replace("<","&lt;")
    string = string.split('[/table]')[0] + '[/table]'
    string = string.replace('[', '<').replace(']', '>')
    table = ElementTree.XML(string)[1:]
    nutrition = {}
    for row in table:
        nutrition[row[0].text] = row[1].text
    return nutrition

def _split(s):
    parts = []
    bracket_level = 0
    current = []
    for c in (s + ','):
        if c == ',' and bracket_level == 0:
            part = ''.join(current).strip()
            part = part[:-1] if part.endswith('.') else part
            parts.append(part)
            current = []
        else:
            if c in ['{', '(', '[']:
                bracket_level += 1
            elif c in ['}', ')', ']']:
                bracket_level -= 1
            current.append(c)
    return parts

def _parse_allergy(string):
    return _split(string.replace('Bevat: ', ''))

def _parse_ingredients(string):
    return _split(string.replace('Ingrediënten: ', ''))

def get_schema_org_data(product_url, session=None):
    """
    Fetch a product page from ah.nl and extract schema.org structured data.

    This function performs a GET request to retrieve the full HTML page and extracts
    schema.org JSON-LD structured data from <script type="application/ld+json"> tags.

    Args:
        product_url (str): The URL or path of the AH product page
                          (e.g., '/producten/product/wi51768/ah-boerenkool' or full URL)
        session (requests.Session, optional): A requests Session object with custom
                          configuration (headers, cookies, etc.). If None, a new session
                          with default browser-like headers will be created.

    Returns:
        list: A list of dictionaries containing the parsed schema.org JSON-LD data.
              Returns an empty list if no schema.org data is found.

    Raises:
        ProductNotFoundException: If the product page cannot be fetched (HTTP status != 200)
                                 This may occur due to:
                                 - Invalid product URL
                                 - Product no longer available
                                 - Anti-bot protection (403 Forbidden)
        requests.RequestException: If there's a network error

    Note:
        **Anti-bot Protection**: ah.nl implements bot protection that may block requests.
        If you encounter 403 errors, consider:
        - Using a headless browser (Selenium, Playwright, Puppeteer)
        - Adding proper cookies from a real browser session
        - Using a proxy service
        - Implementing request delays and rotating user agents

    Example:
        >>> from appiepy import get_schema_org_data
        >>> data = get_schema_org_data('/producten/product/wi51768/ah-boerenkool')
        >>> for schema in data:
        ...     print(schema.get('@type'))
    """
    # Normalize URL
    if not product_url.startswith('http'):
        product_url = 'https://www.ah.nl' + product_url

    # Use provided session or create a new one with browser-like headers
    if session is None:
        # Set headers to mimic a real browser request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'nl-NL,nl;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Cache-Control': 'max-age=0',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"'
        }

        session = requests.Session()
        session.headers.update(headers)

    # Fetch the product page
    response = session.get(product_url, timeout=10, allow_redirects=True)

    if not response.ok:
        raise ProductNotFoundException(product_url)

    html_content = response.text

    # Extract all JSON-LD script tags
    # Pattern matches: <script type="application/ld+json">...</script>
    pattern = r'<script\s+type=["\']application/ld\+json["\']\s*>(.*?)</script>'
    matches = re.findall(pattern, html_content, re.DOTALL | re.IGNORECASE)

    schema_data = []
    for match in matches:
        try:
            # Parse the JSON content
            data = json.loads(match.strip())
            schema_data.append(data)
        except json.JSONDecodeError:
            # Skip invalid JSON
            continue

    return schema_data

class Product():
    def __init__(self, url):
        self.url = url

        request_url = _get_request_url(url)
        res = requests.get(request_url)
        if not res.ok:
            raise ProductNotFoundException(url)
        res = res.json()

        for lane in res['_embedded']['lanes']:
            if lane['type'] == 'ProductDetailLane':
                for item in lane['_embedded']['items']:
                    if item['type'] != 'Product':
                        continue
                    product = item['_embedded']['product']
                    self.id = product.get('id', None)
                    self.brand = product.get('brandName', None)
                    if product.get('images'):
                        self.image_url = product['images'][0]['link'].get('href', None)
                    else:
                        self.image_url = None
                    self.description = product.get('description', '').replace('\xad', '')
                    self.summary = product.get('details', {}).get('summary', None)
                    self.unit_size = product.get('unitSize', None)
                    self.category = product.get('categoryName', None)
                    self.is_available = product.get('availability', {}).get('orderable', False)
                    priceLabel = product.get('priceLabel', {})
                    self.price_current = priceLabel.get('now', None)
                    self.price_previous = priceLabel.get('was', None)
                    self.is_discounted = 'discount' in product
            elif lane['type'] == 'StoryLane':
                for item in lane['_embedded']['items']:
                    for section in item['_embedded']['sections']:
                        for content in section['_embedded']['content']:
                            if 'features' in content:
                                self.features = content['features']
                            if 'text' in content and \
                               'body' in content['text'] and \
                               'Eiwitten' in content['text']['body']:
                                self.nutrition = _parse_nutrition(content['text']['body'])
                            if 'text' in content and \
                               'body' in content['text'] and \
                               'Ingrediënten:' in content['text']['body']:
                                self.ingredients = _parse_ingredients(content['text']['body'])
                            if 'text' in content and \
                               'body' in content['text'] and \
                               'Bevat:' in content['text']['body']:
                                self.allergy = _parse_allergy(content['text']['body'])

class ProductNotFoundException(Exception):
    def __init__(self, url):
        Exception.__init__(self, 'Product with URL {} could not be found'.format(url))
        self.url = url
