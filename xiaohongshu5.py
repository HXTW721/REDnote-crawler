from playwright.sync_api import sync_playwright
import time
import json
import os
import re
from urllib.parse import urlparse, unquote
from datetime import datetime
from storage_utils import (
    initialize_storage, upload_image_to_minio,
    save_keyword, save_post, save_image_url, save_hashtags, save_comments
)


def extract_interaction_data(page):
    """
    提取互动数据：点赞量、收藏量、评论量（帖子级别的互动）
    :param page: Playwright页面对象
    :return: 互动数据字典
    """
    interaction_data = {
        'like_count': 0,
        'collect_count': 0,
        'comment_count': 0,
        'share_count': 0
    }

    try:
        print("\n" + "=" * 50)
        print("提取互动数据...")
        print("=" * 50)

        # 方法1: 从engage-bar区域提取，使用更精确的选择器
        # 根据你提供的HTML，选择器应该是 .engage-bar .like-wrapper .count
        print("尝试方法1: 从engage-bar区域提取...")

        # 先找到engage-bar容器
        engage_bar = page.locator('.engage-bar-container, .engage-bar, .interactions.engage-bar')

        if engage_bar.count() > 0:
            print(f"找到 {engage_bar.count()} 个engage-bar元素")

            # 在engage-bar区域内查找点赞数
            like_elements = engage_bar.locator('.like-wrapper .count, .like-wrapper span.count')
            if like_elements.count() > 0:
                for i in range(like_elements.count()):
                    try:
                        element = like_elements.nth(i)
                        like_text = element.inner_text().strip()
                        if like_text.isdigit():
                            like_value = int(like_text)
                            # 检查父元素是否在engage-bar内
                            is_in_engage_bar = element.evaluate('''
                                el => {
                                    const engageBar = document.querySelector('.engage-bar-container, .engage-bar');
                                    if (!engageBar) return false;
                                    return engageBar.contains(el);
                                }
                            ''')
                            if is_in_engage_bar and like_value > interaction_data['like_count']:
                                interaction_data['like_count'] = like_value
                                print(f"✅ 从engage-bar区域找到点赞量: {like_value}")
                                break
                    except:
                        continue

            # 在engage-bar区域内查找收藏数
            collect_elements = engage_bar.locator('.collect-wrapper .count, .collect-wrapper span.count')
            if collect_elements.count() > 0:
                for i in range(collect_elements.count()):
                    try:
                        element = collect_elements.nth(i)
                        collect_text = element.inner_text().strip()
                        if collect_text.isdigit():
                            collect_value = int(collect_text)
                            # 检查父元素是否在engage-bar内
                            is_in_engage_bar = element.evaluate('''
                                el => {
                                    const engageBar = document.querySelector('.engage-bar-container, .engage-bar');
                                    if (!engageBar) return false;
                                    return engageBar.contains(el);
                                }
                            ''')
                            if is_in_engage_bar and collect_value > interaction_data['collect_count']:
                                interaction_data['collect_count'] = collect_value
                                print(f"✅ 从engage-bar区域找到收藏量: {collect_value}")
                                break
                    except:
                        continue

            # 在engage-bar区域内查找评论数
            chat_elements = engage_bar.locator('.chat-wrapper .count, .chat-wrapper span.count')
            if chat_elements.count() > 0:
                for i in range(chat_elements.count()):
                    try:
                        element = chat_elements.nth(i)
                        chat_text = element.inner_text().strip()
                        if chat_text.isdigit():
                            chat_value = int(chat_text)
                            # 检查父元素是否在engage-bar内
                            is_in_engage_bar = element.evaluate('''
                                el => {
                                    const engageBar = document.querySelector('.engage-bar-container, .engage-bar');
                                    if (!engageBar) return false;
                                    return engageBar.contains(el);
                                }
                            ''')
                            if is_in_engage_bar and chat_value > interaction_data['comment_count']:
                                interaction_data['comment_count'] = chat_value
                                print(f"✅ 从engage-bar区域找到评论量: {chat_value}")
                                break
                    except:
                        continue

        # 方法2: 如果方法1没找到，尝试更精确的选择器
        if interaction_data['like_count'] == 0:
            print("\n尝试方法2: 使用更精确的选择器...")

            # 使用XPath选择器，查找在engage-bar内的点赞数
            like_xpath = '//div[contains(@class, "engage-bar")]//span[contains(@class, "like-wrapper")]//span[contains(@class, "count")]'
            like_elements = page.locator(f'xpath={like_xpath}')

            if like_elements.count() > 0:
                for i in range(like_elements.count()):
                    try:
                        element = like_elements.nth(i)
                        like_text = element.inner_text().strip()
                        if like_text.isdigit():
                            like_value = int(like_text)
                            # 确保这不是评论的点赞
                            parent_html = element.evaluate('el => el.parentElement.outerHTML')
                            if 'engage-bar' in parent_html.lower() and like_value > interaction_data['like_count']:
                                interaction_data['like_count'] = like_value
                                print(f"✅ 使用XPath找到点赞量: {like_value}")
                                break
                    except:
                        continue

        if interaction_data['collect_count'] == 0:
            # 使用XPath选择器，查找在engage-bar内的收藏数
            collect_xpath = '//div[contains(@class, "engage-bar")]//span[contains(@class, "collect-wrapper")]//span[contains(@class, "count")]'
            collect_elements = page.locator(f'xpath={collect_xpath}')

            if collect_elements.count() > 0:
                for i in range(collect_elements.count()):
                    try:
                        element = collect_elements.nth(i)
                        collect_text = element.inner_text().strip()
                        if collect_text.isdigit():
                            collect_value = int(collect_text)
                            # 确保这不是其他地方的收藏数
                            parent_html = element.evaluate('el => el.parentElement.outerHTML')
                            if 'engage-bar' in parent_html.lower() and collect_value > interaction_data[
                                'collect_count']:
                                interaction_data['collect_count'] = collect_value
                                print(f"✅ 使用XPath找到收藏量: {collect_value}")
                                break
                    except:
                        continue

        # 方法3: 如果还没找到，尝试从页面其他位置查找
        if interaction_data['like_count'] == 0 or interaction_data['collect_count'] == 0:
            print("\n尝试方法3: 从页面所有位置查找...")

            # 查找所有包含数字的count元素
            all_counts = page.locator('.count')
            print(f"找到 {all_counts.count()} 个count元素")

            for i in range(all_counts.count()):
                try:
                    element = all_counts.nth(i)
                    text = element.inner_text().strip()

                    if text.isdigit():
                        value = int(text)

                        # 获取元素的完整路径来判断位置
                        element_path = element.evaluate('''
                            el => {
                                let path = [];
                                while (el) {
                                    let selector = el.tagName.toLowerCase();
                                    if (el.id) {
                                        selector += '#' + el.id;
                                    } else if (el.className && typeof el.className === 'string') {
                                        const classes = el.className.split(' ').filter(c => c).join('.');
                                        if (classes) selector += '.' + classes;
                                    }
                                    path.unshift(selector);
                                    el = el.parentElement;
                                }
                                return path.join(' > ');
                            }
                        ''')

                        # 检查是否在engage-bar内
                        is_engage_bar = 'engage-bar' in element_path.lower()

                        # 检查是否在like-wrapper内
                        is_like_wrapper = 'like-wrapper' in element_path.lower()

                        # 检查是否在collect-wrapper内
                        is_collect_wrapper = 'collect-wrapper' in element_path.lower()

                        # 检查是否在chat-wrapper内
                        is_chat_wrapper = 'chat-wrapper' in element_path.lower()

                        # 根据位置分配值
                        if is_engage_bar and is_like_wrapper and value > interaction_data['like_count']:
                            interaction_data['like_count'] = value
                            print(f"✅ 从路径分析找到点赞量: {value}")
                            print(f"   路径: {element_path}")

                        elif is_engage_bar and is_collect_wrapper and value > interaction_data['collect_count']:
                            interaction_data['collect_count'] = value
                            print(f"✅ 从路径分析找到收藏量: {value}")
                            print(f"   路径: {element_path}")

                        elif is_engage_bar and is_chat_wrapper and value > interaction_data['comment_count']:
                            interaction_data['comment_count'] = value
                            print(f"✅ 从路径分析找到评论量: {value}")
                            print(f"   路径: {element_path}")

                except Exception as e:
                    print(f"分析元素 {i} 时出错: {e}")
                    continue

        # 如果从engage-bar没找到评论量，尝试从评论区域获取总数
        if interaction_data['comment_count'] == 0:
            total_element = page.locator('.comments-container .total')
            if total_element.count() > 0:
                total_text = total_element.inner_text()
                match = re.search(r'共\s*(\d+)\s*条评论', total_text)
                if match:
                    interaction_data['comment_count'] = int(match.group(1))
                    print(f"从评论区域找到评论量: {interaction_data['comment_count']}")

        # 方法4: 尝试使用JavaScript直接获取数据
        if interaction_data['like_count'] == 0 or interaction_data['collect_count'] == 0:
            print("\n尝试方法4: 使用JavaScript提取...")

            interaction_data_js = page.evaluate('''
                () => {
                    const result = {like: 0, collect: 0, comment: 0};

                    // 查找engage-bar区域
                    const engageBar = document.querySelector('.engage-bar-container, .engage-bar, .interactions.engage-bar');
                    if (engageBar) {
                        // 在engage-bar内查找点赞数
                        const likeElements = engageBar.querySelectorAll('.like-wrapper .count, .like-wrapper span.count');
                        for (let el of likeElements) {
                            const text = el.textContent.trim();
                            if (/^\\d+$/.test(text)) {
                                const value = parseInt(text, 10);
                                if (value > result.like) result.like = value;
                            }
                        }

                        // 在engage-bar内查找收藏数
                        const collectElements = engageBar.querySelectorAll('.collect-wrapper .count, .collect-wrapper span.count');
                        for (let el of collectElements) {
                            const text = el.textContent.trim();
                            if (/^\\d+$/.test(text)) {
                                const value = parseInt(text, 10);
                                if (value > result.collect) result.collect = value;
                            }
                        }

                        // 在engage-bar内查找评论数
                        const chatElements = engageBar.querySelectorAll('.chat-wrapper .count, .chat-wrapper span.count');
                        for (let el of chatElements) {
                            const text = el.textContent.trim();
                            if (/^\\d+$/.test(text)) {
                                const value = parseInt(text, 10);
                                if (value > result.comment) result.comment = value;
                            }
                        }
                    }

                    return result;
                }
            ''')

            if interaction_data_js['like'] > interaction_data['like_count']:
                interaction_data['like_count'] = interaction_data_js['like']
                print(f"✅ 使用JavaScript找到点赞量: {interaction_data_js['like']}")

            if interaction_data_js['collect'] > interaction_data['collect_count']:
                interaction_data['collect_count'] = interaction_data_js['collect']
                print(f"✅ 使用JavaScript找到收藏量: {interaction_data_js['collect']}")

            if interaction_data_js['comment'] > interaction_data['comment_count']:
                interaction_data['comment_count'] = interaction_data_js['comment']
                print(f"✅ 使用JavaScript找到评论量: {interaction_data_js['comment']}")

        print(
            f"\n✅ 互动数据提取完成: {interaction_data['like_count']}赞, {interaction_data['collect_count']}收藏, {interaction_data['comment_count']}评论")

        return interaction_data

    except Exception as e:
        print(f"⚠️ 提取互动数据时出错: {e}")
        import traceback
        traceback.print_exc()
        return interaction_data


def crawl_comments(page, max_comments=20):
    """
    爬取小红书笔记的一级评论（精确滚动版）
    :param page: Playwright页面对象
    :param max_comments: 最大爬取评论数量
    :return: 评论列表
    """
    comments = []
    print(f"开始爬取评论，目标最多 {max_comments} 条...")

    try:
        # 1. 确保评论区域可见
        print("定位评论区域...")
        comments_section = page.locator('.comments-container')
        if comments_section.count() > 0:
            comments_section.scroll_into_view_if_needed()
            time.sleep(2)

        # 2. 获取评论总数
        total_element = page.locator('.comments-container .total')
        if total_element.count() > 0:
            total_text = total_element.inner_text()
            match = re.search(r'共\s*(\d+)\s*条评论', total_text)
            if match:
                total_comments = int(match.group(1))
                print(f"笔记共有 {total_comments} 条评论")
            else:
                print(f"评论总数文本: {total_text}")
                total_comments = 0
        else:
            print("未找到评论总数信息")
            total_comments = 0

        # 3. 初始收集可见评论
        collected_comment_ids = set()

        # 获取初始评论
        initial_comments = page.locator('.parent-comment')
        initial_count = initial_comments.count()
        print(f"初始可见 {initial_count} 条评论")

        for i in range(initial_count):
            try:
                comment_element = initial_comments.nth(i)
                comment_id = comment_element.locator('.comment-item').first.get_attribute('id') or f"comment_{i}"

                if comment_id not in collected_comment_ids:
                    collected_comment_ids.add(comment_id)
                    comment_data = extract_comment_info(comment_element)
                    if comment_data and comment_data['content']:
                        comments.append(comment_data)
                        print(
                            f"  已收集第 {len(comments)} 条评论: {comment_data['user_name'][:15]}: {comment_data['content'][:30]}...")
            except Exception as e:
                print(f"  提取初始评论 {i + 1} 时出错: {e}")
                continue

        # 4. 如果初始评论已达到目标，直接返回
        if len(comments) >= max_comments:
            print(f"✅ 初始评论已达到目标，成功爬取 {len(comments)} 条一级评论")
            return comments

        # 5. 精确滚动方法：逐个滚动到评论元素
        print("开始精确滚动加载更多评论...")

        # 小红书的评论加载阈值通常是20条左右，我们可以尝试滚动多次
        max_scroll_attempts = 15  # 增加尝试次数
        scroll_attempt = 0

        # 保存上次的评论数量，用于判断是否有新评论
        last_comment_count = len(comments)

        while len(comments) < min(max_comments,
                                  total_comments if total_comments > 0 else max_comments * 2) and scroll_attempt < max_scroll_attempts:
            scroll_attempt += 1
            print(f"\n滚动尝试 #{scroll_attempt}")

            # 方法1: 滚动到当前最后一个评论元素
            try:
                current_comments = page.locator('.parent-comment')
                current_count = current_comments.count()

                if current_count == 0:
                    print("  未找到评论元素")
                    break

                print(f"  当前页面有 {current_count} 条评论")

                # 滚动到最后几个评论元素，触发更多加载
                for idx in range(max(0, current_count - 3), current_count):
                    try:
                        comment_element = current_comments.nth(idx)
                        # 使用scroll_into_view_if_needed确保元素在视口中
                        comment_element.scroll_into_view_if_needed()
                        time.sleep(0.3)  # 短暂等待
                    except:
                        pass

                # 等待新评论加载
                time.sleep(1.5)

                # 检查是否有新评论加载
                new_comments = page.locator('.parent-comment')
                new_count = new_comments.count()

                if new_count > current_count:
                    print(f"  加载了 {new_count - current_count} 条新评论")

                    # 提取新加载的评论
                    for i in range(current_count, min(new_count, max_comments * 2)):
                        try:
                            comment_element = new_comments.nth(i)
                            comment_id = comment_element.locator('.comment-item').first.get_attribute(
                                'id') or f"comment_{i}"

                            if comment_id not in collected_comment_ids:
                                collected_comment_ids.add(comment_id)
                                comment_data = extract_comment_info(comment_element)
                                if comment_data and comment_data['content']:
                                    comments.append(comment_data)
                                    print(
                                        f"    已收集第 {len(comments)} 条评论: {comment_data['user_name'][:15]}: {comment_data['content'][:30]}...")

                                    if len(comments) >= max_comments:
                                        break
                        except Exception as e:
                            print(f"    提取新评论 {i + 1} 时出错: {e}")
                            continue
                else:
                    print("  本次滚动未加载新评论")

                    # 方法2: 尝试滚动页面到底部（备用方法）
                    current_scroll = page.evaluate('window.pageYOffset || window.scrollY')
                    page_height = page.evaluate('document.documentElement.scrollHeight')
                    client_height = page.evaluate('document.documentElement.clientHeight')

                    if current_scroll + client_height < page_height - 100:
                        # 如果还没到底部，继续滚动
                        page.evaluate(f'window.scrollTo(0, {current_scroll + 800})')
                        time.sleep(1.5)
                    else:
                        print("  已滚动到页面底部")

            except Exception as e:
                print(f"  滚动尝试 #{scroll_attempt} 出错: {e}")

            # 检查是否达到目标
            if len(comments) >= max_comments:
                break

        print(f"✅ 成功爬取 {len(comments)} 条一级评论")

        # 6. 如果评论数仍然不足，尝试更激进的滚动策略
        if len(comments) < min(max_comments, total_comments if total_comments > 0 else max_comments):
            print("尝试更激进的滚动策略...")

            # 尝试随机位置滚动
            for i in range(5):
                try:
                    # 获取页面高度
                    page_height = page.evaluate('document.documentElement.scrollHeight')

                    # 随机滚动到页面不同位置
                    random_scroll_pos = page_height * (i + 1) / 6
                    page.evaluate(f'window.scrollTo(0, {random_scroll_pos})')
                    time.sleep(1)

                    # 检查是否有新评论
                    new_comments = page.locator('.parent-comment')
                    new_count = new_comments.count()

                    if new_count > len(comments):
                        # 提取新评论
                        for idx in range(len(comments), min(new_count, max_comments * 2)):
                            try:
                                comment_element = new_comments.nth(idx)
                                comment_id = comment_element.locator('.comment-item').first.get_attribute(
                                    'id') or f"comment_{idx}"

                                if comment_id not in collected_comment_ids:
                                    collected_comment_ids.add(comment_id)
                                    comment_data = extract_comment_info(comment_element)
                                    if comment_data and comment_data['content']:
                                        comments.append(comment_data)
                                        print(f"    激进滚动发现第 {len(comments)} 条评论")
                            except:
                                continue

                    if len(comments) >= max_comments:
                        break

                except Exception as e:
                    print(f"  激进滚动尝试 {i + 1} 出错: {e}")

        # 7. 显示统计信息
        if comments:
            print(f"\n评论统计:")
            print(f"  总收集数: {len(comments)} 条")
            print(f"  作者回复数: {sum(1 for c in comments if c.get('is_author', False))}")
            print(f"  置顶评论数: {sum(1 for c in comments if c.get('is_top', False))}")
            print(f"  带图评论数: {sum(1 for c in comments if c.get('has_image', False))}")

            if len(comments) > 0:
                # 按点赞数排序显示热门评论
                top_comments = sorted(comments, key=lambda x: x.get('like_count', 0), reverse=True)[:3]
                print(f"\n热门评论预览:")
                for i, comment in enumerate(top_comments, 1):
                    author_tag = "[作者]" if comment.get('is_author') else ""
                    top_tag = "[置顶]" if comment.get('is_top') else ""
                    print(
                        f"  {i}. {author_tag}{top_tag}{comment['user_name'][:10]}: {comment['content'][:40]}... ({comment.get('like_count', 0)}赞)")

        return comments

    except Exception as e:
        print(f"⚠️ 爬取评论过程中出错: {e}")
        import traceback
        traceback.print_exc()
        return comments


def extract_comment_info(comment_element):
    """
    从评论元素中提取评论信息
    :param comment_element: 评论元素
    :return: 评论信息字典
    """
    try:
        comment_data = {
            'user_name': '',
            'user_id': '',
            'content': '',
            'like_count': 0,
            'reply_count': 0,
            'date': '',
            'is_author': False,
            'is_top': False,
            'has_image': False,
            'image_url': ''
        }

        # 提取用户信息
        user_name_element = comment_element.locator('.author .name').first
        if user_name_element.count() > 0:
            comment_data['user_name'] = user_name_element.inner_text().strip()

        # 提取用户ID (从链接中)
        user_link = comment_element.locator('.author .name').first
        if user_link.count() > 0:
            href = user_link.get_attribute('href')
            if href:
                # 从链接中提取用户ID
                match = re.search(r'/user/profile/([a-f0-9]+)', href)
                if match:
                    comment_data['user_id'] = match.group(1)

        # 检查是否是作者
        author_tag = comment_element.locator('.author .tag').first
        if author_tag.count() > 0:
            tag_text = author_tag.inner_text()
            if '作者' in tag_text:
                comment_data['is_author'] = True

        # 检查是否是置顶评论
        top_tag = comment_element.locator('.labels .top').first
        if top_tag.count() > 0:
            comment_data['is_top'] = True

        # 提取评论内容
        content_element = comment_element.locator('.content .note-text').first
        if content_element.count() > 0:
            # 获取原始HTML内容，包括表情等
            content_html = content_element.inner_html()
            # 提取纯文本
            comment_data['content'] = content_element.inner_text().strip()

            # 检查是否有表情图片
            emoji_elements = content_element.locator('.note-content-emoji')
            if emoji_elements.count() > 0:
                # 记录有表情，但不提取具体URL
                pass

        # 检查评论是否包含图片
        picture_element = comment_element.locator('.comment-picture img').first
        if picture_element.count() > 0:
            comment_data['has_image'] = True
            img_src = picture_element.get_attribute('src')
            if img_src:
                comment_data['image_url'] = img_src.split('?')[0]

        # 提取点赞数
        like_element = comment_element.locator('.like .count').first
        if like_element.count() > 0:
            like_text = like_element.inner_text().strip()
            if like_text.isdigit():
                comment_data['like_count'] = int(like_text)

        # 提取回复数
        reply_element = comment_element.locator('.reply .count').first
        if reply_element.count() > 0:
            reply_text = reply_element.inner_text().strip()
            if reply_text.isdigit():
                comment_data['reply_count'] = int(reply_text)
            elif reply_text == '回复':
                comment_data['reply_count'] = 0

        # 提取日期
        date_element = comment_element.locator('.date span').first
        if date_element.count() > 0:
            comment_data['date'] = date_element.inner_text().strip()

        return comment_data

    except Exception as e:
        print(f"  提取评论信息时出错: {e}")
        return None


def crawl_note_with_state(note_url, keyword, state_file_path='xiaohongshu_state.json'):
    """
    使用保存的登录状态文件，爬取小红书笔记详情页文案、图片、标题、评论和互动数据
    :param note_url: 笔记的完整URL
    :param keyword: 搜索关键词
    :param state_file_path: 登录状态文件的路径
    """
    # 初始化存储组件
    print("\n" + "=" * 60)
    print("初始化存储组件...")
    print("=" * 60)
    from storage_utils import initialize_storage, is_post_crawled
    initialize_storage()

    # 增量爬取检查：24h 内已爬过则跳过
    if is_post_crawled(note_url, max_age_hours=24):
        print(f"⏭️ 跳过已爬取的帖子: {note_url}")
        return
    
    with sync_playwright() as p:
        # 1. 启动浏览器
        browser = p.chromium.launch(headless=False)

        # 2. 加载之前保存的登录状态
        context = browser.new_context(
            storage_state=state_file_path,
            viewport={'width': 1920, 'height': 1080}
        )
        page = context.new_page()

        print(f"正在访问笔记: {note_url}")

        try:
            # 3. 跳转到目标笔记页面
            page.goto(note_url, timeout=60000)
            print("✅ 页面加载完成")

            # 等待轮播图图片元素
            try:
                page.wait_for_selector('.swiper-slide .note-slider-img img[src]', timeout=30000)
                print("✅ 轮播图图片元素已加载到DOM")
            except Exception as e:
                print(f"⚠️ 等待轮播图元素超时: {e}")

            # 等待页面完全加载
            time.sleep(3)

            # 创建结果字典
            note_data = {
                'url': note_url,
                'title': '',
                'content': '',
                'images': [],
                'hashtags': [],
                'comments': [],  # 新增：存储评论
                'comment_count': 0,  # 新增：评论总数
                'interaction': {  # 新增：互动数据
                    'like_count': 0,
                    'collect_count': 0,
                    'comment_count': 0,
                    'share_count': 0
                }
            }

            # 4. 提取标题
            print("\n" + "=" * 50)
            print("提取标题...")
            print("=" * 50)

            # 尝试多种标题选择器
            title_selectors = [
                '#detail-title',
                '.title',
                'div[data-v-610be4fa].title',
                'h1',
                'h2',
                '.note-title'
            ]

            for selector in title_selectors:
                if page.locator(selector).count() > 0:
                    title_element = page.locator(selector).first
                    if title_element.is_visible():
                        note_data['title'] = title_element.inner_text().strip()
                        print(f"✅ 使用选择器 '{selector}' 成功提取标题:")
                        print(f"   标题: {note_data['title']}")
                        break

            if not note_data['title']:
                print("⚠️  未找到标题元素")

            # 5. 提取正文内容
            print("\n" + "=" * 50)
            print("提取正文...")
            print("=" * 50)

            # 尝试多种正文选择器
            content_selectors = [
                '#detail-desc',
                '.desc',
                'div[data-v-610be4fa].desc',
                '.note-content',
                '.note-text'
            ]

            for selector in content_selectors:
                if page.locator(selector).count() > 0:
                    content_element = page.locator(selector).first
                    if content_element.is_visible():
                        note_data['content'] = content_element.inner_text().strip()
                        print(f"✅ 使用选择器 '{selector}' 成功提取正文:")
                        print(f"   正文长度: {len(note_data['content'])} 字符")
                        break

            # 6. 提取互动数据（新增）
            interaction_data = extract_interaction_data(page)
            note_data['interaction'] = interaction_data

            # 7. 提取话题标签
            print("\n" + "=" * 50)
            print("提取话题标签...")
            print("=" * 50)

            # 查找所有话题标签
            hashtag_selectors = [
                'a.tag',
                '#hash-tag',
                '[data-v-39010cd1].tag'
            ]

            for selector in hashtag_selectors:
                hashtag_elements = page.locator(selector)
                if hashtag_elements.count() > 0:
                    for i in range(min(hashtag_elements.count(), 20)):  # 限制最多20个
                        try:
                            tag_text = hashtag_elements.nth(i).inner_text().strip()
                            if tag_text and tag_text.startswith('#'):
                                note_data['hashtags'].append(tag_text)
                        except:
                            continue
                    if note_data['hashtags']:
                        print(f"✅ 找到 {len(note_data['hashtags'])} 个话题标签:")
                        for tag in note_data['hashtags']:
                            print(f"   {tag}")
                        break

            # 8. 提取图片（修正版：解决最后一张图遗漏问题）
            print("\n" + "=" * 50)
            print("提取图片...")
            print("=" * 50)

            # 核心修正：主动模拟浏览，确保所有图片加载
            print("主动触发所有轮播图图片加载...")
            try:
                # 1. 找到轮播图容器并确保它在视图中
                slider_container = page.locator('.xhs-slider-container, [class*="slider"]').first
                if slider_container.count() > 0:
                    slider_container.scroll_into_view_if_needed()
                    time.sleep(1)

                    # 2. 尝试向右滚动轮播图，以触发后续图片的懒加载
                    # 寻找向右的箭头按钮
                    right_arrow = page.locator('.arrow-controller.right, .swiper-button-next').first
                    if right_arrow.count() > 0 and right_arrow.is_visible():
                        # 计算非重复的幻灯片数量作为点击参考
                        total_slides = page.locator('.swiper-slide:not(.swiper-slide-duplicate)').count()
                        # 点击多次以确保浏览到最后（但不超过幻灯片总数）
                        for click_time in range(min(total_slides, 17)):
                            try:
                                right_arrow.click()
                                time.sleep(0.5)  # 等待加载
                            except:
                                break
                        print(f"  已模拟向右浏览轮播图")
                    else:
                        # 如果没有箭头，尝试用键盘右方向键
                        page.keyboard.press('ArrowRight')
                        time.sleep(0.5)
                        page.keyboard.press('ArrowRight')
                        time.sleep(0.5)
            except Exception as e:
                print(f"⚠️ 模拟浏览过程出错（可能不影响）: {e}")

            # 等待所有图片加载完成（加强版）
            try:
                print("等待所有图片加载完成...")
                page.wait_for_function("""
                    () => {
                        // 获取所有非重复幻灯片中的图片
                        const imgs = Array.from(document.querySelectorAll('.swiper-slide:not(.swiper-slide-duplicate) img'));
                        if (imgs.length === 0) return false;
                        // 检查是否所有图片都已成功加载
                        return imgs.every(img => img.complete && img.naturalWidth > 0);
                    }
                """, timeout=40000)  # 适当延长超时时间
                print("✅ 所有轮播图图片已加载完成")
            except Exception as e:
                print(f"⚠️ 等待图片加载超时，将继续提取已加载的图片: {e}")

            # 提取图片URL (修正版：保持正确顺序)
            print("开始按正确顺序提取图片URL...")

            # 创建一个字典来存储索引和URL的映射 {index: url}
            indexed_images = {}

            # 获取所有幻灯片（包括重复的）
            all_slides = page.locator('.swiper-slide')
            slide_count = all_slides.count()
            print(f"总共找到 {slide_count} 个幻灯片元素（含重复项）")

            # 遍历所有幻灯片，使用 data-swiper-slide-index 确定顺序
            for slide_idx in range(slide_count):
                try:
                    slide = all_slides.nth(slide_idx)

                    # 获取幻灯片的索引属性（这是确定顺序的关键）
                    slide_data_index = slide.get_attribute('data-swiper-slide-index')

                    # 检查是否是重复幻灯片
                    slide_class = slide.get_attribute('class') or ''
                    is_duplicate = 'swiper-slide-duplicate' in slide_class

                    # 如果这个幻灯片没有索引属性，跳过
                    if slide_data_index is None:
                        if not is_duplicate:
                            print(f"  幻灯片 {slide_idx}: 没有索引属性，跳过")
                        continue

                    # 转换索引为整数
                    try:
                        img_index = int(slide_data_index)
                    except:
                        img_index = slide_idx

                    # 如果这个索引已经记录过了（可能是重复项），跳过
                    if img_index in indexed_images:
                        if is_duplicate:
                            print(f"  幻灯片 {slide_idx}: 索引 {img_index} 的重复项，跳过")
                        else:
                            print(f"  警告: 索引 {img_index} 已有图片，但当前不是重复项")
                        continue

                    # 在这个幻灯片中查找图片
                    img_element = slide.locator('.note-slider-img img, .img-container img, img').first
                    if img_element.count() > 0:
                        img_src = img_element.get_attribute('src')
                        if img_src and img_src.startswith('http'):
                            clean_src = img_src.split('?')[0]

                            # 检查是否来自小红书CDN且不是头像/图标
                            if ('sns-webpic-qc.xhscdn.com' in clean_src and
                                    'avatar' not in clean_src.lower() and
                                    'icon' not in clean_src.lower() and
                                    'comment' not in clean_src.lower()):
                                indexed_images[img_index] = clean_src
                                status = "重复项" if is_duplicate else "真实图片"
                                print(
                                    f"  幻灯片 {slide_idx}: 索引 {img_index} ({status}) -> {os.path.basename(urlparse(clean_src).path)[:30]}...")
                    else:
                        print(f"  幻灯片 {slide_idx}: 索引 {img_index} 中没有找到图片")

                except Exception as e:
                    print(f"  处理幻灯片 {slide_idx} 时出错: {e}")
                    continue

            print(f"按索引收集到 {len(indexed_images)} 张图片")

            # 按索引排序获取正确的图片顺序
            sorted_indices = sorted(indexed_images.keys())
            unique_images = [indexed_images[idx] for idx in sorted_indices]

            note_data['images'] = unique_images
            print(f"✅ 按正确顺序提取到 {len(note_data['images'])} 张笔记图片")

            # 显示结果
            for i, img_url in enumerate(note_data['images'][:5], 1):
                # 显示更友好的文件名
                filename = os.path.basename(urlparse(img_url).path)
                print(f"   图片{i}: {filename[:50]}...")

            if len(note_data['images']) > 5:
                print(f"   ... 还有 {len(note_data['images']) - 5} 张图片")

            # 9. 爬取评论（新增功能）
            print("\n" + "=" * 50)
            print("爬取评论...")
            print("=" * 50)

            # 爬取评论（最多20条）
            comments = crawl_comments(page, max_comments=20)
            note_data['comments'] = comments
            note_data['comment_count'] = len(comments)

            # 10. 保存数据到数据库
            print("\n" + "=" * 50)
            print("保存数据到数据库...")
            print("=" * 50)

            post_id = None
            try:
                # 保存关键词
                from storage_utils import save_keyword
                keyword_id = save_keyword(keyword)
                
                # 准备帖子数据
                post_data = {
                    'note_url': note_url,
                    'title': note_data['title'],
                    'content': note_data['content'],
                    'interaction': note_data['interaction'],
                    'author': note_data.get('author', {'name': '未知', 'id': '未知'})
                }
                
                # 保存帖子
                from storage_utils import save_post
                post_id = save_post(post_data, keyword_id)
                
                # 保存话题标签
                if note_data['hashtags']:
                    from storage_utils import save_hashtags
                    save_hashtags(post_id, note_data['hashtags'])
                
                # 保存评论
                if note_data['comments']:
                    from storage_utils import save_comments
                    save_comments(post_id, note_data['comments'])
                    
            except Exception as e:
                print(f"❌ 保存基础数据到数据库失败: {e}")
                import traceback
                traceback.print_exc()

            # 11. 上传图片到MinIO和数据库
            if note_data['images'] and post_id is not None:
                print("\n" + "=" * 50)
                print("上传图片到MinIO并保存到数据库...")
                print("=" * 50)

                uploaded_image_urls = []
                for i, img_url in enumerate(note_data['images'], 1):
                    try:
                        # 发起请求获取图片
                        response = context.request.get(img_url)
                        
                        # 生成文件名
                        img_name = os.path.basename(urlparse(img_url).path)
                        
                        # 上传到MinIO
                        from storage_utils import upload_image_to_minio
                        image_url = upload_image_to_minio(response.body(), img_name)
                        uploaded_image_urls.append(image_url)
                        
                        # 保存图片URL到数据库
                        from storage_utils import save_image_url
                        save_image_url(post_id, image_url, img_url, i)
                        
                        print(f"✅ 图片处理完成 {i}: {image_url}")

                    except Exception as e:
                        print(f"❌ 处理图片失败 {i}: {e}")
                        continue
                
                note_data['minio_image_urls'] = uploaded_image_urls
                print(f"✅ 所有图片已上传到MinIO并保存到数据库")

            # 11. 输出结果
            print("\n" + "=" * 80)
            print("提取结果汇总")
            print("=" * 80)
            print(f"笔记标题: {note_data['title']}")
            print(f"正文长度: {len(note_data['content'])} 字符")
            print(f"话题标签: {', '.join(note_data['hashtags'][:10])}")
            print(f"图片数量: {len(note_data['images'])} 张")
            print(
                f"互动数据: {note_data['interaction']['like_count']}赞, {note_data['interaction']['collect_count']}收藏, {note_data['interaction']['comment_count']}评论")
            print(f"实际爬取评论数: {len(note_data['comments'])} 条")

            if note_data['content']:
                print("\n正文预览:")
                print("-" * 40)
                content_preview = note_data['content'][:200] + "..." if len(note_data['content']) > 200 else note_data[
                    'content']
                print(content_preview)
                print("-" * 40)

            # 显示评论汇总
            if note_data['comments']:
                print("\n评论汇总:")
                print("-" * 40)
                for i, comment in enumerate(note_data['comments'][:5], 1):
                    author_tag = "[作者]" if comment['is_author'] else ""
                    top_tag = "[置顶]" if comment['is_top'] else ""
                    print(
                        f"{i}. {author_tag}{top_tag}{comment['user_name']} ({comment['like_count']}赞): {comment['content'][:50]}...")

                if len(note_data['comments']) > 5:
                    print(f"... 还有 {len(note_data['comments']) - 5} 条评论")

            # 12. 保存完整数据到JSON文件
            output_filename = "data/xiaohongshu_note_data.json"
            with open(output_filename, 'w', encoding='utf-8') as f:
                json.dump(note_data, f, ensure_ascii=False, indent=2)
            print(f"\n✅ 完整数据已保存至: {output_filename}")

            # 13. 保存正文和评论到文本文件
            if note_data['content'] or note_data['comments']:
                try:
                    # 从URL中提取笔记ID
                    note_id_match = re.search(r'/explore/([a-f0-9]+)', note_url)
                    note_id = note_id_match.group(1) if note_id_match else 'unknown_note'
                    text_filename = f"xhs_note_{note_id}.txt"

                    with open(text_filename, 'w', encoding='utf-8') as f:
                        f.write("=" * 60 + "\n")
                        f.write(f"笔记标题: {note_data['title']}\n")
                        f.write(f"笔记URL: {note_url}\n")
                        f.write(f"提取时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                        f.write(
                            f"互动数据: {note_data['interaction']['like_count']}赞, {note_data['interaction']['collect_count']}收藏, {note_data['interaction']['comment_count']}评论\n")
                        f.write("=" * 60 + "\n\n")

                        f.write("正文内容:\n")
                        f.write("-" * 60 + "\n")
                        f.write(note_data['content'] + "\n\n")

                        if note_data['hashtags']:
                            f.write("话题标签:\n")
                            f.write("-" * 60 + "\n")
                            for tag in note_data['hashtags']:
                                f.write(f"{tag}\n")
                            f.write("\n")

                        f.write(f"图片数量: {len(note_data['images'])} 张\n")
                        f.write("图片URL:\n")
                        f.write("-" * 60 + "\n")
                        for i, img_url in enumerate(note_data['images'], 1):
                            f.write(f"{i}. {img_url}\n")
                        f.write("\n")

                        # 保存评论
                        if note_data['comments']:
                            f.write(
                                f"评论数量: {len(note_data['comments'])} 条（总评论数: {note_data['interaction']['comment_count']}）\n")
                            f.write("评论列表:\n")
                            f.write("=" * 60 + "\n")

                            for i, comment in enumerate(note_data['comments'], 1):
                                f.write(f"\n评论 #{i}:\n")
                                f.write("-" * 40 + "\n")

                                # 标记作者和置顶评论
                                tags = []
                                if comment['is_author']:
                                    tags.append("作者")
                                if comment['is_top']:
                                    tags.append("置顶")
                                tag_str = "[" + "".join(tags) + "] " if tags else ""

                                f.write(f"用户: {tag_str}{comment['user_name']}\n")
                                f.write(f"用户ID: {comment['user_id']}\n")
                                f.write(f"点赞数: {comment['like_count']}\n")
                                f.write(f"回复数: {comment['reply_count']}\n")
                                f.write(f"日期: {comment['date']}\n")
                                f.write(f"内容: {comment['content']}\n")

                                if comment['has_image']:
                                    f.write(f"包含图片: {comment['image_url']}\n")

                    print(f"✅ 文本文件已保存至: {text_filename}")
                except Exception as e:
                    print(f"❌ 保存文本文件失败: {e}")

            # 14. 截图保存
            try:
                screenshot_path = 'note_screenshot.png'
                page.screenshot(path=screenshot_path, full_page=True)
                print(f"✅ 页面截图已保存至: {screenshot_path}")
            except Exception as e:
                print(f"❌ 保存截图失败: {e}")

            return note_data

        except Exception as e:
            print(f"❌ 爬取过程中出现错误: {e}")
            import traceback
            traceback.print_exc()
            # 在异常情况下保存页面截图和HTML
            try:
                page.screenshot(path='error_screenshot.png')
                html = page.content()
                with open('error_page.html', 'w', encoding='utf-8') as f:
                    f.write(html)
                print("⚠️ 错误页面截图和HTML已保存")
            except:
                pass
        finally:
            # 关闭浏览器
            browser.close()


if __name__ == "__main__":
    # 替换为你想要爬取的小红书笔记URL
    target_url = "https://www.xiaohongshu.com/explore/6899f34000000000220205ab?xsec_token=ABp8QRbbRIkEFLGxPP4ptWukM8dhvYKoeT4GtX9WroSGs=&xsec_source=pc_search&source=unknown"

    # 确保登录状态文件在当前目录，或指定正确路径
    state_file = "xiaohongshu_state.json"

    result = crawl_note_with_state(target_url, state_file)