# -*- coding: utf-8 -*-
"""
测试/api/crawl/result接口功能
"""
import json
import requests
from datetime import datetime
from storage_utils import save_keyword, save_post, save_image_url, initialize_storage

def test_result_api():
    """测试结果查询接口"""
    # 初始化存储
    initialize_storage()
    
    # 测试关键词
    test_keyword = "测试关键词_result_api"
    
    try:
        print("=== 测试/api/crawl/result接口 ===")
        
        # 1. 保存测试数据
        print("1. 保存测试数据...")
        
        # 保存关键词
        keyword_id = save_keyword(test_keyword)
        print(f"   关键词 '{test_keyword}' 保存成功，ID: {keyword_id}")
        
        # 保存测试帖子
        test_post = {
            'title': '测试帖子标题',
            'content': '测试帖子内容',
            'note_url': 'https://www.example.com/test-note',
            'interaction': {
                'like_count': 100,
                'comment_count': 10,
                'collect_count': 5
            },
            'author': {
                'name': '测试作者'
            },
            'publish_time': datetime.now(),
            'crawl_time': datetime.now()
        }
        
        post_id = save_post(test_post, keyword_id)
        print(f"   测试帖子保存成功，ID: {post_id}")
        
        # 保存测试图片
        test_images = [
            {
                'image_url': 'https://image.example.com/test-image-1.jpg',
                'image_name': 'test-image-1.jpg',
                'image_order': 1
            },
            {
                'image_url': 'https://image.example.com/test-image-2.jpg',
                'image_name': 'test-image-2.jpg',
                'image_order': 2
            }
        ]
        
        for image in test_images:
            save_image_url(post_id, image['image_url'], image['image_name'], image['image_order'])
            print(f"   图片 '{image['image_name']}' 保存成功")
        
        # 2. 测试API接口
        print("\n2. 测试API接口...")
        
        # 构建API请求URL
        api_url = f"http://localhost:5000/api/crawl/result?keyword={test_keyword}"
        
        # 发送GET请求
        response = requests.get(api_url)
        response_data = response.json()
        
        # 检查响应状态码
        print(f"   API响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            print("   API请求成功！")
            
            # 检查返回数据结构
            print(f"   返回的关键词: {response_data.get('keyword')}")
            print(f"   返回的帖子数量: {len(response_data.get('result', []))}")
            
            if response_data.get('result'):
                # 输出第一篇帖子信息
                first_post = response_data['result'][0]
                print(f"   第一篇帖子标题: {first_post.get('title')}")
                print(f"   第一篇帖子内容: {first_post.get('content')}")
                print(f"   第一篇帖子图片数量: {len(first_post.get('images', []))}")
                
                # 输出图片信息
                for image in first_post.get('images', []):
                    print(f"     图片URL: {image.get('image_url')}, 名称: {image.get('image_name')}, 顺序: {image.get('image_order')}")
            
            print("\n✅ /api/crawl/result接口测试通过！")
        else:
            print(f"   ❌ API请求失败: {response_data.get('error')}")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False

if __name__ == "__main__":
    test_result_api()
