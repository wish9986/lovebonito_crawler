import requests
from lxml import html
import re
import json
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import urllib.parse

# 配置
BASE_URL = "https://www.lovebonito.com"
CATEGORY_URL = "https://www.lovebonito.com/intl/shop-all/shop-by-style/the-new-classics?stock.is_in_stock=true"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"

# 测试A：直接请求分类页 HTML
def test_a():
    print("\n=== 测试A：直接请求分类页 HTML ===")
    try:
        response = requests.get(CATEGORY_URL, headers={"User-Agent": USER_AGENT})
        print(f"状态码: {response.status_code}")
        print(f"响应长度: {len(response.text)}")
        
        # 检查商品链接特征
        product_indicators = [
            'data-testid="image-link"',
            '/products/',
            '/product/',
            'product-card',
            'product-item'
        ]
        
        found_indicators = []
        for indicator in product_indicators:
            if indicator in response.text:
                found_indicators.append(indicator)
        
        print(f"包含的特征字符串: {found_indicators if found_indicators else '无'}")
        return response.text
    except Exception as e:
        print(f"请求失败: {str(e)}")
        return None

# 测试B：商品容器检测
def test_b(html_content):
    print("\n=== 测试B：商品容器检测 ===")
    if not html_content:
        print("HTML内容为空，跳过测试")
        return
    
    tree = html.fromstring(html_content)
    
    # 用户提供的XPath
    user_xpath = '//a[@data-testid="image-link"]/@href'
    try:
        user_results = tree.xpath(user_xpath)
        print(f"用户XPath检测结果: 找到 {len(user_results)} 个链接")
    except Exception as e:
        print(f"用户XPath检测失败: {str(e)}")
    
    # 自动检测常见容器
    auto_xpaths = [
        '//[@data-product-id]',
        '//*[contains(@class, "product-card")]',
        '//*[contains(@class, "product-item")]',
        'a[contains(@href, "/product/")]',
        'a[contains(@href, "/products/")]',
        '//*[contains(@class, "product")]'
    ]
    
    auto_results = {}
    for xpath in auto_xpaths:
        try:
            count = len(tree.xpath(xpath))
            if count > 0:
                auto_results[xpath] = count
        except:
            continue
    
    print("自动检测结果:")
    for xpath, count in auto_results.items():
        print(f"  {xpath}: {count} 个")

# 测试C：Selenium完全渲染后验证
def test_c():
    print("\n=== 测试C：Selenium完全渲染后验证 ===")
    try:
        options = Options()
        options.add_argument("--headless")
        options.add_argument(f"user-agent={USER_AGENT}")
        driver = webdriver.Chrome(options=options)
        driver.get(CATEGORY_URL)
        
        # 等待页面加载
        time.sleep(5)
        
        # 检查商品链接特征
        product_indicators = [
            'data-testid="image-link"',
            '/products/',
            '/product/',
            'product-card',
            'product-item'
        ]
        
        found_indicators = []
        for indicator in product_indicators:
            if indicator in driver.page_source:
                found_indicators.append(indicator)
        
        print(f"渲染后包含的特征字符串: {found_indicators if found_indicators else '无'}")
        driver.quit()
        return True
    except Exception as e:
        print(f"Selenium测试失败: {str(e)}")
        return False

# 测试D：探测潜在API端点
def test_d():
    print("\n=== 测试D：探测潜在API端点 ===")
    
    # Shopify端点
    shopify_endpoints = [
        "/collections/the-new-classics/products.json",
        "/products.json",
        "/collections.json",
        "/collections/the-new-classics?view=json",
        "/collections/the-new-classics?format=json"
    ]
    
    # WooCommerce端点
    woocommerce_endpoints = [
        "/wp-json/wc/v3/products",
        "/wp-json/wc/v3/products?per_page=1",
        "/wp-json/wc/v2/products"
    ]
    
    # Magento端点
    magento_endpoints = [
        "/rest/V1/products",
        "/rest/V1/products?searchCriteria[pageSize]=1",
        "/rest/default/V1/products"
    ]
    
    # 通用端点
    common_endpoints = [
        "/api/products"
    ]
    
    all_endpoints = shopify_endpoints + woocommerce_endpoints + magento_endpoints + common_endpoints
    
    working_apis = []
    
    for endpoint in all_endpoints:
        url = BASE_URL + endpoint
        try:
            response = requests.get(url, headers={"User-Agent": USER_AGENT})
            if response.status_code == 200:
                content_type = response.headers.get('Content-Type', '')
                if 'json' in content_type:
                    try:
                        data = response.json()
                        if isinstance(data, dict) and any(key in data for key in ['products', 'items', 'data']):
                            working_apis.append((url, "JSON API"))
                    except:
                        pass
                elif 'graphql' in url:
                    working_apis.append((url, "GraphQL API"))
        except:
            continue
    
    # 检查GraphQL
    graphql_url = BASE_URL + "/graphql"
    try:
        response = requests.post(graphql_url, 
                              json={"query": "{__schema{types{name}}}"}, 
                              headers={"User-Agent": USER_AGENT})
        if response.status_code == 200:
            working_apis.append((graphql_url, "GraphQL"))
    except:
        pass
    
    print("可用的API端点:")
    for url, api_type in working_apis:
        print(f"  {api_type}: {url}")
    
    return working_apis

# 测试E：反爬检测
def test_e(html_content):
    print("\n=== 测试E：反爬检测 ===")
    if not html_content:
        print("HTML内容为空，无法检测反爬")
        return "未知"
    
    # 检查特征
    anti_crawl_indicators = {
        "Cloudflare挑战": ["__cf_chl", "challenge-platform", "cf-browser-verification"],
        "验证码关键词": ["captcha", "verify you are a human", "访问验证"],
        "限制状态码": [403, 503, 429]
    }
    
    detected_features = {}
    for category, indicators in anti_crawl_indicators.items():
        found = []
        for indicator in indicators:
            if category == "限制状态码":
                if any(str(indicator) in html_content for indicator in indicators):
                    found.append(indicator)
            else:
                if indicator in html_content:
                    found.append(indicator)
        if found:
            detected_features[category] = found
    
    # 确定风险等级
    if not detected_features:
        risk_level = "低（无特征）"
    elif "Cloudflare挑战" in detected_features or "限制状态码" in detected_features:
        risk_level = "高（明确拦截）"
    else:
        risk_level = "中（有延迟或限制）"
    
    print(f"反爬风险等级: {risk_level}")
    print("检测到的特征:")
    for category, features in detected_features.items():
        print(f"  {category}: {features}")
    
    return risk_level

# 主函数
def main():
    print("开始网站特征检测...")
    
    # 执行测试
    html_content = test_a()
    test_b(html_content)
    selenium_success = test_c()
    working_apis = test_d()
    risk_level = test_e(html_content)
    
    # 输出初步结论
    print("\n=== 初步结论 ===")
    if working_apis:
        print("推荐 API 策略")
    elif html_content and any(indicator in html_content for indicator in ['data-testid="image-link"', '/products/', '/product/']):
        print("可使用静态策略")
    elif selenium_success:
        print("必须使用动态策略")
    else:
        print("未找到有效数据来源，请检查网站")

if __name__ == "__main__":
    main()
