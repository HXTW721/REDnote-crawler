#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修复后的save_comments函数
"""

import sys
import os

# 添加当前目录到模块搜索路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from storage_utils import (
    initialize_storage,
    save_comments
)

def test_save_comments_without_table():
    """测试当comments表不存在时，save_comments函数是否能正常处理"""
    print("\n===== 测试save_comments函数（无表情况）=====")
    try:
        # 初始化存储组件
        initialize_storage()
        
        # 测试数据
        post_id = 1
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
        
        # 调用save_comments函数
        save_comments(post_id, comments)
        
        print("✅ save_comments函数测试通过！即使comments表不存在，程序也能正常运行")
        return True
    except Exception as e:
        print(f"❌ save_comments函数测试失败: {e}")
        return False

if __name__ == "__main__":
    print("开始测试修复后的save_comments函数...")
    
    success = test_save_comments_without_table()
    
    if success:
        print("\n🎉 所有测试通过！修复已生效")
        sys.exit(0)
    else:
        print("\n❌ 测试失败！修复未生效")
        sys.exit(1)