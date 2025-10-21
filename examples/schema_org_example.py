#!/usr/bin/env python3
"""
Example script demonstrating how to extract schema.org data from AH product pages.

This example shows multiple approaches:
1. Direct request (may be blocked by anti-bot protection)
2. Using Selenium with a headless browser (more reliable but requires selenium and a browser driver)

Requirements:
    pip install appiepy
    pip install selenium  # Optional, for the Selenium approach
"""

import json
from appiepy import get_schema_org_data


def example_direct_request():
    """
    Example 1: Direct request approach

    Note: This may fail with 403 Forbidden due to anti-bot protection.
    """
    print("=" * 60)
    print("Example 1: Direct Request (may be blocked)")
    print("=" * 60)

    product_url = '/producten/product/wi51768/ah-boerenkool'

    try:
        schema_data = get_schema_org_data(product_url)

        print(f"\nFound {len(schema_data)} schema.org data block(s)\n")

        for i, data in enumerate(schema_data, 1):
            print(f"--- Schema.org Block {i} ---")
            print(f"Type: {data.get('@type', 'Unknown')}")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            print()

    except Exception as e:
        print(f"\nError: {type(e).__name__}: {e}")
        print("\nThis is likely due to anti-bot protection.")
        print("Try the Selenium approach (example_selenium_request) instead.")


def example_selenium_request():
    """
    Example 2: Using Selenium with a real browser

    This approach is more reliable as it uses a real browser instance.

    Requirements:
        pip install selenium
        Install ChromeDriver or use webdriver-manager:
        pip install webdriver-manager
    """
    print("\n" + "=" * 60)
    print("Example 2: Selenium Approach (bypasses bot protection)")
    print("=" * 60)

    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.common.by import By
        import re

        # Optional: Use webdriver-manager for automatic driver management
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            service = Service(ChromeDriverManager().install())
        except ImportError:
            service = None  # Use system ChromeDriver

        # Configure Chrome options
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Run in background
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # Create driver
        if service:
            driver = webdriver.Chrome(service=service, options=chrome_options)
        else:
            driver = webdriver.Chrome(options=chrome_options)

        try:
            # Visit the page
            product_url = 'https://www.ah.nl/producten/product/wi51768/ah-boerenkool'
            print(f"\nFetching: {product_url}")
            driver.get(product_url)

            # Wait for page to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            # Get page source
            html_content = driver.page_source

            # Extract JSON-LD data
            pattern = r'<script\s+type=["\']application/ld\+json["\']\s*>(.*?)</script>'
            matches = re.findall(pattern, html_content, re.DOTALL | re.IGNORECASE)

            schema_data = []
            for match in matches:
                try:
                    data = json.loads(match.strip())
                    schema_data.append(data)
                except json.JSONDecodeError:
                    continue

            print(f"\nFound {len(schema_data)} schema.org data block(s)\n")

            for i, data in enumerate(schema_data, 1):
                print(f"--- Schema.org Block {i} ---")
                print(f"Type: {data.get('@type', 'Unknown')}")

                # Print product-specific information if available
                if data.get('@type') == 'Product':
                    print(f"Name: {data.get('name', 'N/A')}")
                    print(f"Brand: {data.get('brand', {}).get('name', 'N/A')}")
                    if 'offers' in data:
                        print(f"Price: {data['offers'].get('price', 'N/A')} {data['offers'].get('priceCurrency', '')}")

                print("\nFull data:")
                print(json.dumps(data, indent=2, ensure_ascii=False)[:500] + "...")
                print()

        finally:
            driver.quit()

    except ImportError as e:
        print(f"\nSelenium not installed: {e}")
        print("\nTo use this approach, install selenium:")
        print("  pip install selenium webdriver-manager")
    except Exception as e:
        print(f"\nError: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()


def example_with_custom_session():
    """
    Example 3: Using a custom requests session with cookies

    You can extract cookies from a real browser session and use them.
    """
    print("\n" + "=" * 60)
    print("Example 3: Custom Session with Cookies")
    print("=" * 60)

    import requests

    # Create a custom session
    session = requests.Session()

    # Add custom headers
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'nl-NL,nl;q=0.9',
    })

    # Add cookies from your browser if needed
    # session.cookies.set('cookie_name', 'cookie_value', domain='ah.nl')

    product_url = '/producten/product/wi51768/ah-boerenkool'

    try:
        schema_data = get_schema_org_data(product_url, session=session)
        print(f"\nFound {len(schema_data)} schema.org data block(s)\n")

        for i, data in enumerate(schema_data, 1):
            print(f"Schema.org Block {i}: Type = {data.get('@type', 'Unknown')}")

    except Exception as e:
        print(f"\nError: {type(e).__name__}: {e}")


if __name__ == '__main__':
    # Try the direct approach first
    example_direct_request()

    # If direct approach fails, try Selenium
    print("\n\nNOTE: If the direct approach failed due to bot protection,")
    print("uncomment the line below to try the Selenium approach:\n")
    print("# example_selenium_request()")

    # Uncomment to run:
    # example_selenium_request()

    # Or try with custom session:
    # example_with_custom_session()
