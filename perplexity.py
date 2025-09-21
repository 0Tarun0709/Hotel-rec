#!/usr/bin/env python3
"""
Unified Hotel Search Agent
==========================

A comprehensive hotel search agent that combines:
🔍 Serper API Search | 🕷️ Advanced Web Scraping | 💰 Price | 📍 Location | ⭐ Rating | 📝 Reviews

Features:
- Primary: Serper API for accurate, fast results
- Fallback: Advanced web scraping with Selenium (Booking.com, Google Hotels, Hotels.com)
- Anti-detection mechanisms
- Multiple export formats (JSON, CSV)
- Comprehensive hotel data extraction

Usage Priority:
1. Serper API (if API key provided)
2. Advanced web scraping with Selenium
3. Basic web scraping fallback
"""

import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import random
from urllib.parse import urlencode
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
import logging
from datetime import datetime
from typing import Dict, List, Optional, Union

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UnifiedHotelSearchAgent:
    """Unified hotel search agent with Serper API and web scraping capabilities"""

    def __init__(self, serper_api_key: Optional[str] = None, use_selenium=True, headless=True, proxy_list=None):
        """
        Initialize the unified hotel search agent

        Args:
            serper_api_key: Your Serper API key from serper.dev
            use_selenium: Whether to use Selenium for advanced web scraping
            headless: Whether to run Selenium in headless mode
            proxy_list: List of proxy servers to use
        """
        self.serper_api_key = serper_api_key
        self.use_selenium = use_selenium
        self.headless = headless
        self.proxy_list = proxy_list or []
        self.session = requests.Session()
        self.driver = None

        # Standard headers to avoid detection
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'DNT': '1'
        }
        self.session.headers.update(self.headers)

        if self.use_selenium:
            self.setup_selenium()

    def setup_selenium(self):
        """Setup Selenium WebDriver with anti-detection features"""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless")

        # Anti-detection options
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

        # Add proxy if available
        if self.proxy_list:
            proxy = random.choice(self.proxy_list)
            chrome_options.add_argument(f'--proxy-server={proxy}')

        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            # Execute script to hide webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        except Exception as e:
            logger.error(f"Failed to setup Selenium: {e}")
            self.use_selenium = False

    def get_random_delay(self, min_delay=1, max_delay=3):
        """Get random delay to avoid detection"""
        return random.uniform(min_delay, max_delay)

    def make_request(self, url, use_selenium=None):
        """Make HTTP request with error handling"""
        if use_selenium is None:
            use_selenium = self.use_selenium

        try:
            if use_selenium and self.driver:
                self.driver.get(url)
                time.sleep(self.get_random_delay())
                return self.driver.page_source
            else:
                response = self.session.get(url, headers=self.headers, timeout=10)
                response.raise_for_status()
                return response.text
        except Exception as e:
            logger.error(f"Request failed for {url}: {e}")
            return None

    def search_hotels_serper(self, location: str, check_in: Optional[str] = None, 
                           check_out: Optional[str] = None, max_results: int = 20) -> List[Dict]:
        """
        Search for hotels using Serper API (Primary method)

        Args:
            location: The destination/location to search for hotels
            check_in: Check-in date (YYYY-MM-DD format) - optional
            check_out: Check-out date (YYYY-MM-DD format) - optional  
            max_results: Maximum number of results to return

        Returns:
            List of hotel dictionaries with details
        """
        if not self.serper_api_key:
            logger.warning("No Serper API key provided, skipping Serper search")
            return []

        try:
            # Use Places API to search for hotels
            query = f"hotels in {location}"
            if check_in and check_out:
                query += f" {check_in} to {check_out}"

            url = "https://google.serper.dev/places"

            payload = {
                "q": query,
                "num": min(max_results, 20)  # Serper has limits
            }

            headers = {
                'X-API-KEY': self.serper_api_key,
                'Content-Type': 'application/json'
            }

            logger.info(f"🔍 Searching hotels via Serper API for: {query}")
            response = self.session.post(url, json=payload, headers=headers)

            if response.status_code == 200:
                data = response.json()
                hotels = []

                if 'places' in data:
                    for place in data['places']:
                        # Filter for accommodations/hotels
                        category = place.get('category', '').lower()
                        title = place.get('title', '').lower()

                        if any(keyword in category or keyword in title for keyword in 
                              ['hotel', 'accommodation', 'resort', 'inn', 'lodge', 'motel', 'b&b']):

                            hotel_info = {
                                'source': 'Serper API',
                                'name': place.get('title'),
                                'location': place.get('address'),
                                'rating': place.get('rating'),
                                'reviews': f"{place.get('ratingCount', '')} reviews" if place.get('ratingCount') else '',
                                'price': place.get('priceLevel'),
                                'type': place.get('category'),
                                'phone': place.get('phoneNumber'),
                                'website': place.get('website'),
                                'latitude': place.get('latitude'),
                                'longitude': place.get('longitude'),
                                'amenities': '',  # Not available in Serper
                                'cancellation': '',  # Not available in Serper
                                'link': place.get('website', ''),
                                'image': '',  # Not available in Serper
                                'search_dates': f"{check_in} to {check_out}" if check_in and check_out else None
                            }
                            hotels.append(hotel_info)

                logger.info(f"✅ Found {len(hotels)} hotels via Serper API")
                return hotels[:max_results]

            else:
                logger.error(f"❌ Serper API request failed with status code: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return []

        except Exception as e:
            logger.error(f"❌ Error searching hotels via Serper API: {str(e)}")
            return []

    def scrape_booking_com(self, location, checkin_date="2025-01-15", checkout_date="2025-01-16", adults=2):
        """Scrape hotels from Booking.com using advanced Selenium"""
        logger.info(f"🕷️ Scraping Booking.com for {location}")

        # Booking.com search URL
        base_url = "https://www.booking.com/searchresults.html"
        params = {
            'ss': location,
            'checkin': checkin_date,
            'checkout': checkout_date,
            'group_adults': adults,
            'no_rooms': 1,
            'group_children': 0
        }

        url = f"{base_url}?{urlencode(params)}"
        html_content = self.make_request(url)

        if not html_content:
            return []

        soup = BeautifulSoup(html_content, 'html.parser')
        hotels = []

        # Find hotel cards
        hotel_cards = soup.find_all('div', {'data-testid': 'property-card'})
        
        for card in hotel_cards:
            try:
                hotel_data = {
                    'source': 'Booking.com',
                    'name': self.safe_extract(card, 'div[data-testid="title"]'),
                    'location': self.safe_extract(card, 'span[data-testid="address"], .hp_address_subtitle'),
                    'price': self.safe_extract(card, '[data-testid="price-and-discounted-price"]'),
                    'rating': self.safe_extract(card, '[data-testid="review-score"]', lambda x: x.split('\n')[0] if '\n' in x else x),
                    'reviews': self.safe_extract(card, '[data-testid="review-score"]', lambda x: x.split('\n')[-1] if '\n' in x else ''),
                    'link': self.safe_extract(card, 'a[data-testid="title-link"]', lambda x: x.get('href', '') if x else '', is_attribute=True),
                    'image': self.safe_extract(card, '[data-testid="image"]', lambda x: x.get('src', '') if x else '', is_attribute=True),
                    'type': 'Hotel',
                    'amenities': '',
                    'cancellation': '',
                    'phone': '',
                    'website': '',
                    'latitude': '',
                    'longitude': '',
                    'search_dates': f"{checkin_date} to {checkout_date}"
                }

                if hotel_data['name']:
                    hotels.append(hotel_data)

            except Exception as e:
                logger.warning(f"Error parsing Booking.com hotel card: {e}")
                continue

        logger.info(f"✅ Found {len(hotels)} hotels on Booking.com")
        return hotels

    def scrape_google_hotels(self, location, checkin_date="2025-01-15", checkout_date="2025-01-16", adults=2):
        """Scrape hotels from Google Hotels using advanced Selenium"""
        logger.info(f"🕷️ Scraping Google Hotels for {location}")

        # Google Hotels search URL
        base_url = "https://www.google.com/travel/hotels"
        params = {
            'q': f'hotels in {location}',
            'g2lb': '2502548,2503771,2503781,4258168,4270442,4284970,4291517,4597339,4757164,4814050,4850738,4864715,4899571,4920132,4924070,4956976,4985749,4989467,4990494,5021017,5047018,5060977,5065659,5087254,5092682,5105130,5123889',
            'hl': 'en',
            'gl': 'us',
            'cs': '1'
        }

        url = f"{base_url}?{urlencode(params)}"
        html_content = self.make_request(url, use_selenium=True)

        if not html_content:
            return []

        soup = BeautifulSoup(html_content, 'html.parser')
        hotels = []

        # Google Hotels selectors
        hotel_cards = soup.find_all('div', class_='BcKagd') or soup.find_all('div', {'data-ved': True})
        
        for card in hotel_cards:
            try:
                
                hotel_data = {
                    'source': 'Google Hotels',
                    'name': self.safe_extract(card, 'h2.BgYkof, h3, .BgYkof'),
                    'location': self.safe_extract(card, '.K3yZ2c, .address, div[jsaction] > div:nth-child(2)'),
                    'price': self.safe_extract(card, '.qQOQpe.prxS3d, .price'),
                    'rating': self.safe_extract(card, '.KFi5wf.lA0BZ, .rating'),
                    'reviews': self.safe_extract(card, '.jdzyld.XLC8M, .review-count'),
                    'type': self.safe_extract(card, '.CFH2De, .hotel-type'),
                    'amenities': '',
                    'cancellation': '',
                    'link': self.safe_extract(card, 'a', lambda x: x.get('href', '') if x else '', is_attribute=True),
                    'image': self.safe_extract(card, 'img', lambda x: x.get('src', '') if x else '', is_attribute=True),
                    'phone': '',
                    'website': '',
                    'latitude': '',
                    'longitude': '',
                    'search_dates': f"{checkin_date} to {checkout_date}"
                }

                if hotel_data['name']:
                    hotels.append(hotel_data)

            except Exception as e:
                logger.warning(f"Error parsing Google hotel card: {e}")
                continue

        logger.info(f"✅ Found {len(hotels)} hotels on Google Hotels")
        return hotels



    def safe_extract(self, soup_element, selector, transform=None, is_attribute=False):
        """Safely extract text or attribute from soup element"""
        try:
            element = soup_element.select_one(selector)
            if not element:
                return ''

            if is_attribute:
                return transform(element) if transform else ''

            text = element.get_text(strip=True)
            return transform(text) if transform else text
        except Exception:
            return ''

    def scrape_web_fallback(self, location: str, check_in: Optional[str] = None, 
                          check_out: Optional[str] = None, max_results: int = 20) -> List[Dict]:
        """
        Basic web scraping fallback (when Selenium is not available)
        """
        try:
            base_url = "https://www.google.com/travel/hotels"
            params = {
                'q': f'{location} hotels',
                'hl': 'en',
                'gl': 'us'
            }

            if check_in and check_out:
                params.update({
                    'checkin': check_in,
                    'checkout': check_out
                })

            logger.info(f"🕷️ Basic web scraping for: {location}")

            time.sleep(random.uniform(1, 3))
            response = self.session.get(base_url, params=params, timeout=30)

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                hotels = []

                hotel_selectors = [
                    'div[data-result-index]',
                    '.BgYkof',
                    '.PVOOXe',
                    '[role="listitem"]'
                ]

                hotel_elements = []
                for selector in hotel_selectors:
                    elements = soup.select(selector)
                    if elements:
                        hotel_elements = elements
                        break

                for i, element in enumerate(hotel_elements[:max_results]):
                    try:
                        name = None
                        name_selectors = ['h2', '.BgYkof', 'h3', '[data-value="name"]']
                        for sel in name_selectors:
                            name_elem = element.select_one(sel)
                            if name_elem and name_elem.text.strip():
                                name = name_elem.text.strip()
                                break

                        rating = None
                        rating_selectors = ['.KFi5wf', '.BWUbmf', '[data-value="rating"]']
                        for sel in rating_selectors:
                            rating_elem = element.select_one(sel)
                            if rating_elem and rating_elem.text.strip():
                                try:
                                    rating = float(rating_elem.text.strip())
                                except:
                                    pass
                                break

                        price = None
                        price_selectors = ['.qQOQpe', '.YQIgUd', '.prxS3d', '[data-value="price"]']
                        for sel in price_selectors:
                            price_elem = element.select_one(sel)
                            if price_elem and price_elem.text.strip():
                                price = price_elem.text.strip()
                                break

                        if name:
                            hotel_info = {
                                'source': 'Web Scraping Fallback',
                                'name': name,
                                'rating': rating,
                                'price': price,
                                'location': None,
                                'phone': None,
                                'website': None,
                                'reviews': '',
                                'type': '',
                                'amenities': '',
                                'cancellation': '',
                                'link': '',
                                'image': '',
                                'latitude': '',
                                'longitude': '',
                                'search_dates': f"{check_in} to {check_out}" if check_in and check_out else None
                            }
                            hotels.append(hotel_info)

                    except Exception as e:
                        logger.warning(f"Error extracting hotel {i}: {str(e)}")
                        continue

                logger.info(f"✅ Found {len(hotels)} hotels via basic web scraping")
                return hotels

        except Exception as e:
            logger.error(f"❌ Error in basic web scraping: {str(e)}")
            return []

    def search_hotels(self, location: str, check_in: Optional[str] = None, 
                     check_out: Optional[str] = None, adults: int = 2, max_results: int = 20,
                     search_methods: List[str] = None) -> List[Dict]:
        """
        Main method to search for hotels using multiple methods

        Args:
            location: The destination/location to search for hotels
            check_in: Check-in date (YYYY-MM-DD format) - optional
            check_out: Check-out date (YYYY-MM-DD format) - optional
            adults: Number of adults
            max_results: Maximum number of results to return
            search_methods: List of methods to use ['serper', 'advanced_scraping', 'basic_scraping']

        Returns:
            List of hotel dictionaries with details
        """
        logger.info(f"🔍 Starting hotel search for {location}")

        # Default search methods in priority order
        if search_methods is None:
            search_methods = ['serper', 'advanced_scraping', 'basic_scraping']

        # Validate dates if provided
        if check_in and check_out:
            try:
                checkin_date = datetime.strptime(check_in, '%Y-%m-%d')
                checkout_date = datetime.strptime(check_out, '%Y-%m-%d')

                if checkin_date >= checkout_date:
                    logger.error("❌ Check-in date must be before check-out date")
                    return []

                if checkin_date < datetime.now():
                    logger.warning("⚠️ Check-in date is in the past")

            except ValueError:
                logger.error("❌ Invalid date format. Use YYYY-MM-DD format")
                return []

        all_hotels = []

        # Try each search method in priority order
        for method in search_methods:
            hotels = []
            
            if method == 'serper' and self.serper_api_key:
                logger.info("🔍 Trying Serper API...")
                hotels = self.search_hotels_serper(location, check_in, check_out, max_results)
                
            elif method == 'advanced_scraping' and self.use_selenium:
                logger.info("🕷️ Trying advanced web scraping...")
                # Scrape from multiple platforms
                platforms = [
                    self.scrape_google_hotels,
                    self.scrape_booking_com,

                ]
                
                for platform_func in platforms:
                    try:
                        platform_hotels = platform_func(location, check_in or "2025-01-15", 
                                                      check_out or "2025-01-16", adults)
                        hotels.extend(platform_hotels)
                        
                        # Add delay between platforms
                        time.sleep(self.get_random_delay(2, 5))
                        
                        if len(hotels) >= max_results:
                            break
                            
                    except Exception as e:
                        logger.error(f"❌ Error in platform scraping: {e}")
                        continue
                        
            elif method == 'basic_scraping':
                logger.info("🕷️ Trying basic web scraping fallback...")
                hotels = self.scrape_web_fallback(location, check_in, check_out, max_results)

            # Add unique hotels (avoid duplicates)
            existing_names = {hotel.get('name', '').lower() for hotel in all_hotels}
            for hotel in hotels:
                if hotel.get('name', '').lower() not in existing_names:
                    all_hotels.append(hotel)
                    existing_names.add(hotel.get('name', '').lower())
                    
                if len(all_hotels) >= max_results:
                    break

            # If we have enough results, stop trying other methods
            if len(all_hotels) >= max_results // 2:  # Stop if we have reasonable results
                break

        return all_hotels[:max_results]

    def save_to_csv(self, hotels, filename=None):
        """Save hotel data to CSV"""
        if not hotels:
            logger.warning("⚠️ No hotels to save")
            return

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f'unified_hotels_{timestamp}.csv'

        fieldnames = ['source', 'name', 'location', 'price', 'rating', 'reviews', 'type', 
                     'amenities', 'cancellation', 'phone', 'website', 'link', 'image', 
                     'latitude', 'longitude', 'search_dates']

        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for hotel in hotels:
                # Ensure all fields are present
                for field in fieldnames:
                    if field not in hotel:
                        hotel[field] = ''
                writer.writerow(hotel)

        logger.info(f"💾 Saved {len(hotels)} hotels to {filename}")

    def save_to_json(self, hotels, filename=None):
        """Save hotel data to JSON"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f'unified_hotels_{timestamp}.json'

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(hotels, f, indent=2, ensure_ascii=False)

        logger.info(f"💾 Saved {len(hotels)} hotels to {filename}")

    def print_results(self, hotels: List[Dict]):
        """Print hotel search results in a formatted way"""
        if not hotels:
            print("❌ No hotels found.")
            return

        print(f"\n{'='*80}")
        print(f"🏨 FOUND {len(hotels)} HOTEL(S)")
        print(f"{'='*80}")

        for i, hotel in enumerate(hotels, 1):
            print(f"\n{i}. {hotel.get('name', 'Unknown Hotel')}")
            print(f"   {'='*50}")

            if hotel.get('location'):
                print(f"   📍 Address: {hotel['location']}")

            if hotel.get('rating'):
                rating_str = f"⭐ Rating: {hotel['rating']}"
                if hotel.get('reviews'):
                    rating_str += f" ({hotel['reviews']})"
                print(f"   {rating_str}")

            if hotel.get('price'):
                print(f"   💰 Price: {hotel['price']}")

            if hotel.get('type'):
                print(f"   🏨 Type: {hotel['type']}")

            if hotel.get('phone'):
                print(f"   📞 Phone: {hotel['phone']}")

            if hotel.get('website'):
                print(f"   🌐 Website: {hotel['website']}")

            if hotel.get('amenities'):
                print(f"   🎯 Amenities: {hotel['amenities']}")

            if hotel.get('cancellation'):
                print(f"   ❌ Cancellation: {hotel['cancellation']}")

            if hotel.get('search_dates'):
                print(f"   📅 Dates: {hotel['search_dates']}")

            print(f"   📊 Source: {hotel.get('source', 'Unknown')}")

    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
        self.session.close()

import os
# Example usage function
def main():
    """Example usage of the Unified Hotel Search Agent"""

    # Configuration
    # SERPER_API_KEY = '3cda1a5766172a9b299e0cfba213de5bb05e2c94'  # Replace with your actual API key
    SERPER_API_KEY = os.getenv("SERPER_API_KEY",'YOUR_SERPER_API_KEY_HERE')  # Replace with your actual API key

    
    location = "Hyderabad"
    check_in = "2025-11-15"
    check_out = "2025-11-25" 
    adults = 2
    max_results = 15

    # Optional proxy list
    proxy_list = [
        # "http://proxy1:port",
        # "http://proxy2:port"
    ]

    # Initialize the unified search agent
    agent = UnifiedHotelSearchAgent(
        serper_api_key=SERPER_API_KEY if SERPER_API_KEY != "YOUR_SERPER_API_KEY_HERE" else None,
        use_selenium=True,
        headless=True,
        proxy_list=proxy_list
    )

    try:
        logger.info(f"🚀 Starting unified hotel search for {location}")

        # Search using all available methods
        hotels = agent.search_hotels(
            location=location,
            check_in=check_in,
            check_out=check_out,
            adults=adults,
            max_results=max_results,
            search_methods=['serper', 'advanced_scraping', 'basic_scraping']  # Try all methods
        )

        if hotels:
            # Print results
            agent.print_results(hotels)

            # Save results
            agent.save_to_csv(hotels, f'unified_hotels_{location.lower().replace(" ", "_")}.csv')
            agent.save_to_json(hotels, f'unified_hotels_{location.lower().replace(" ", "_")}.json')

            # Print summary
            print(f"\n📊 UNIFIED HOTEL SEARCH SUMMARY")
            print(f"{'='*60}")
            print(f"🏙️  Location: {location}")
            print(f"📅 Check-in: {check_in}")
            print(f"📅 Check-out: {check_out}")
            print(f"👥 Adults: {adults}")
            print(f"🏨 Total Hotels Found: {len(hotels)}")

            # Group by source
            sources = {}
            for hotel in hotels:
                source = hotel.get('source', 'Unknown')
                sources[source] = sources.get(source, 0) + 1

            print(f"\n📋 BREAKDOWN BY SOURCE:")
            for source, count in sources.items():
                print(f"   {source}: {count} hotels")

        else:
            print("❌ No hotels found. Try adjusting your search parameters.")

    finally:
        # Clean up
        agent.cleanup()

if __name__ == "__main__":
    main()