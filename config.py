# 网络配置
PROXY = None
REQUEST_DELAY = 1.5
REQUEST_TIMEOUT = 15

# 并发与重试配置
CONCURRENCY = 8
MAX_RETRIES = 3
MAX_CONSECUTIVE_FAILURES = 5
RETRY_BASE_DELAY = 1

# 图片配置
IMAGE_DIR = "images"
IMAGE_NAMING = "{handle}_{index}"

# 进度配置
PROGRESS_FILE = "progress.json"

# 网站配置
BASE_URL = "https://www.lovebonito.com"
CATEGORY_URL = "https://www.lovebonito.com/intl/shop-all/shop-by-style/the-new-classics?stock.is_in_stock=true"
