# -*- coding: utf-8 -*-
"""
测试/api/crawl/result接口是否返回评论数据
"""
import json
import requests
from datetime import datetime
from storage_utils import save_keyword, save_post, save_image_url, save_comments, initialize_storage

def test_comment_in_result_api():
    """测试结果查询接口是否返回评论数据"""
    # 初始化存储
    initialize_storage()
    
    # 测试关键词
    test_keyword = "测试关键词_comment_api"
    
    try:
        print("=== 测试/api/crawl/result接口评论数据 ===")
        
        # 1. 保存测试数据
        print("1. 保存测试数据...")
        
        # 保存关键词
        keyword_id = save_keyword(test_keyword)
        print(f"   关键词 '{test_keyword}' 保存成功，ID: {keyword_id}")
        
        # 保存测试帖子
        test_post = {
            'title': '测试帖子标题_comment',
            'content': '测试帖子内容_comment',
            'note_url': 'https://www.example.com/test-note-comment',
            'interaction': {
                'like_count': 100,
                'comment_count': 2,
                'collect_count': 5
            },
            'author': {
                'name': '测试作者_comment'
            },
            'publish_time': datetime.now(),
            'crawl_time': datetime.now()
        }
        
        post_id = save_post(test_post, keyword_id)
        print(f"   测试帖子保存成功，ID: {post_id}")
        
        # 保存测试图片
        test_images = [
            {
                'image_url': 'https://image.example.com/test-image-1-comment.jpg',
                'image_name': 'test-image-1-comment.jpg',
                'image_order': 1
            }
        ]
        
        for image in test_images:
            save_image_url(post_id, image['image_url'], image['image_name'], image['image_order'])
            print(f"   图片 '{image['image_name']}' 保存成功")
        
        # 保存测试评论
        test_comments = [
            {
                'user_name': '评论者1',
                'content': '这是第一条测试评论',
                'created_at': datetime.now(),
                'like_count': 5,
                'is_author': 0,
                'is_top': 0
            },
            {
                'user_name': '评论者2',
                'content': '这是第二条测试评论',
                'created_at': datetime.now(),
                'like_count': 3,
                'is_author': 0,
                'is_top': 0
            }
        ]
        
        save_comments(post_id, test_comments)
        print(f"   测试评论保存成功，共 {len(test_comments)} 条评论")
        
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
                print(f"   第一篇帖子评论数量: {len(first_post.get('comments', []))}")
                
                # 输出评论信息
                for comment in first_post.get('comments', []):
                    print(f"     评论者: {comment.get('commenter')}, 内容: {comment.get('comment_content')}, 点赞数: {comment.get('likes_count')}")
                
                if len(first_post.get('comments', [])) > 0:
                    print("\n✅ 接口已成功返回评论数据！")
                else:
                    print("\n❌ 接口未返回评论数据！")
            
        else:
            print(f"   ❌ API请求失败: {response_data.get('error')}")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False

if __name__ == "__main__":
    test_comment_in_result_api()
