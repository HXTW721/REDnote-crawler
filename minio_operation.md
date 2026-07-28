# Minio 操作文档

## 1. Minio 存储方案设计

### 1.1 存储桶设计
- **桶名称**：`xiaohongshu-images`
- **用途**：存储所有从小红书爬取的图片
- **访问权限**：公开读取（public-read），确保可以通过URL直接访问图片

### 1.2 图片存储结构
采用分层目录结构存储图片，便于管理和查询：
```
xiaohongshu-images/  # 桶名称
├── 美食/            # 关键词目录
│   ├── 123/        # 帖子ID目录
│   │   ├── 0.jpg   # 图片0
│   │   ├── 1.jpg   # 图片1
│   │   └── ...
│   ├── 456/        # 另一个帖子ID目录
│   │   ├── 0.jpg
│   │   └── ...
│   └── ...
├── 旅行/            # 另一个关键词目录
│   └── ...
└── ...
```

### 1.3 图片命名规则
- **格式**：`{keyword}/{post_id}/{image_order}.{extension}`
- **说明**：
  - `{keyword}`：搜索关键词，如"美食"、"旅行"等
  - `{post_id}`：帖子在数据库中的ID
  - `{image_order}`：图片在帖子中的顺序，从0开始
  - `{extension}`：图片扩展名，如jpg、png等
- **示例**：`美食/123/0.jpg`、`旅行/456/1.png`

### 1.4 图片URL格式
- **Minio URL**：`http://localhost:9000/xiaohongshu-images/{keyword}/{post_id}/{image_order}.{extension}`
- **示例**：`http://localhost:9000/xiaohongshu-images/美食/123/0.jpg`

## 2. Minio 安装和启动

### 2.1 下载 Minio
1. 访问 Minio 官网：https://min.io/download
2. 下载适合 Windows 系统的 Minio 服务器程序
3. 将下载的 `minio.exe` 文件保存到本地目录，如 `d:\minio`

### 2.2 启动 Minio 服务器
1. 打开命令提示符（CMD）或 PowerShell
2. 进入 Minio 程序所在目录：`cd d:\minio`
3. 创建数据存储目录：`mkdir -p data`
4. 启动 Minio 服务器：
   ```powershell
   minio.exe server data --console-address :9001
   ```
5. 启动成功后，会显示访问地址和默认登录信息：
   ```
   Console: http://localhost:9001
   API: http://localhost:9000
   
   AccessKey: minioadmin
   SecretKey: minioadmin
   ```

### 2.3 访问 Minio 控制台
1. 打开浏览器，访问：http://localhost:9001
2. 使用默认用户名和密码登录：
   - 用户名：minioadmin
   - 密码：minioadmin

## 3. Minio 配置

### 3.1 创建存储桶
1. 登录 Minio 控制台
2. 点击左侧导航栏的 "Buckets" 选项
3. 点击 "Create Bucket" 按钮
4. 输入桶名称：`xiaohongshu-images`
5. 点击 "Create" 按钮

### 3.2 配置桶访问权限
1. 选择刚创建的 `xiaohongshu-images` 桶
2. 点击 "Permissions" 标签
3. 在 "Access Policy" 下拉菜单中选择 "public-read"
4. 点击 "Set" 按钮保存配置

### 3.3 创建访问密钥（可选）
如果需要单独的访问密钥用于程序访问，可以创建新的访问密钥：
1. 点击右上角的用户头像
2. 选择 "Service Accounts"
3. 点击 "Create Service Account"
4. 输入描述信息，如 "Xiaohongshu Crawler"
5. 点击 "Create"
6. 保存生成的 Access Key 和 Secret Key

## 4. Minio 图片上传操作

### 4.1 使用 Minio 客户端上传图片
1. 下载 Minio 客户端（mc）：https://min.io/download
2. 配置客户端：
   ```powershell
   mc.exe alias set local http://localhost:9000 minioadmin minioadmin
   ```
3. 上传图片：
   ```powershell
   mc.exe cp local_file.jpg local/xiaohongshu-images/美食/123/0.jpg
   ```

### 4.2 使用 Python SDK 上传图片
1. 安装 Minio Python SDK：
   ```powershell
   pip install minio
   ```

2. 上传图片代码示例：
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
   
   # 上传图片函数
   def upload_image_to_minio(keyword, post_id, image_order, image_path):
       bucket_name = "xiaohongshu-images"
       file_extension = image_path.split(".")[-1].lower()
       object_name = f"{keyword}/{post_id}/{image_order}.{file_extension}"
       
       try:
           # 检查桶是否存在，如果不存在则创建
           if not minio_client.bucket_exists(bucket_name):
               minio_client.make_bucket(bucket_name)
               print(f"桶 {bucket_name} 创建成功")
           
           # 设置桶的访问策略为公开读取
           policy = {
               "Version": "2012-10-17",
               "Statement": [
                   {
                       "Effect": "Allow",
                       "Principal": {"AWS": ["*"]},
                       "Action": ["s3:GetObject"],
                       "Resource": [f"arn:aws:s3:::{bucket_name}/*"]
                   }
               ]
           }
           minio_client.set_bucket_policy(bucket_name, str(policy))
           
           # 上传图片
           minio_client.fput_object(
               bucket_name,
               object_name,
               image_path,
           )
           
           # 生成图片 URL
           image_url = f"http://localhost:9000/{bucket_name}/{object_name}"
           print(f"图片上传成功: {image_url}")
           return image_url
           
       except S3Error as e:
           print(f"图片上传失败: {e}")
           return None
   ```

## 5. 图片访问和管理

### 5.1 访问图片
通过生成的 URL 直接访问图片：
```
http://localhost:9000/xiaohongshu-images/美食/123/0.jpg
```

### 5.2 查看图片列表
1. 登录 Minio 控制台
2. 选择 `xiaohongshu-images` 桶
3. 浏览不同关键词目录和帖子目录，查看图片列表

### 5.3 删除图片
1. 使用 Minio 控制台删除
2. 使用 Minio 客户端删除：
   ```powershell
   mc.exe rm local/xiaohongshu-images/美食/123/0.jpg
   ```

## 6. 常见问题解决

### 6.1 Minio 无法启动
- 检查端口是否被占用：9000（API）和9001（控制台）
- 确保数据存储目录存在且有读写权限

### 6.2 图片无法访问
- 检查桶的访问权限是否设置为公开读取
- 检查图片URL是否正确
- 确保Minio服务器正在运行

### 6.3 上传图片失败
- 检查Minio客户端或SDK配置是否正确
- 确保网络连接正常
- 检查文件路径是否正确
- 检查是否有足够的存储空间

## 7. 最佳实践

1. **定期备份**：定期备份Minio数据目录，防止数据丢失
2. **监控存储**：监控Minio的存储空间使用情况，及时扩容
3. **安全配置**：在生产环境中，使用强密码和SSL证书
4. **访问控制**：根据实际需求设置适当的访问权限
5. **日志管理**：启用Minio日志，便于故障排查和审计
