import requests
import json
import time
import os
import re
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
import threading
import logging
from pathlib import Path
from playwright.sync_api import sync_playwright
from lxml import html

# 配置区
BASE_URL = "https://www.lovebonito.com"
CATEGORY_URL = "https://www.lovebonito.com/intl/shop-all/shop-by-style/the-new-classics?stock.is_in_stock=true"
IMAGE_DIR = "./images"
MAX_PRODUCTS = None
REQUEST_DELAY = 2
WORKERS = 8
PROGRESS_FILE = "progress.json"
PROXY = "http://127.0.0.1:7892"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crawler.log'),
        logging.StreamHandler()
    ]
)

class LoveBonitoCrawler:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        
        if PROXY:
            self.session.proxies.update({
                'http': PROXY,
                'https': PROXY
            })
        
        Path(IMAGE_DIR).mkdir(parents=True, exist_ok=True)
        self.load_progress()
        self.product_queue = Queue()
        self.lock = threading.Lock()
    
    def load_progress(self):
        try:
            with open(PROGRESS_FILE, 'r') as f:
                self.progress = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.progress = {
                'completed_products': [],
                'completed_pages': [],
                'downloaded_images': []
            }
    
    def save_progress(self):
        with open(PROGRESS_FILE, 'w') as f:
            json.dump(self.progress, f, indent=2)
    
    def get_cloudflare_cookies(self):
        """使用Playwright获取Cloudflare Cookies"""
        logging.info("启动浏览器获取Cookies...")
        
        with sync_playwright() as p:
            browser_args = []
            if PROXY:
                browser_args.append(f"--proxy-server={PROXY}")
            
            browser = p.chromium.launch(headless=True, args=browser_args)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            
            page = context.new_page()
            
            try:
                page.goto(BASE_URL, wait_until="networkidle", timeout=60000)
                time.sleep(3)
                
                # 获取Cookies
                cookies = context.cookies()
                for cookie in cookies:
                    self.session.cookies.set(cookie['name'], cookie['value'])
                
                logging.info(f"成功获取 {len(cookies)} 个Cookies")
                
            except Exception as e:
                logging.error(f"获取Cookies失败: {str(e)}")
            finally:
                browser.close()
    
    def get_product_links(self, page_num=1):
        """获取分类页的商品链接"""
        url = f"{CATEGORY_URL}&page={page_num}" if page_num > 1 else CATEGORY_URL
        logging.info(f"获取商品链接: {url}")
        
        try:
            response = self.session.get(url, timeout=30)
            if response.status_code != 200:
                logging.error(f"请求失败: {response.status_code}")
                return []
            
            # 解析HTML
            tree = html.fromstring(response.content)
            
            # 使用你提供的XPath提取链接
            links = tree.xpath('//a[@data-testid="image-link"]/@href')
            
            # 如果XPath没有结果，尝试通用方法
            if not links:
                links = tree.xpath('//a[contains(@href, "/products/")]/@href')
            
            # 去重和补全URL
            full_links = []
            for link in set(links):
                if not link.startswith('http'):
                    link = urljoin(BASE_URL, link)
                full_links.append(link)
            
            return full_links
            
        except Exception as e:
            logging.error(f"获取商品链接失败: {str(e)}")
            return []
    
    def get_product_images(self, product_url):
        """获取商品详情页的图片"""
        try:
            response = self.session.get(product_url, timeout=30)
            if response.status_code != 200:
                return []
            
            tree = html.fromstring(response.content)
            
            # 使用你提供的XPath提取图片
            images = tree.xpath('//img[@data-testid="lb-image"]/@src')
            
            # 如果XPath没有结果，尝试通用方法
            if not images:
                images = tree.xpath('//img[contains(@src, "cdn.shopify.com") or contains(@src, "lovebonito.com")]/@src')
            
            return images
            
        except Exception as e:
            logging.error(f"获取商品图片失败: {str(e)}")
            return []
    
    def download_image(self, image_url, product_handle, index):
        """下载单个图片"""
        try:
            # 清洗URL获取最高分辨率
            # Shopify CDN图片可以通过修改URL参数获取不同尺寸
            if '?' in image_url:
                base_url = image_url.split('?')[0]
                image_url = f"{base_url}?width=2048&height=2048"
            else:
                # 如果没有查询参数，直接添加
                image_url = f"{image_url}?width=2048&height=2048"
            
            file_path = os.path.join(IMAGE_DIR, f"{product_handle}_{index}.jpg")
            
            if file_path in self.progress['downloaded_images']:
                return
            
            response = self.session.get(image_url, timeout=30)
            response.raise_for_status()
            
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            with self.lock:
                self.progress['downloaded_images'].append(file_path)
                self.save_progress()
            
            logging.info(f"下载图片: {file_path}")
            
        except Exception as e:
            logging.error(f"下载图片失败: {str(e)}")
    
    def process_product(self, product_url):
        """处理单个商品"""
        try:
            # 从URL提取handle
            product_handle = urlparse(product_url).path.split('/')[-1]
            
            if product_handle in self.progress['completed_products']:
                return
            
            # 获取商品图片
            images = self.get_product_images(product_url)
            
            # 下载图片
            if images:
                with ThreadPoolExecutor(max_workers=WORKERS) as executor:
                    for index, image_url in enumerate(images):
                        executor.submit(self.download_image, image_url, product_handle, index)
            
            # 标记商品已完成
            with self.lock:
                self.progress['completed_products'].append(product_handle)
                self.save_progress()
            
            logging.info(f"处理商品完成: {product_handle}")
            
        except Exception as e:
            logging.error(f"处理商品失败: {str(e)}")
    
    def run(self):
        """运行爬虫"""
        try:
            # 1. 获取Cloudflare Cookies
            self.get_cloudflare_cookies()
            
            logging.info("开始爬取商品列表...")
            page_num = 1
            has_more = True
            
            while has_more:
                # 2. 获取商品链接
                links = self.get_product_links(page_num)
                
                if not links:
                    logging.info("没有找到更多商品")
                    break
                
                logging.info(f"第 {page_num} 页找到 {len(links)} 个商品")
                
                # 3. 处理每个商品
                new_products_count = 0
                for link in links:
                    product_handle = urlparse(link).path.split('/')[-1]
                    if product_handle not in self.progress['completed_products']:
                        if MAX_PRODUCTS and len(self.progress['completed_products']) >= MAX_PRODUCTS:
                            has_more = False
                            break
                        self.process_product(link)
                        new_products_count += 1
                
                if new_products_count == 0:
                    has_more = False
                else:
                    page_num += 1
                
                time.sleep(REQUEST_DELAY)
            
            logging.info("爬取完成！")
            
        except KeyboardInterrupt:
            logging.info("用户中断，正在保存进度...")
            self.save_progress()
        except Exception as e:
            logging.error(f"运行出错: {str(e)}")
            self.save_progress()

if __name__ == "__main__":
    crawler = LoveBonitoCrawler()
    crawler.run()
