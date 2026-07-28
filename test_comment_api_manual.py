# -*- coding: utf-8 -*-
"""
手动测试/api/crawl/result接口是否返回评论数据
"""
import requests
import json

def test_comment_api_manual():
    """手动测试API接口是否返回评论数据"""
    try:
        print("=== 手动测试/api/crawl/result接口评论数据 ===")
        
        # 测试关键词
        test_keyword = "测试关键词_comment_api"
        
        # 构建API请求URL
        api_url = f"http://localhost:5000/api/crawl/result?keyword={test_keyword}"
        
        # 发送GET请求
        print(f"\n发送API请求: {api_url}")
        response = requests.get(api_url)
        
        # 检查响应状态码
        print(f"\nAPI响应状态码: {response.status_code}")
        
        # 打印完整响应内容
        print(f"\nAPI响应内容:")
        response_data = response.json()
        print(json.dumps(response_data, ensure_ascii=False, indent=2))
        
        # 检查评论数据
        if response_data.get('result'):
            first_post = response_data['result'][0]
            comments = first_post.get('comments', [])
            print(f"\n第一篇帖子评论数量: {len(comments)}")
            
            if comments:
                print("\n✅ API接口已成功返回评论数据！")
            else:
                print("\n❌ API接口未返回评论数据！")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")

if __name__ == "__main__":
    test_comment_api_manual()
