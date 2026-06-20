# LoveBonito 商品图片爬虫

爬取 LoveBonito（新加坡电商品牌）商品详情页轮播主图，支持 Cloudflare 反爬绕过、并发下载、断点续传。

## 技术栈

- Python + requests + Playwright
- Cloudflare 反爬绕过（Playwright 模拟浏览器获取 Cookie）
- 多线程并发下载（ThreadPoolExecutor）
- 断点续传（JSON 进度管理）

## 功能特点

- ✅ **Cloudflare 绕过**：Playwright 模拟浏览器获取合法 Cookie，突破 Cloudflare 防护
- ✅ **商品数据采集**：抓取商品标题、价格、SKU、轮播图等详细信息
- ✅ **并发下载**：多线程同时下载图片，提高采集效率
- ✅ **断点续传**：中断后重新运行自动跳过已完成商品
- ✅ **代理支持**：可配置 SOCKS5/HTTP 代理
- ✅ **日志记录**：控制台 + 文件双日志

## 项目结构

```
lovebonito_crawler/
├── lovebonito_crawler.py  # 主爬虫程序
├── config.py              # 配置文件
├── check_source.py        # 数据校验工具
├── requirements.txt       # 依赖清单
├── images/                # 下载的图片
└── progress.json          # 断点续传进度
```

## 使用方法

```bash
# 安装依赖
pip install -r requirements.txt
playwright install chromium

# 运行爬虫
python lovebonito_crawler.py
```

运行前可根据需要修改 `config.py`：
- `PROXY`：代理地址（如 `socks5://127.0.0.1:7892`）
- `REQUEST_DELAY`：请求间隔（秒）
- `CONCURRENCY`：并发下载线程数

## 反爬策略

- **Cloudflare 绕过**：Playwright 无头浏览器 + Cookie 复用
- **UA 轮换**：模拟不同浏览器指纹
- **请求延时随机化**：避免触发频率限制
- **代理 IP 支持**：配合 VPN 或代理池使用

## 相关项目

- [uniqlo_spider](https://github.com/wish9986/uniqlo_spider) — 优衣库国际官网商品图片爬虫
- [bilibili_popular_downloader](https://github.com/wish9986/bilibili_popular_downloader) — B站综合热门视频下载器
- [netease_music_crawler](https://github.com/wish9986/netease_music_crawler) — 网易云音乐热歌榜爬虫
