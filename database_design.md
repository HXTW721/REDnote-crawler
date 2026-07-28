# 数据库设计文档

## 1. 数据库表结构

### 1.1 关键词表 (`keywords`)
用于存储搜索关键词信息

| 字段名 | 数据类型 | 约束 | 描述 |
|--------|----------|------|------|
| `id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | 关键词ID |
| `keyword` | `VARCHAR(255)` | `UNIQUE, NOT NULL` | 搜索关键词 |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 创建时间 |
| `updated_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP` | 更新时间 |

### 1.2 帖子表 (`posts`)
用于存储爬取的帖子信息，关联到关键词

| 字段名 | 数据类型 | 约束 | 描述 |
|--------|----------|------|------|
| `id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | 帖子ID |
| `keyword_id` | `INT` | `FOREIGN KEY REFERENCES keywords(id)` | 关联的关键词ID |
| `post_url` | `VARCHAR(255)` | `UNIQUE, NOT NULL` | 帖子详情页URL |
| `title` | `VARCHAR(255)` | `NOT NULL` | 帖子标题 |
| `content` | `TEXT` | | 帖子内容 |
| `likes_count` | `INT` | `DEFAULT 0` | 点赞数 |
| `comments_count` | `INT` | `DEFAULT 0` | 评论数 |
| `collections_count` | `INT` | `DEFAULT 0` | 收藏数 |
| `author` | `VARCHAR(100)` | | 作者 |
| `publish_time` | `DATETIME` | | 发布时间 |
| `crawl_time` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 爬取时间 |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 创建时间 |
| `updated_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP` | 更新时间 |

### 1.3 图片表 (`images`)
用于存储帖子的图片信息，关联到帖子，保存minio的图片URL

| 字段名 | 数据类型 | 约束 | 描述 |
|--------|----------|------|------|
| `id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | 图片ID |
| `post_id` | `INT` | `FOREIGN KEY REFERENCES posts(id)` | 关联的帖子ID |
| `image_url` | `VARCHAR(255)` | `NOT NULL` | 图片在minio中的URL |
| `image_name` | `VARCHAR(255)` | | 图片名称 |
| `image_order` | `INT` | `DEFAULT 0` | 图片顺序 |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 创建时间 |

### 1.4 话题表 (`topics`)
用于存储帖子的话题标签

| 字段名 | 数据类型 | 约束 | 描述 |
|--------|----------|------|------|
| `id` | `INT` | `PRIMARY KEY, AUTO_INCREMENT` | 话题ID |
| `topic_name` | `VARCHAR(100)` | `UNIQUE, NOT NULL` | 话题名称 |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 创建时间 |

### 1.5 帖子话题关联表 (`post_topics`)
用于关联帖子和话题

| 字段名 | 数据类型 | 约束 | 描述 |
|--------|----------|------|------|
| `post_id` | `INT` | `FOREIGN KEY REFERENCES posts(id), PRIMARY KEY` | 帖子ID |
| `topic_id` | `INT` | `FOREIGN KEY REFERENCES topics(id), PRIMARY KEY` | 话题ID |

## 2. 数据库表关系

- 一个关键词可以对应多个帖子（一对多关系）
- 一个帖子可以对应多个图片（一对多关系）
- 一个帖子可以对应多个话题，一个话题可以对应多个帖子（多对多关系）

## 3. 索引设计

### 3.1 关键词表索引
- `keyword` 字段添加唯一索引，确保关键词不重复

### 3.2 帖子表索引
- `keyword_id` 字段添加索引，提高按关键词查询效率
- `post_url` 字段添加唯一索引，确保帖子不重复
- `crawl_time` 字段添加索引，提高按爬取时间查询效率

### 3.3 图片表索引
- `post_id` 字段添加索引，提高按帖子查询图片效率

## 4. 数据查询示例

### 4.1 通过关键词查询帖子
```sql
SELECT p.* 
FROM posts p 
JOIN keywords k ON p.keyword_id = k.id 
WHERE k.keyword = '美食' 
ORDER BY p.crawl_time DESC;
```

### 4.2 查询某个关键词下的所有帖子和图片
```sql
SELECT p.id, p.title, i.image_url 
FROM posts p 
JOIN keywords k ON p.keyword_id = k.id 
JOIN images i ON p.id = i.post_id 
WHERE k.keyword = '美食' 
ORDER BY p.id, i.image_order;
```

## 5. 图片存储方案

### 5.1 Minio 存储结构
- 创建一个名为 `xiaohongshu-images` 的桶
- 图片命名规则：`{keyword}/{post_id}/{image_order}.jpg`
- 示例：`美食/123/0.jpg`、`美食/123/1.jpg`

### 5.2 图片URL格式
- Minio URL格式：`http://localhost:9000/xiaohongshu-images/{keyword}/{post_id}/{image_order}.jpg`

## 6. Minio 操作流程

### 6.1 安装和启动 Minio
1. 下载 Minio 客户端和服务器
2. 创建数据存储目录：`mkdir -p d:/minio/data`
3. 启动 Minio 服务器：`minio.exe server d:/minio/data --console-address :9001`
4. 访问 Minio 控制台：`http://localhost:9001`，默认用户名和密码：minioadmin/minioadmin

### 6.2 创建桶
1. 登录 Minio 控制台
2. 点击 "Create Bucket" 按钮
3. 输入桶名称：`xiaohongshu-images`
4. 点击 "Create" 按钮

### 6.3 配置访问权限
1. 点击桶名称进入桶设置
2. 点击 "Access Policy" 标签
3. 设置桶的访问策略为 "public" 或根据需要配置细粒度权限

### 6.4 上传图片
1. 使用 Minio 客户端或 Python SDK 上传图片
2. 图片命名遵循上述规则
3. 获取图片 URL 并保存到数据库

## 7. Python 代码示例

### 7.1 数据库连接和操作示例
```python
import mysql.connector
from mysql.connector import Error

# 连接数据库
def create_db_connection(host_name, user_name, user_password, db_name):
    connection = None
    try:
        connection = mysql.connector.connect(
            host=host_name,
            user=user_name,
            passwd=user_password,
            database=db_name
        )
        print("MySQL数据库连接成功")
    except Error as e:
        print(f"连接错误: {e}")
    return connection

# 执行SQL查询
def execute_query(connection, query):
    cursor = connection.cursor()
    try:
        cursor.execute(query)
        connection.commit()
        print("查询执行成功")
    except Error as e:
        print(f"执行错误: {e}")

# 插入关键词
def insert_keyword(connection, keyword):
    query = f"INSERT INTO keywords (keyword) VALUES ('{keyword}') ON DUPLICATE KEY UPDATE updated_at = CURRENT_TIMESTAMP"
    execute_query(connection, query)
```

### 7.2 Minio 上传图片示例
```python
from minio import Minio
from minio.error import S3Error

# 连接 Minio 服务器
minio_client = Minio(
    "localhost:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False
)

# 上传图片到 Minio
def upload_image_to_minio(minio_client, bucket_name, keyword, post_id, image_order, image_path):
    try:
        # 检查桶是否存在
        if not minio_client.bucket_exists(bucket_name):
            minio_client.make_bucket(bucket_name)
            print(f"创建桶 {bucket_name} 成功")

        # 构建对象名称
        object_name = f"{keyword}/{post_id}/{image_order}.jpg"
        
        # 上传图片
        minio_client.fput_object(
            bucket_name,
            object_name,
            image_path,
        )
        
        # 获取图片 URL
        image_url = f"http://localhost:9000/{bucket_name}/{object_name}"
        print(f"图片上传成功: {image_url}")
        return image_url
    
    except S3Error as e:
        print(f"上传失败: {e}")
        return None
```