import json
import os
import datetime
from playwright.sync_api import sync_playwright


def xiaohongshu_search(keyword):
    # 确保登录状态文件在当前目录
    state_file = "xiaohongshu_state.json"
    state_file_path = os.path.join(os.getcwd(), state_file)

    if not os.path.exists(state_file_path):
        print(f"登录状态文件不存在: {state_file_path}")
        print("请先运行登录脚本获取登录状态")
        return

    print(f"正在加载登录状态文件: {state_file_path}")

    # 创建数据目录
    os.makedirs("data", exist_ok=True)

    with sync_playwright() as p:
        # 启动浏览器
        browser = p.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )

        # 加载登录状态
        context = browser.new_context(
            storage_state=state_file_path,
            viewport={'width': 1920, 'height': 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        page = context.new_page()

        try:
            post_links = []
            # 访问小红书搜索页面
            search_url = f"https://www.xiaohongshu.com/search_result?keyword={keyword}"
            print(f"正在访问搜索页面: {search_url}")

            page.goto(search_url, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)

            # 1. 点击"图文"频道
            print("正在选择'图文'筛选条件...")
            try:
                # 查找图文频道按钮
                image_btn = page.locator('#image.channel')
                if image_btn.count() > 0:
                    # 检查是否已经是active状态
                    is_active = image_btn.get_attribute('class')
                    if 'active' not in is_active:
                        image_btn.click()
                        print("已点击'图文'频道")
                        page.wait_for_timeout(2000)
                    else:
                        print("'图文'频道已经是选中状态")
                else:
                    # 备用选择器
                    page.click('text="图文"')
                    print("已通过文本点击'图文'")
                    page.wait_for_timeout(2000)
            except Exception as e:
                print(f"选择图文时出错: {e}")

            # 2. 鼠标悬停在"筛选"按钮上打开筛选面板
            print("正在打开筛选面板...")
            try:
                # 查找筛选按钮
                filter_btn = page.locator('div.filter')
                if filter_btn.count() > 0:
                    # 鼠标悬停（hover）在筛选按钮上
                    filter_btn.hover()
                    print("已悬停在筛选按钮上，等待筛选面板出现")
                    page.wait_for_timeout(1000)  # 给面板出现的时间

                    # 等待筛选面板出现
                    try:
                        page.wait_for_selector('div.filter-panel', timeout=3000)
                        print("筛选面板已出现")
                    except:
                        print("筛选面板未出现，尝试点击筛选按钮")
                        filter_btn.click()
                        page.wait_for_timeout(1000)
                else:
                    print("未找到筛选按钮")
            except Exception as e:
                print(f"打开筛选面板时出错: {e}")

            # 3. 选择"最多评论"排序
            print("正在选择'最多评论'排序...")
            try:
                # 查找"排序依据"部分
                sort_section = page.locator('div.filters').filter(has_text="排序依据")
                if sort_section.count() > 0:
                    # 查找"最多评论"标签
                    comment_tag = sort_section.locator('span:has-text("最多评论")').first
                    if comment_tag.count() > 0:
                        # 检查是否已经是active状态
                        parent_div = comment_tag.locator('xpath=..')  # 获取父div
                        is_active = parent_div.get_attribute('class')
                        if 'active' not in is_active:
                            comment_tag.click()
                            print("已选择'最多评论'排序")
                            page.wait_for_timeout(2000)
                        else:
                            print("'最多评论'排序已经是选中状态")
                    else:
                        print("未找到'最多评论'标签")
                else:
                    print("未找到'排序依据'部分")
            except Exception as e:
                print(f"选择排序时出错: {e}")

            # 4. 选择"半年内"发布时间
            print("正在选择'半年内'发布时间...")
            try:
                # 查找"发布时间"部分
                time_section = page.locator('div.filters').filter(has_text="发布时间")
                if time_section.count() > 0:
                    # 查找"半年内"标签
                    half_year_tag = time_section.locator('span:has-text("半年内")').first
                    if half_year_tag.count() > 0:
                        # 检查是否已经是active状态
                        parent_div = half_year_tag.locator('xpath=..')  # 获取父div
                        is_active = parent_div.get_attribute('class')
                        if 'active' not in is_active:
                            half_year_tag.click()
                            print("已选择'半年内'发布时间")
                            page.wait_for_timeout(2000)
                        else:
                            print("'半年内'发布时间已经是选中状态")
                    else:
                        print("未找到'半年内'标签")
                else:
                    print("未找到'发布时间'部分")
            except Exception as e:
                print(f"选择发布时间时出错: {e}")

            # 5. 关闭筛选面板（鼠标移开）
            print("正在关闭筛选面板...")
            try:
                # 鼠标移动到页面其他位置（例如顶部）
                page.mouse.move(100, 100)
                print("已移动鼠标关闭筛选面板")
                page.wait_for_timeout(2000)
            except Exception as e:
                print(f"关闭筛选面板时出错: {e}")

            # 6. 等待筛选结果加载
            print("等待筛选结果加载...")
            page.wait_for_timeout(5000)

            # 7. 滚动页面以加载更多内容
            print("正在滚动页面加载更多内容...")
            for i in range(3):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(2000)

            # 8. 提取前10个帖子的链接
            print("正在提取帖子链接...")

            # 等待帖子卡片加载
            page.wait_for_selector('a.cover.mask.ld', timeout=10000)

            # 查找所有符合条件的帖子卡片
            post_elements = page.query_selector_all('a.cover.mask.ld')
            print(f"找到 {len(post_elements)} 个帖子")

            # 只取前10个
            post_elements = post_elements[:10]

            for i, element in enumerate(post_elements, 1):
                try:
                    # 获取href属性
                    href = element.get_attribute('href')

                    if href:
                        # 处理相对链接
                        if href.startswith('/'):
                            href = f"https://www.xiaohongshu.com{href}"

                        # 如果是search_result链接，转换为explore链接
                        if '/search_result/' in href:
                            # 提取ID
                            parts = href.split('/search_result/')
                            if len(parts) > 1:
                                explore_id = parts[1].split('?')[0]

                                # 获取查询参数
                                query_params = ''
                                if '?' in href:
                                    query_params = href.split('?')[1]

                                # 构建explore链接
                                explore_url = f"https://www.xiaohongshu.com/explore/{explore_id}"

                                explore_url += f"?{query_params}pc_search&source=unknown"


                                post_links.append(explore_url)
                                print(f"帖子 {i}: {explore_url}")
                        else:
                            # 直接添加explore链接
                            post_links.append(href)
                            print(f"帖子 {i}: {href}")

                except Exception as e:
                    print(f"提取帖子 {i} 链接时出错: {e}")

            # 9. 保存结果到文件
            if post_links:
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"data/xiaohongshu_{keyword}_搜索结果_{timestamp}.json"

                result_data = {
                    "search_keyword": keyword,
                    "filters_applied": {
                        "content_type": "图文",
                        "sort_by": "最多评论",
                        "time_range": "半年内"
                    },
                    "post_count": len(post_links),
                    "posts": post_links,
                    "crawl_time": timestamp
                }

                with open(filename, "w", encoding="utf-8") as f:
                    json.dump(result_data, f, ensure_ascii=False, indent=2)

                print(f"\n✅ 成功爬取 {len(post_links)} 个帖子链接")
                print(f"✅ 数据已保存到: {filename}")

                # 打印所有链接
                print("\n📋 提取的帖子链接:")
                for idx, link in enumerate(post_links, 1):
                    print(f"{idx}. {link}")
            else:
                print("⚠️ 未找到任何帖子链接")

                # 保存调试信息
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                screenshot_path = f"data/debug_screenshot_{timestamp}.png"
                page.screenshot(path=screenshot_path, full_page=True)
                print(f"已保存页面截图: {screenshot_path}")

        except Exception as e:
            print(f"爬取过程中发生错误: {e}")

            # 保存错误时的页面截图
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = f"data/error_screenshot_{timestamp}.png"
            page.screenshot(path=screenshot_path, full_page=True)
            print(f"已保存错误截图: {screenshot_path}")
            return post_links

        finally:

            browser.close()
        
        return post_links



if __name__ == "__main__":
    # 检查是否需要登录
    state_file = "xiaohongshu_state.json"


    # 运行爬虫
    print("开始爬取小红书搜索结果...")
    xiaohongshu_search("美食")