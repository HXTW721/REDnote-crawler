from playwright.sync_api import sync_playwright
import time


# 获取登录信息，用于后续爬取
def save_login_state():
    with sync_playwright() as p:
        # 启动一个可见的浏览器，显式指定Chrome路径（解决Flask中找不到浏览器的问题）
        browser = p.chromium.launch(
            headless=False,
            executable_path='C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'  # Chrome默认安装路径
        )
        # 创建一个新的浏览器上下文（类似于无痕会话，但我们可以保存它）
        context = browser.new_context()
        page = context.new_page()

        # 1. 导航到小红书登录页
        page.goto('https://www.xiaohongshu.com/search_result?keyword=%25E7%25BE%258E%25E9%25A3%259F&source=unknown&type=51',wait_until="networkidle",timeout=60000)

        print('请在弹出的浏览器页面中完成登录（扫码或密码）...')

        # 2. 等待用户完成登录（使用自动等待而非手动输入）
        print('请在弹出的浏览器页面中完成登录（扫码或密码）...')
        # 使用page.wait_for_timeout代替input，让用户有足够时间完成登录
        page.wait_for_timeout(20000)  # 等待30秒，足够用户完成登录

        # 3. 登录成功后，将整个上下文的状态（包括所有Cookies等）保存到文件
        context.storage_state(path='xiaohongshu_state.json')
        print(f'登录状态已成功保存至：xiaohongshu_state.json')
        page.wait_for_timeout(7000)

        browser.close()

if __name__ == '__main__':
    save_login_state()