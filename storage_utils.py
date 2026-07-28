from minio import Minio
from minio.error import S3Error
import mysql.connector
import os
import uuid
from datetime import datetime
import json
from dotenv import load_dotenv

# 加载 .env 文件（如果存在）
load_dotenv()

# 配置信息（优先从环境变量读取，兜底默认值）
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET_NAME = os.getenv("MINIO_BUCKET", "xiaohongshu-images")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() == "true"

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "xiaohongshu_crawl")

# 初始化MinIO客户端
minio_client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=MINIO_SECURE
)

# 确保桶存在
def ensure_bucket_exists():
    """确保MinIO桶存在，如果不存在则创建"""
    try:
        if not minio_client.bucket_exists(MINIO_BUCKET_NAME):
            minio_client.make_bucket(MINIO_BUCKET_NAME)
            print(f"✅ 已创建MinIO桶: {MINIO_BUCKET_NAME}")
        else:
            print(f"✅ MinIO桶已存在: {MINIO_BUCKET_NAME}")
    except S3Error as e:
        print(f"❌ 创建MinIO桶失败: {e}")
        raise

# 上传图片到MinIO
def upload_image_to_minio(image_data, image_name):
    """上传图片数据到MinIO并返回访问URL"""
    try:
        # 生成唯一的对象名
        object_name = f"images/{uuid.uuid4()}_{image_name}"
        
        # 如果是bytes对象，包装成BytesIO对象
        if isinstance(image_data, bytes):
            from io import BytesIO
            image_data = BytesIO(image_data)
        
        # 上传图片
        minio_client.put_object(
            MINIO_BUCKET_NAME,
            object_name,
            data=image_data,
            length=len(image_data.getvalue() if hasattr(image_data, 'getvalue') else image_data.read()),
            content_type="image/jpeg"
        )
        
        # 生成访问URL
        image_url = f"http://{MINIO_ENDPOINT}/{MINIO_BUCKET_NAME}/{object_name}"
        print(f"✅ 图片已上传到MinIO: {image_url}")
        
        return image_url
    except S3Error as e:
        print(f"❌ 上传图片到MinIO失败: {e}")
        raise
    except Exception as e:
        print(f"❌ 处理图片失败: {e}")
        raise

# 初始化MySQL连接
def get_mysql_connection():
    """获取MySQL数据库连接"""
    try:
        connection = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )
        return connection
    except mysql.connector.Error as e:
        print(f"❌ 连接MySQL数据库失败: {e}")
        raise

# 保存关键词到数据库
def save_keyword(keyword):
    """保存搜索关键词到数据库并返回关键词ID"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor()
        
        # 检查关键词是否已存在
        cursor.execute("SELECT id FROM keywords WHERE keyword = %s", (keyword,))
        existing_keyword = cursor.fetchone()
        
        if existing_keyword:
            print(f"✅ 关键词 '{keyword}' 已存在，ID: {existing_keyword[0]}")
            return existing_keyword[0]
        
        # 插入新关键词
        insert_query = "INSERT INTO keywords (keyword, created_at) VALUES (%s, %s)"
        cursor.execute(insert_query, (keyword, datetime.now()))
        connection.commit()
        
        keyword_id = cursor.lastrowid
        print(f"✅ 关键词 '{keyword}' 已保存到数据库，ID: {keyword_id}")
        
        return keyword_id
    except mysql.connector.Error as e:
        print(f"❌ 保存关键词到数据库失败: {e}")
        raise
    finally:
        if connection:
            connection.close()

# 保存帖子到数据库
def save_post(post_data, keyword_id):
    """保存帖子信息到数据库并返回帖子ID"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor()
        
        # 检查帖子是否已存在
        cursor.execute("SELECT id FROM posts WHERE post_url = %s", (post_data['note_url'],))
        existing_post = cursor.fetchone()
        
        if existing_post:
            print(f"✅ 帖子已存在，ID: {existing_post[0]}")
            return existing_post[0]
        
        # 插入新帖子
        insert_query = """
        INSERT INTO posts (keyword_id, post_url, title, content, likes_count, collections_count, comments_count, author, publish_time, crawl_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(insert_query, (
            keyword_id,
            post_data['note_url'],
            post_data['title'],
            post_data['content'],
            post_data['interaction']['like_count'],
            post_data['interaction']['collect_count'],
            post_data['interaction']['comment_count'],
            post_data['author']['name'] if 'author' in post_data and 'name' in post_data['author'] else None,
            datetime.now(),
            datetime.now()
        ))
        
        connection.commit()
        post_id = cursor.lastrowid
        print(f"✅ 帖子已保存到数据库，ID: {post_id}")
        
        return post_id
    except mysql.connector.Error as e:
        print(f"❌ 保存帖子到数据库失败: {e}")
        raise
    finally:
        if connection:
            connection.close()

# 保存图片URL到数据库
def save_image_url(post_id, image_url, original_url, image_order):
    """保存图片URL到数据库"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor()
        
        # 检查图片是否已存在
        cursor.execute("SELECT id FROM images WHERE post_id = %s AND image_url = %s", (post_id, image_url))
        existing_image = cursor.fetchone()
        
        if existing_image:
            print(f"✅ 图片已存在，ID: {existing_image[0]}")
            return existing_image[0]
        
        # 插入新图片
        insert_query = """
        INSERT INTO images (post_id, image_url, image_name, image_order, created_at)
        VALUES (%s, %s, %s, %s, %s)
        """
        
        # 从URL中提取图片名称
        image_name = original_url.split('/')[-1] if original_url else None
        
        cursor.execute(insert_query, (
            post_id,
            image_url,
            image_name,
            image_order,
            datetime.now()
        ))
        
        connection.commit()
        image_id = cursor.lastrowid
        print(f"✅ 图片URL已保存到数据库，ID: {image_id}")
        
        return image_id
    except mysql.connector.Error as e:
        print(f"❌ 保存图片URL到数据库失败: {e}")
        raise
    finally:
        if connection:
            connection.close()

# 保存话题标签到数据库
def save_hashtags(post_id, hashtags):
    """保存话题标签到数据库"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor()
        
        for tag in hashtags:
            # 检查话题是否已存在
            cursor.execute("SELECT id FROM topics WHERE topic_name = %s", (tag,))
            existing_topic = cursor.fetchone()
            
            if existing_topic:
                topic_id = existing_topic[0]
            else:
                # 插入新话题
                insert_tag_query = "INSERT INTO topics (topic_name, created_at) VALUES (%s, %s)"
                cursor.execute(insert_tag_query, (tag, datetime.now()))
                connection.commit()
                topic_id = cursor.lastrowid
            
            # 检查帖子-话题关联是否已存在
            cursor.execute("SELECT post_id, topic_id FROM post_topics WHERE post_id = %s AND topic_id = %s", (post_id, topic_id))
            existing_association = cursor.fetchone()
            
            if not existing_association:
                # 插入帖子-话题关联
                insert_assoc_query = "INSERT INTO post_topics (post_id, topic_id) VALUES (%s, %s)"
                cursor.execute(insert_assoc_query, (post_id, topic_id))
                connection.commit()
        
        print(f"✅ {len(hashtags)}个话题标签已保存到数据库")
    except mysql.connector.Error as e:
        print(f"❌ 保存话题标签到数据库失败: {e}")
        raise
    finally:
        if connection:
            connection.close()

# 保存评论到数据库
def save_comments(post_id, comments):
    """保存评论到数据库"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor()
        
        # 检查comments表是否存在
        cursor.execute("SHOW TABLES LIKE 'comments'")
        if not cursor.fetchone():
            print("⚠️  comments表不存在，跳过保存评论")
            return
        
        count = 0
        for comment in comments:
            try:
                # 检查评论是否已存在
                cursor.execute("SELECT id FROM comments WHERE post_id = %s AND content = %s", (post_id, comment['content']))
                existing_comment = cursor.fetchone()
                
                if existing_comment:
                    continue
                
                # 插入新评论
                insert_query = """
                INSERT INTO comments (post_id, user_name, content, like_count, is_author, is_top, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                
                cursor.execute(insert_query, (
                    post_id,
                    comment['user_name'],
                    comment['content'],
                    comment['like_count'],
                    comment['is_author'],
                    comment['is_top'],
                    datetime.now()
                ))
                count += 1
            except Exception as e:
                print(f"⚠️  保存单条评论失败: {e}")
                continue
        
        connection.commit()
        print(f"✅ {count}条评论已保存到数据库")
    except mysql.connector.Error as e:
        print(f"⚠️  保存评论到数据库失败: {e}")
        # 不再抛出异常，允许程序继续运行
    except Exception as e:
        print(f"⚠️  保存评论时发生未知错误: {e}")
        # 不再抛出异常，允许程序继续运行
    finally:
        if connection:
            connection.close()

# 获取所有关键词
def get_all_keywords():
    """从数据库中获取所有已执行过的关键词"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor()
        
        # 查询所有关键词
        cursor.execute("SELECT keyword FROM keywords ORDER BY created_at DESC")
        keywords = [row[0] for row in cursor.fetchall()]
        
        return keywords
    except mysql.connector.Error as e:
        print(f"❌ 查询关键词列表失败: {e}")
        return []
    finally:
        if connection:
            connection.close()


def is_post_crawled(post_url: str, max_age_hours: int = 24) -> bool:
    """检查帖子是否已在最近 N 小时内爬取过，避免重复爬取。

    Args:
        post_url: 帖子 URL
        max_age_hours: 最大有效时长（小时），默认 24h

    Returns:
        True 表示已爬取且未过期，False 表示未爬取或已过期
    """
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor()
        cursor.execute(
            "SELECT crawl_time FROM posts WHERE post_url = %s ORDER BY crawl_time DESC LIMIT 1",
            (post_url,),
        )
        row = cursor.fetchone()
        if row:
            from datetime import timedelta
            elapsed = datetime.now() - row[0]
            if elapsed < timedelta(hours=max_age_hours):
                print(f"✅ 帖子已在 {elapsed.seconds//60} 分钟前爬取过，跳过")
                return True
            else:
                print(f"⏳ 帖子上次爬取距今 {elapsed.days} 天，将重新爬取")
                return False
        return False
    except mysql.connector.Error as e:
        print(f"⚠️  检查帖子状态失败: {e}")
        return False  # 查不到就重新爬
    finally:
        if connection:
            connection.close()


# 根据关键词查询详细爬取数据
def get_crawl_data_by_keyword(keyword):
    """根据关键词查询详细的爬取数据，包含图片URL"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor(dictionary=True)
        
        # 1. 查询关键词对应的ID
        cursor.execute("SELECT id FROM keywords WHERE keyword = %s", (keyword,))
        keyword_result = cursor.fetchone()
        if not keyword_result:
            print(f"❌ 未找到关键词 '{keyword}'")
            return []
        
        keyword_id = keyword_result['id']
        
        # 2. 查询该关键词下的所有帖子
        cursor.execute("""
            SELECT id, title, content, post_url, likes_count, comments_count, collections_count, author, publish_time, crawl_time
            FROM posts 
            WHERE keyword_id = %s 
            ORDER BY crawl_time DESC
        """, (keyword_id,))
        
        posts = cursor.fetchall()
        result = []
        
        for post in posts:
            post_id = post['id']
            
            # 3. 查询该帖子的所有图片
            cursor.execute("""
                SELECT image_url, image_name, image_order
                FROM images 
                WHERE post_id = %s 
                ORDER BY image_order
            """, (post_id,))
            
            images = cursor.fetchall()
            post['images'] = images
            
            # 4. 查询该帖子的所有评论
            cursor.execute("""
                SELECT id, user_name AS commenter, content AS comment_content, created_at AS comment_time, like_count AS likes_count
                FROM comments 
                WHERE post_id = %s 
                ORDER BY created_at DESC
            """, (post_id,))
            
            comments = cursor.fetchall()
            post['comments'] = comments
            result.append(post)
        
        return result
    except mysql.connector.Error as e:
        print(f"❌ 查询爬取数据失败: {e}")
        return []
    finally:
        if connection:
            connection.close()

# 初始化所有存储组件
def initialize_storage():
    """初始化MinIO和数据库"""
    try:
        ensure_bucket_exists()
        print("✅ 存储组件初始化完成")
    except Exception as e:
        print(f"❌ 存储组件初始化失败: {e}")
        raise

# 主函数（用于测试）
if __name__ == "__main__":
    # 测试存储组件
    try:
        initialize_storage()
        
        # 测试关键词保存
        keyword_id = save_keyword("美食")
        
        print("✅ 所有测试通过")
    except Exception as e:
        print(f"❌ 测试失败: {e}")
