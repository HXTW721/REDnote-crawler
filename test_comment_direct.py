# -*- coding: utf-8 -*-
"""
直接测试get_crawl_data_by_keyword函数是否返回评论数据
"""
from storage_utils import get_crawl_data_by_keyword

def test_comment_direct():
    """直接测试get_crawl_data_by_keyword函数"""
    try:
        print("=== 直接测试get_crawl_data_by_keyword函数 ===")
        
        # 测试关键词
        test_keyword = "测试关键词_comment_api"
        
        # 直接调用函数
        result = get_crawl_data_by_keyword(test_keyword)
        
        print(f"\n函数返回结果：")
        print(f"  帖子数量: {len(result)}")
        
        if result:
            # 输出第一篇帖子信息
            first_post = result[0]
            print(f"  第一篇帖子标题: {first_post.get('title')}")
            print(f"  第一篇帖子评论数量: {len(first_post.get('comments', []))}")
            
            # 输出评论信息
            for comment in first_post.get('comments', []):
                print(f"    评论者: {comment.get('commenter')}, 内容: {comment.get('comment_content')}")
                print(f"    原始评论数据: {comment}")
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")

if __name__ == "__main__":
    test_comment_direct()
