import requests
import json
import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Tuple, Optional

from workflows.common import constants
from workflows.utils.image_utils import move_file_to_folder

def create_staged_upload(shop_url, access_token, file_path):
    """
    创建 Staged Upload Target。

    参数:
    - shop_url: Shopify 商店的域名，例如 'https://your-shop-name.myshopify.com'
    - access_token: Shopify 的访问令牌
    - file_path: 本地文件路径

    返回:
    - 如果成功，返回上传 URL、参数和资源 URL；否则，返回 None。
    """
    file_size = os.path.getsize(file_path)
    mime_type = 'application/octet-stream'  # 默认 MIME 类型

    url = f'{shop_url}/admin/api/2025-01/graphql.json'
    headers = {
        'Content-Type': 'application/json',
        'X-Shopify-Access-Token': access_token
    }
    data = {
        "query": """
            mutation stagedUploadsCreate($input: [StagedUploadInput!]!) {
                stagedUploadsCreate(input: $input) {
                    stagedTargets {
                        url
                        resourceUrl
                        parameters {
                            name
                            value
                        }
                    }
                    userErrors {
                        field
                        message
                    }
                }
            }
        """,
        "variables": {
            "input": [
                {
                    "filename": os.path.basename(file_path),
                    "fileSize": str(file_size),
                    "mimeType": mime_type,
                    "resource": "FILE",
                    "httpMethod": "POST"
                }
            ]
        }
    }

    response = requests.post(url, json=data, headers=headers)

    print(response.content)
    if response.status_code != 200:
        print(f"Failed to create staged upload target: {response.status_code}")
        return None

    response_data = response.json()
    if 'data' not in response_data or 'stagedUploadsCreate' not in response_data['data']:
        print("Invalid response data.")
        return None

    staged_target = response_data['data']['stagedUploadsCreate']['stagedTargets'][0]
    upload_url = staged_target['url']
    parameters = {param['name']: param['value'] for param in staged_target['parameters']}
    resource_url = staged_target['resourceUrl']

    return upload_url, parameters, resource_url


def upload_file_to_shopify(upload_url, parameters, file_path):
    """
    上传文件到 Shopify

    参数:
    - upload_url: 上传目标的 URL
    - parameters: 上传参数
    - file_path: 本地文件路径

    返回:
    - 如果成功，返回 True；否则，返回 False。
    """
    with open(file_path, 'rb') as file:
        files = {'file': (os.path.basename(file_path), file, 'application/octet-stream')}
        response = requests.post(upload_url, data=parameters, files=files)
        print(response.text)
        if response.status_code in [200,201]:
            return True
        else:
            print(f"Failed to upload file: {response.status_code}")
            return False


def create_file_record(shop_url, access_token, resource_url, alt_text):
    """
    在 Shopify 后台创建文件记录。

    参数:
    - shop_url: Shopify 商店的域名，例如 'https://your-shop-name.myshopify.com'
    - access_token: Shopify 的访问令牌
    - resource_url: 文件的资源 URL
    - alt_text: 文件的替代文本

    返回:
    - 如果成功，返回文件的 ID；否则，返回 None。
    """
    url = f'{shop_url}/admin/api/2025-01/graphql.json'
    headers = {
        'Content-Type': 'application/json',
        'X-Shopify-Access-Token': access_token
    }
    data = {
        "query": """
            mutation fileCreate($files: [FileCreateInput!]!) {
                fileCreate(files: $files) {
                    files {
                        id
                        fileStatus
                        alt
                        createdAt
                    }
                    userErrors {
                        field
                        message
                    }
                }
            }
        """,
        "variables": {
            "files": [
                {
                    "alt": alt_text,
                    "contentType": "FILE",
                    "originalSource": resource_url
                }
            ]
        }
    }

    response = requests.post(url, json=data, headers=headers)
    if response.status_code == 200:
        response_data = response.json()
        if 'data' in response_data and 'fileCreate' in response_data['data']:
            file_data = response_data['data']['fileCreate']['files'][0]
            file_id = file_data['id']
            print(f"File uploaded successfully: {file_id}")
            return file_id
        else:
            print("Failed to create file record.")
            return None
    else:
        print(f"Failed to create file record: {response.status_code}")
        return None


def upload_single_file(file_path: str, shop_url: str, access_token: str, alt_text: str = '') -> Tuple[bool, str]:
    """
    上传单个文件到Shopify

    Args:
        file_path: 文件路径
        shop_url: Shopify商店URL
        access_token: 访问令牌
        alt_text: 替代文本

    Returns:
        (success, message): 上传结果和消息
    """
    file_name = os.path.basename(file_path)
    print(f"正在处理文件: {file_path}")

    try:
        # 第一步：创建 Staged Upload Target
        upload_result = create_staged_upload(shop_url, access_token, file_path)
        if not upload_result:
            return False, f"Failed to create staged upload target for {file_name}"

        upload_url, parameters, resource_url = upload_result

        # 第二步：上传文件到 Shopify
        if not upload_file_to_shopify(upload_url, parameters, file_path):
            return False, f"Failed to upload file {file_name}"

        # 第三步：创建文件记录
        file_id = create_file_record(shop_url, access_token, resource_url, alt_text)
        if file_id:
            # 将图片挪至webp_uploaded文件夹
            move_file_to_folder(file_path, constants.IMAGES_WEBP_UPLOAD)
            return True, f"文件 {file_name} 上传成功，文件 ID：{file_id}"
        else:
            return False, f"Failed to create file record for {file_name}"

    except Exception as e:
        return False, f"上传文件 {file_name} 时发生异常: {str(e)}"


def get_image_files(folder_path: str) -> List[str]:
    """
    获取文件夹中的所有图片文件路径

    Args:
        folder_path: 文件夹路径

    Returns:
        图片文件路径列表
    """
    image_files = []
    for root, dirs, files in os.walk(folder_path):
        for file_name in files:
            if file_name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                file_path = os.path.join(root, file_name)
                image_files.append(file_path)
    return image_files


def upload_file_concurrent(max_workers: int = 3) -> None:
    """
    并发上传文件到Shopify

    Args:
        max_workers: 最大并发数，默认为3（避免API限制）
    """
    shop_url = constants.setting.require_env(constants.SHOP_URL, "SHOPIFY_SHOP_URL")
    access_token = constants.setting.require_env(constants.ACCESS_TOKEN, "SHOPIFY_ACCESS_TOKEN")
    folder_path = constants.IMAGES_WEBP_NOT_UPLOADED
    alt_text = ''

    while True:
        # 获取所有待上传的图片文件
        image_files = get_image_files(folder_path)

        if not image_files:
            print("没有找到待上传的图片文件")
            break

        print(f"找到 {len(image_files)} 个待上传的图片文件")

        failed_files = []
        successful_count = 0

        # 使用线程池并发上传
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有上传任务
            future_to_file = {
                executor.submit(upload_single_file, file_path, shop_url, access_token, alt_text): file_path
                for file_path in image_files
            }

            # 处理完成的任务
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                file_name = os.path.basename(file_path)

                try:
                    success, message = future.result()
                    if success:
                        successful_count += 1
                        print(f"✅ {message}")
                    else:
                        failed_files.append(file_name)
                        print(f"❌ {message}")
                except Exception as e:
                    failed_files.append(file_name)
                    print(f"❌ 处理文件 {file_name} 时发生异常: {str(e)}")

        print(f"\n本轮上传完成: 成功 {successful_count} 个，失败 {len(failed_files)} 个")

        if not failed_files:
            print("✅ 所有文件上传完成！")
            break
        else:
            print(f"⚠️  以下文件上传失败，将在下一轮重试: {failed_files}")


def upload_file():
    """
    原始的串行上传函数（保持向后兼容）
    """
    upload_file_concurrent(max_workers=1)
