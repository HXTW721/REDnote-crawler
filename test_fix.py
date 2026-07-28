#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本：验证修复后的代码是否能正常工作
"""

import sys
import os

# 添加当前目录到模块搜索路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from storage_utils import (
    initialize_storage,
    save_keyword,
    save_post,
    save_image_url,
    save_hashtags,
    save_comments
)

def test_database_connection():
    """测试数据库连接"""
    print("\n===== 测试数据库连接 =====")
    try:
        # 初始化存储组件
        initialize_storage()
        print("✅ 数据库连接测试通过")
        return True
    except Exception as e:
        print(f"❌ 数据库连接测试失败: {e}")
        return False

def test_save_keyword():
    """测试保存关键词"""
    print("\n===== 测试保存关键词 =====")
    try:
        keyword_id = save_keyword("测试关键词")
        print(f"✅ 保存关键词成功，ID: {keyword_id}")
        return keyword_id
    except Exception as e:
        print(f"❌ 保存关键词失败: {e}")
        return None

def test_save_post(keyword_id):
    """测试保存帖子"""
    print("\n===== 测试保存帖子 =====")
    try:
        # 创建测试帖子数据
        post_data = {
            'note_url': 'https://www.xiaohongshu.com/explore/123456',
            'title': '测试帖子标题',
            'content': '测试帖子内容',
            'interaction': {
                'like_count': 100,
                'collect_count': 50,
                'comment_count': 20
            },
            'author': {
                'name': '测试作者'
            }
        }
        
        post_id = save_post(post_data, keyword_id)
        print(f"✅ 保存帖子成功，ID: {post_id}")
        return post_id
    except Exception as e:
        print(f"❌ 保存帖子失败: {e}")
        return None

def test_save_image_url(post_id):
    """测试保存图片URL"""
    print("\n===== 测试保存图片URL =====")
    try:
        image_url = "https://example.com/image.jpg"
        original_url = "https://example.com/original.jpg"
        image_id = save_image_url(post_id, image_url, original_url, 0)
        print(f"✅ 保存图片URL成功，ID: {image_id}")
        return True
    except Exception as e:
        print(f"❌ 保存图片URL失败: {e}")
        return False

def test_save_hashtags(post_id):
    """测试保存话题标签"""
    print("\n===== 测试保存话题标签 =====")
    try:
        hashtags = ["#测试话题1", "#测试话题2", "#测试话题3"]
        save_hashtags(post_id, hashtags)
        print(f"✅ 保存话题标签成功")
        return True
    except Exception as e:
        print(f"❌ 保存话题标签失败: {e}")
        return False

def test_save_comments(post_id):
    """测试保存评论"""
    print("\n===== 测试保存评论 =====")
    try:
        comments = [
            {
                'user_name': '测试用户1',
                'content': '测试评论内容1',
                'like_count': 10,
                'is_author': False,
                'is_top': False
            },
            {
                'user_name': '测试用户2',
                'content': '测试评论内容2',
                'like_count': 5,
                'is_author': True,
                'is_top': True
            }
        ]
        save_comments(post_id, comments)
        print(f"✅ 保存评论成功")
        return True
    except Exception as e:
        print(f"❌ 保存评论失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试修复后的代码...")
    
    # 测试数据库连接
    if not test_database_connection():
        print("\n❌ 测试失败: 数据库连接失败")
        return 1
    
    # 测试保存关键词
    keyword_id = test_save_keyword()
    if not keyword_id:
        print("\n❌ 测试失败: 保存关键词失败")
        return 1
    
    # 测试保存帖子
    post_id = test_save_post(keyword_id)
    if not post_id:
        print("\n❌ 测试失败: 保存帖子失败")
        return 1
    
    # 测试保存图片URL
    if not test_save_image_url(post_id):
        print("\n❌ 测试失败: 保存图片URL失败")
        return 1
    
    # 测试保存话题标签
    if not test_save_hashtags(post_id):
        print("\n❌ 测试失败: 保存话题标签失败")
        return 1
    
    # 测试保存评论
    if not test_save_comments(post_id):
        print("\n❌ 测试失败: 保存评论失败")
        return 1
    
    print("\n✅ 所有测试通过！修复后的代码可以正常工作")
    return 0

if __name__ == "__main__":
    sys.exit(main())