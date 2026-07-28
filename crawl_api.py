"""
小红书爬虫 REST API

提供爬取任务触发、结果查询、数据导出、统计分析和 LLM 内容分析功能。
"""

import csv
import io
import json
import os
import traceback
from datetime import datetime
from collections import Counter

from dotenv import load_dotenv
from flask import Flask, request, jsonify, Response

from storage_utils import get_crawl_data_by_keyword, get_all_keywords
from xiaohongshu4 import save_login_state
from xiaohongshu2 import xiaohongshu_search
import xiaohongshu5

# 加载环境变量
load_dotenv()

app = Flask(__name__)

# 已执行的关键词（进程内缓存）
_executed_keywords = []


# ── 工具函数 ─────────────────────────────────────────────

def _serialize_datetime(obj):
    """递归将 datetime 对象转为字符串"""
    if isinstance(obj, datetime):
        return obj.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(obj, dict):
        return {k: _serialize_datetime(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize_datetime(v) for v in obj]
    return obj


def _build_result(keyword: str) -> list:
    """查询指定关键词的爬取结果，并序列化 datetime"""
    result = get_crawl_data_by_keyword(keyword)
    return _serialize_datetime(result)


# ── 爬取任务 ─────────────────────────────────────────────

@app.route('/api/crawl/task', methods=['POST'])
def create_crawl_task():
    """创建爬取任务

    请求体: {"keywords": ["关键词1", "关键词2"]}
    """
    try:
        data = request.get_json()
        keywords = data.get('keywords', [])

        if not keywords or not isinstance(keywords, list):
            return jsonify({"error": "keywords 必须是一个非空列表"}), 400

        for keyword in keywords:
            if not isinstance(keyword, str) or not keyword.strip():
                continue
            keyword = keyword.strip()
            print(f"开始爬取关键词: {keyword}")

            try:
                post_links = xiaohongshu_search(keyword)
                print(f"关键词 {keyword} 获取到 {len(post_links)} 个详情页链接")

                if post_links:
                    for idx, link in enumerate(post_links, 1):
                        try:
                            print(f"爬取第 {idx}/{len(post_links)} 个详情页: {link}")
                            xiaohongshu5.crawl_note_with_state(link, keyword)
                        except Exception as e:
                            print(f"爬取第 {idx} 个详情页失败: {e}")
                            continue

                if keyword not in _executed_keywords:
                    _executed_keywords.append(keyword)
            except Exception as e:
                print(f"爬取关键词 {keyword} 失败: {e}")
                continue

        return jsonify({"message": "爬取任务已完成", "keywords": keywords}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/crawl/keywords', methods=['GET'])
def get_executed_keywords():
    """获取已执行过的关键词列表"""
    try:
        keywords = get_all_keywords()
        return jsonify({"keywords": keywords}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/crawl/result', methods=['GET'])
def get_crawl_result():
    """通过关键词查询爬取结果

    查询参数: ?keyword=美食
    """
    try:
        keyword = request.args.get('keyword')
        if not keyword:
            return jsonify({"error": "缺少 keyword 查询参数"}), 400

        result = _build_result(keyword)
        return jsonify({"keyword": keyword, "result": result}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── 数据导出 ─────────────────────────────────────────────

@app.route('/api/crawl/export', methods=['GET'])
def export_crawl_data():
    """导出爬取数据

    查询参数: ?keyword=美食&format=csv
    format 支持: csv (默认), json
    """
    try:
        keyword = request.args.get('keyword')
        fmt = request.args.get('format', 'csv').lower()

        if not keyword:
            return jsonify({"error": "缺少 keyword 查询参数"}), 400

        result = _build_result(keyword)

        if fmt == 'json':
            return jsonify({"keyword": keyword, "result": result}), 200

        # CSV 导出
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['标题', '内容', '作者', '点赞数', '评论数', '收藏数', '帖子URL', '发布时间', '图片链接', '评论'])

        for post in result:
            images = '; '.join([img.get('image_url', '') for img in post.get('images', [])])
            comments = '; '.join([
                f"{c.get('commenter','')}: {c.get('comment_content','')}"
                for c in post.get('comments', [])
            ][:5])  # 最多导出前5条评论
            writer.writerow([
                post.get('title', ''),
                post.get('content', '')[:200],  # 内容太长截断
                post.get('author', ''),
                post.get('likes_count', 0),
                post.get('comments_count', 0),
                post.get('collections_count', 0),
                post.get('post_url', ''),
                str(post.get('publish_time', '')),
                images,
                comments,
            ])

        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename=xiaohongshu_{keyword}.csv',
                'Content-Type': 'text/csv; charset=utf-8-sig',
            },
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── 统计分析 ─────────────────────────────────────────────

@app.route('/api/analyze/stats', methods=['GET'])
def analyze_stats():
    """对指定关键词的爬取数据进行基础统计分析

    查询参数: ?keyword=美食
    返回: 帖子总数、互动数据、热门话题、发布时间分布
    """
    try:
        keyword = request.args.get('keyword')
        if not keyword:
            return jsonify({"error": "缺少 keyword 查询参数"}), 400

        result = _build_result(keyword)
        if not result:
            return jsonify({"keyword": keyword, "stats": {"total_posts": 0}}), 200

        total = len(result)
        likes = [p.get('likes_count', 0) or 0 for p in result]
        comments = [p.get('comments_count', 0) or 0 for p in result]
        collects = [p.get('collections_count', 0) or 0 for p in result]

        # 点赞分布
        like_ranges = {"0-10": 0, "11-100": 0, "101-1000": 0, "1000+": 0}
        for v in likes:
            if v <= 10: like_ranges["0-10"] += 1
            elif v <= 100: like_ranges["11-100"] += 1
            elif v <= 1000: like_ranges["101-1000"] += 1
            else: like_ranges["1000+"] += 1

        # 作者分析
        author_counter = Counter()
        for p in result:
            author = p.get('author', '未知')
            if author:
                author_counter[author] += 1
        top_authors = [{"name": k, "count": v} for k, v in author_counter.most_common(10)]

        # 帖子时间分布（按小时）
        hour_dist = [0] * 24
        for p in result:
            t = p.get('publish_time', '')
            if t:
                try:
                    if isinstance(t, str):
                        t = datetime.strptime(t, '%Y-%m-%d %H:%M:%S')
                    hour_dist[t.hour] += 1
                except (ValueError, TypeError):
                    pass

        stats = {
            "total_posts": total,
            "total_likes": sum(likes),
            "total_comments": sum(comments),
            "total_collects": sum(collects),
            "avg_likes": round(sum(likes) / total, 1) if total else 0,
            "avg_comments": round(sum(comments) / total, 1) if total else 0,
            "avg_collects": round(sum(collects) / total, 1) if total else 0,
            "max_likes": max(likes) if likes else 0,
            "max_comments": max(comments) if comments else 0,
            "like_distribution": [{"range": k, "count": v} for k, v in like_ranges.items()],
            "top_authors": top_authors,
            "hour_distribution": [{"hour": i, "count": hour_dist[i]} for i in range(24)],
        }

        return jsonify({"keyword": keyword, "stats": stats}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── LLM 内容分析 ─────────────────────────────────────────

GLM_API_KEY = os.getenv("ZHIPU_API_KEY", "")
GLM_BASE_URL = os.getenv("GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
GLM_MODEL = os.getenv("GLM_MODEL", "glm-4.7-flash")


def _llm_analysis(prompt: str) -> str:
    """调用 GLM 模型进行文本分析"""
    if not GLM_API_KEY:
        return "LLM 分析不可用：未配置 ZHIPU_API_KEY"

    try:
        from openai import OpenAI
        client = OpenAI(api_key=GLM_API_KEY, base_url=GLM_BASE_URL)
        resp = client.chat.completions.create(
            model=GLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2048,
        )
        return resp.choices[0].message.content or ""
    except Exception as e:
        return f"LLM 调用失败: {e}"


@app.route('/api/analyze/llm', methods=['POST'])
def analyze_with_llm():
    """使用大模型分析爬取内容

    请求体:
    {
        "keyword": "美食",
        "analysis_type": "summary",   // summary / keywords / sentiment / trend / all
        "max_posts": 10               // 最多分析多少条帖子（默认 10）
    }
    """
    try:
        data = request.get_json()
        keyword = data.get('keyword', '')
        analysis_type = data.get('analysis_type', 'all')
        max_posts = int(data.get('max_posts', 10))

        if not keyword:
            return jsonify({"error": "缺少 keyword 参数"}), 400

        result = _build_result(keyword)
        if not result:
            return jsonify({"keyword": keyword, "analysis": {"error": "该关键词暂无爬取数据"}}), 200

        # 截取要分析的帖子
        posts = result[:max_posts]

        # 构建帖子文本
        posts_text = ""
        for i, post in enumerate(posts, 1):
            title = post.get('title', '无标题')
            content = (post.get('content', '') or '')[:300]
            likes = post.get('likes_count', 0)
            comments_count = post.get('comments_count', 0)
            author = post.get('author', '未知')
            posts_text += f"\n--- 帖子{i} ---\n标题: {title}\n内容: {content}\n作者: {author}\n点赞: {likes} 评论: {comments_count}\n"

        # 根据 analysis_type 构建提示词
        prompts = {
            "summary": f"请对以下关于「{keyword}」的小红书帖子进行内容总结。概括这些帖子的主要内容、常见主题和整体趋势。\n\n{posts_text}",
            "keywords": f"请从以下关于「{keyword}」的小红书帖子中提取核心关键词和话题标签，按重要程度排序。\n\n{posts_text}",
            "sentiment": f"请分析以下关于「{keyword}」的小红书帖子的情感倾向。判断用户对「{keyword}」的整体态度（正面/负面/中性），并给出具体分析。\n\n{posts_text}",
            "trend": f"请分析以下关于「{keyword}」的小红书帖子反映的趋势和热点。指出当前的热门方向、用户关注点和潜在机会。\n\n{posts_text}",
        }

        if analysis_type == "all":
            # 全部类型合并分析
            combined_prompt = (
                f"请对以下关于「{keyword}」的小红书帖子进行全面分析，包含以下维度：\n"
                f"1. 内容总结：概括主要内容\n"
                f"2. 核心关键词：提取最重要的关键词和话题\n"
                f"3. 情感分析：整体情感倾向\n"
                f"4. 趋势洞察：反映的趋势和热点\n"
                f"请用结构化格式输出。\n\n{posts_text}"
            )
            analysis = _llm_analysis(combined_prompt)
            return jsonify({
                "keyword": keyword,
                "analysis_type": "all",
                "posts_analyzed": len(posts),
                "analysis": analysis,
            }), 200

        prompt = prompts.get(analysis_type)
        if not prompt:
            return jsonify({"error": f"不支持的 analysis_type: {analysis_type}，可选: summary/keywords/sentiment/trend/all"}), 400

        analysis = _llm_analysis(prompt)
        return jsonify({
            "keyword": keyword,
            "analysis_type": analysis_type,
            "posts_analyzed": len(posts),
            "analysis": analysis,
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── 登录 ─────────────────────────────────────────────────

@app.route('/api/crawl/login', methods=['GET'])
def login():
    """登录小红书（打开浏览器让用户扫码）"""
    try:
        save_login_state()
        cookie_file = 'xiaohongshu_state.json'
        if not os.path.exists(cookie_file):
            return jsonify({"error": "登录失败，未找到 cookie 文件"}), 500

        with open(cookie_file, 'r', encoding='utf-8') as f:
            login_state = json.load(f)

        return jsonify({"message": "登录成功", "cookies": login_state.get('cookies', [])}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── 启动 ─────────────────────────────────────────────────

if __name__ == '__main__':
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    app.run(host=host, port=port, debug=debug, use_reloader=False)