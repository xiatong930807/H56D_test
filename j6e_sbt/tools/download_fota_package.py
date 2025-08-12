
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import time
import datetime
import os
from tqdm import tqdm
import requests


def get_date(today=False):
    # 获取当前日期
    current_date = datetime.date.today()
    # 加 1 天
    if today:
        return current_date.strftime("%Y-%m-%d")
    else:
        next_day = current_date + datetime.timedelta(days=1)
        return next_day.strftime("%Y-%m-%d")


def get_daily_package(date:str, username, password):
    package_dic = {}
    edge_options = Options()
    edge_options.use_chromium = True

    # 关键配置：禁用身份验证模块
    edge_options.add_argument("--disable-features=msImplicitSignIn,msAccountSignInAssistant")
    edge_options.add_argument("--disable-single-sign-on")
    edge_options.add_argument("--ignore-certificate-errors")
    edge_options.add_argument("--allow-insecure-localhost")
    # 隐藏浏览器窗口
    edge_options.add_argument("--headless")

    # 禁用自动化提示和扩展
    edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    edge_options.add_experimental_option("useAutomationExtension", False)

    browser = webdriver.Edge(options=edge_options)

    try:
        browser.get("https://adasdevops.voyah.cn/devcloud/project-packages/J6E-PLAT/66972aa6bd8378424bbc7762/artifacts")
        # 等待特定元素加载
        WebDriverWait(browser, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="username"]'))
        )
        browser.find_element(By.XPATH, '//*[@id="username"]').send_keys(username)
        browser.find_element(By.XPATH, '//*[@id="password"]').send_keys(password)
        browser.find_element(By.XPATH, '//*[@id="kc-login"]').submit()

        try:
            # 显式等待元素可点击
            WebDriverWait(browser, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//div[@class="card___1ot01"]'))
            )

            card_elements = browser.find_elements(By.XPATH, '//div[@class="card___1ot01"]')
            for element in card_elements:
                if 'j6e-plat-vexus-dev' in element.text:
                    element.click()
                    # print("点击成功")
                    daily_element = WebDriverWait(browser, 10).until(
                        EC.element_to_be_clickable((By.XPATH, '//*[text()="OtaPackage_Daily_BSample"]'))
                    )
                    daily_element.click()
                    table = WebDriverWait(browser, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, 'div.ant-pro-table table'))
                        )
                    time.sleep(5)
                    # 定位表格中的所有行
                    rows = table.find_elements(By.CSS_SELECTOR, 'tbody tr')
                    actions = ActionChains(browser)
                    # 遍历每一行
                    for row in rows:
                        cells = row.find_elements(By.CSS_SELECTOR, 'td')
                        for cell in cells:
                            # 获取单元格的文本内容
                            if f'_{date}_' in cell.text:
                                value = cell.text
                                key = datetime.datetime.strptime(cells[2].text,"%Y-%m-%d %H:%M")
                                package_dic[key] = value
                    break
        except Exception as e:
            print("点击失败:", e)
            browser.save_screenshot('error_screenshot.png')
    except Exception as e:
        print(f"网页加载时出错: {e}")
    finally:
        # 关闭浏览器
        browser.quit()
        if len(package_dic) != 0:
            return package_dic[max(package_dic.keys())]
        else:
            return None

def get_minipc_package(date:str,username, password):
    package_dic = {}
    edge_options = Options()
    edge_options.use_chromium = True

    # 关键配置：禁用身份验证模块
    edge_options.add_argument("--disable-features=msImplicitSignIn,msAccountSignInAssistant")
    edge_options.add_argument("--disable-single-sign-on")
    edge_options.add_argument("--ignore-certificate-errors")
    edge_options.add_argument("--allow-insecure-localhost")
    # 隐藏浏览器窗口
    edge_options.add_argument("--headless")

    # 禁用自动化提示和扩展
    edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    edge_options.add_experimental_option("useAutomationExtension", False)

    browser = webdriver.Edge(options=edge_options)

    try:
        browser.get("https://adasdevops.voyah.cn/devcloud/project-packages/J6E-PLAT/66972aa6bd8378424bbc7762/artifacts")
        # 等待特定元素加载
        WebDriverWait(browser, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="username"]'))
        )
        browser.find_element(By.XPATH, '//*[@id="username"]').send_keys(username)
        browser.find_element(By.XPATH, '//*[@id="password"]').send_keys(password)
        browser.find_element(By.XPATH, '//*[@id="kc-login"]').submit()

        try:
            # 显式等待元素可点击
            WebDriverWait(browser, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//div[@class="card___1ot01"]'))
            )

            card_elements = browser.find_elements(By.XPATH, '//div[@class="card___1ot01"]')
            for element in card_elements:
                if 'j6e-plat-daily-dev' in element.text:
                    element.click()
                    # print("点击成功")
                    daily_element = WebDriverWait(browser, 10).until(
                        EC.element_to_be_clickable((By.XPATH, '//*[text()="DailybuildAll-Minipc"]'))
                    )
                    daily_element.click()
                    table = WebDriverWait(browser, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, 'div.ant-pro-table table'))
                        )
                    time.sleep(5)
                    # 定位表格中的所有行
                    rows = table.find_elements(By.CSS_SELECTOR, 'tbody tr')
                    actions = ActionChains(browser)
                    # 遍历每一行
                    for row in rows:
                        cells = row.find_elements(By.CSS_SELECTOR, 'td')
                        for cell in cells:
                            # 获取单元格的文本内容
                            if (f'_{date}_' in cell.text) and ('strip' not in cell.text):
                                value = cell.text
                                key = datetime.datetime.strptime(cells[2].text,"%Y-%m-%d %H:%M")
                                package_dic[key] = value
                    break
        except Exception as e:
            print("点击失败:", e)
            browser.save_screenshot('error_screenshot.png')
    except Exception as e:
        print(f"网页加载时出错: {e}")
    finally:
        # 关闭浏览器
        browser.quit()
        if len(package_dic) != 0:
            return package_dic[max(package_dic.keys())]
        else:
            return None

def download_file(url, local_filename, progress_bar=None):
    # 检查本地文件是否已存在
    if os.path.exists(local_filename):
        # 获取已下载文件的大小
        local_file_size = os.path.getsize(local_filename)
    else:
        local_file_size = 0

    headers = {'Range': f'bytes={local_file_size}-'}

    try:
        with requests.get(url, headers=headers, stream=True) as r:
            total_size = int(r.headers.get('content-length', 0))
            r.raise_for_status()
            if local_file_size == 0:
                progress_bar = tqdm(total=total_size, unit='iB', unit_scale=True)

            # 以追加二进制模式打开文件
            with open(local_filename, 'ab') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        progress_bar.update(len(chunk))
                        f.write(chunk)
            progress_bar.close()
        print(f"文件 {local_filename} 下载完成。")
    except requests.exceptions.ChunkedEncodingError as e:
        print(f"下载中断: {e}，尝试断点续传。")
        # 递归调用函数继续下载
        download_file(url, local_filename, progress_bar)
    except Exception as e:
        print(f"发生错误: {e}")


# if __name__ == "__main__":
    

#     username = os.environ.get("MY_APP_USERNAME")
#     password = os.environ.get("MY_APP_PASSWORD")
    
#     # username = "8342486"
#     # password = "25Xqw0114#"
#     # date = "2025-03-02"
#     date = get_date(today=True)
#     print('target date:',date)

#     while True:
#         current_date = datetime.date.today()
#         if current_date.strftime("%Y-%m-%d") == date:
#             break
#         else:
#             time.sleep(60)
#             print(current_date)

#     daily = None
#     minipc = None
#     while True:
#         if daily is None:
#             daily = get_daily_package(date, username, password)
#             if daily is None:
#                 print(f'{date}_daily_package is none! continue...')
#                 time.sleep(60)
#                 continue

#         time.sleep(10)
#         if minipc is None:
#             minipc = get_minipc_package(date, username, password)
#             if minipc is None:
#                 print(f'{date}_minipc_package is none! continue...')
#                 time.sleep(300)
#                 continue

#         if (daily is not None) and (minipc is not None):
#             print(daily)
#             print(minipc)
#             break

#     time.sleep(60)

#     daily_url = 'https://adasdevops.voyah.cn/devcloud/api/v3/generic-artifacts/j6e-plat/j6e-plat-vexus-dev?artifactUrl=/OtaPackage_Daily_BSample/aarch64-horizon-linux-gcc-12.2.0/'
#     minipc_url = 'https://adasdevops.voyah.cn/devcloud/api/v3/generic-artifacts/j6e-plat/j6e-plat-daily-dev?artifactUrl=/DailybuildAll-Minipc/x86_64-ubuntu-linux-gcc9.3.0/'

#     file_names = [daily, minipc]
#     file_urls = [f'{daily_url}{daily}', f'{minipc_url}{minipc}']

#     for file_name, file_url in zip(file_names, file_urls):
#             file_path = os.path.join('D:\git_project\j6e_sbt\data\sw', file_name)
#             download_file(file_url, file_path)
