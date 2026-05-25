import os
import requests
import json
import os
import time
import logging
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse
from pathlib import Path

from workflows.config import setting

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def upload_image_to_runninghub(image_path: str, api_key: str) -> Optional[str]:
    """
    上传图片到RunningHub图床
    :param image_path: 图片文件路径
    :param api_key: RunningHub API密钥
    :return: 上传成功后返回的文件名，失败返回None
    """
    upload_url = "https://www.runninghub.ai/api/upload/image"

    try:
        # 检查文件大小（限制10MB）
        file_size = os.path.getsize(image_path)
        if file_size > 10 * 1024 * 1024:  # 10MB
            logger.error(f"图片文件过大: {image_path} ({file_size / 1024 / 1024:.2f}MB > 10MB)")
            return None

        # 准备上传数据
        with open(image_path, 'rb') as f:
            files = {'image': f}
            data = {'api_key': api_key}

            logger.info(f"正在上传图片: {image_path}")
            response = requests.post(upload_url, files=files, data=data, timeout=60)
            response.raise_for_status()

            result = response.json()
            if 'filename' in result:
                logger.info(f"图片上传成功: {result['filename']}")
                return result['filename']
            else:
                logger.error(f"上传响应中没有文件名: {result}")
                return None

    except requests.exceptions.Timeout:
        logger.error(f"上传图片超时: {image_path}")
        return None
    except requests.exceptions.RequestException as e:
        logger.error(f"上传图片网络错误 {image_path}: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"上传图片失败 {image_path}: {str(e)}")
        return None

def run_runninghub_task(image_folder: str, download_max_retries: int = 3, download_retry_delay: int = 2) -> List[Dict[str, Any]]:
    """
    调用RunningHub API处理图片任务
    :param image_folder: 图片文件夹路径
    :param download_max_retries: 图片下载最大重试次数
    :param download_retry_delay: 图片下载重试间隔（秒）
    :return: API响应结果
    """
    # 输入验证
    if not os.path.exists(image_folder):
        logger.error(f"图片文件夹不存在: {image_folder}")
        return []

    # 创建保存处理后图片的文件夹
    white_folder = os.path.join(os.path.dirname(image_folder), "image", "white")
    os.makedirs(white_folder, exist_ok=True)
    logger.info(f"创建保存文件夹: {white_folder}")

    # API配置
    api_key = setting.require_env(setting.RUNNINGHUB_API_KEY, "RUNNINGHUB_API_KEY")
    workflow_url = "https://www.runninghub.ai/task/openapi/ai-app/run"
    headers = {
        "Host": "www.runninghub.ai",
        "Content-Type": "application/json",
        "User-Agent": "RunningHub-Python-Client/1.0"
    }

    # API参数模板
    payload_template = {
        "webappId": 1907656182071496706,
        "apiKey": api_key,
        "nodeInfoList": [
            {
                "nodeId": "41",
                "fieldName": "image",
                "fieldValue": ""
            }
        ]
    }

    results = []

    # 获取有效的图片文件
    image_files = [f for f in os.listdir(image_folder)
                   if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]

    if not image_files:
        logger.warning(f"文件夹中没有找到有效的图片文件: {image_folder}")
        return []

    logger.info(f"找到 {len(image_files)} 个图片文件")

    # 遍历图片文件夹中的所有图片
    for filename in image_files:
        image_path = os.path.join(image_folder, filename)
        logger.info(f"开始处理图片: {filename}")

        # 第一步：上传图片到RunningHub图床
        uploaded_filename = upload_image_to_runninghub(image_path, api_key)
        if not uploaded_filename:
            logger.error(f"图片上传失败，跳过处理: {filename}")
            results.append({
                "image": image_path,
                "error": "图片上传失败"
            })
            continue

        # 第二步：使用上传后的文件名调用工作流
        max_retries = 3
        retry_delay = 2

        for attempt in range(max_retries):
            try:
                # 创建请求参数副本
                payload = payload_template.copy()
                payload["nodeInfoList"] = payload_template["nodeInfoList"].copy()
                payload["nodeInfoList"][0] = payload_template["nodeInfoList"][0].copy()

                # 使用上传后的文件名
                payload["nodeInfoList"][0]["fieldValue"] = uploaded_filename

                logger.info(f"发送工作流请求 (尝试 {attempt + 1}/{max_retries}): {uploaded_filename}")

                # 发送API请求
                response = requests.post(workflow_url, headers=headers, json=payload, timeout=60)
                response.raise_for_status()
                response_data = response.json()

                # 检查API响应状态
                if response_data.get('code') != 200:
                    error_msg = response_data.get('message', '未知错误')
                    logger.error(f"API返回错误 (尝试 {attempt + 1}): {error_msg}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay)
                        continue
                    else:
                        results.append({
                            "image": image_path,
                            "uploaded_filename": uploaded_filename,
                            "error": f"API错误: {error_msg}"
                        })
                        break

                # 保存返回的图片
                saved_images = []
                logger.info(f"API响应: {response_data}")

                if "data" in response_data and "outputs" in response_data["data"]:
                    outputs = response_data["data"]["outputs"]
                    for i, output in enumerate(outputs):
                        if "value" in output and output["value"]:
                            image_url = output["value"]
                            # 下载并保存图片
                            saved_path = download_and_save_image(image_url, white_folder, filename, i, download_max_retries, download_retry_delay)
                            if saved_path:
                                saved_images.append(saved_path)

                results.append({
                    "image": image_path,
                    "uploaded_filename": uploaded_filename,
                    "response": response_data,
                    "saved_images": saved_images
                })
                logger.info(f"图片处理完成: {filename}")
                break

            except requests.exceptions.Timeout:
                logger.error(f"工作流请求超时 (尝试 {attempt + 1}): {filename}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                else:
                    results.append({
                        "image": image_path,
                        "uploaded_filename": uploaded_filename,
                        "error": "工作流请求超时"
                    })
            except requests.exceptions.RequestException as e:
                logger.error(f"工作流网络错误 (尝试 {attempt + 1}) {filename}: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                else:
                    results.append({
                        "image": image_path,
                        "uploaded_filename": uploaded_filename,
                        "error": f"网络错误: {str(e)}"
                    })
            except Exception as e:
                logger.error(f"处理图片时发生未知错误 {filename}: {str(e)}")
                results.append({
                    "image": image_path,
                    "uploaded_filename": uploaded_filename,
                    "error": f"未知错误: {str(e)}"
                })
                break

    return results

def download_and_save_image(image_url: str, save_folder: str, original_filename: str, index: int = 0, max_retries: int = 3, retry_delay: int = 2) -> Optional[str]:
    """
    下载并保存图片（带重试机制）
    :param image_url: 图片URL
    :param save_folder: 保存文件夹
    :param original_filename: 原始文件名
    :param index: 图片索引（如果有多张）
    :param max_retries: 最大重试次数
    :param retry_delay: 重试间隔（秒）
    :return: 保存的文件路径，失败返回None
    """
    for attempt in range(max_retries + 1):
        try:
            if attempt > 0:
                logger.info(f"第 {attempt + 1} 次尝试下载图片: {image_url}")
            else:
                logger.info(f"开始下载图片: {image_url}")

            # 获取图片
            img_response = requests.get(image_url, timeout=30)
            img_response.raise_for_status()

            # 检查响应内容是否为有效图片
            if len(img_response.content) == 0:
                raise ValueError("下载的图片内容为空")

            # 检查Content-Type是否为图片类型
            content_type = img_response.headers.get('content-type', '').lower()
            if not any(img_type in content_type for img_type in ['image/', 'application/octet-stream']):
                logger.warning(f"响应Content-Type可能不是图片: {content_type}")

            # 生成保存文件名
            name_without_ext = os.path.splitext(original_filename)[0]
            if index > 0:
                save_filename = f"{name_without_ext}_white_{index}.png"
            else:
                save_filename = f"{name_without_ext}_white.png"

            save_path = os.path.join(save_folder, save_filename)

            # 确保保存目录存在
            os.makedirs(save_folder, exist_ok=True)

            # 保存图片
            with open(save_path, 'wb') as f:
                f.write(img_response.content)

            # 验证文件是否成功写入
            if not os.path.exists(save_path) or os.path.getsize(save_path) == 0:
                raise IOError(f"文件写入失败或文件为空: {save_path}")

            logger.info(f"图片下载成功: {save_path} (大小: {len(img_response.content)} 字节)")
            return save_path

        except requests.exceptions.Timeout as e:
            logger.warning(f"下载超时 (尝试 {attempt + 1}/{max_retries + 1}): {str(e)}")
            if attempt < max_retries:
                time.sleep(retry_delay * (attempt + 1))  # 递增延迟
                continue
            else:
                logger.error(f"下载图片最终失败 - 超时: {image_url}")

        except requests.exceptions.ConnectionError as e:
            logger.warning(f"连接错误 (尝试 {attempt + 1}/{max_retries + 1}): {str(e)}")
            if attempt < max_retries:
                time.sleep(retry_delay * (attempt + 1))
                continue
            else:
                logger.error(f"下载图片最终失败 - 连接错误: {image_url}")

        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code if e.response else None
            logger.warning(f"HTTP错误 {status_code} (尝试 {attempt + 1}/{max_retries + 1}): {str(e)}")

            # 对于某些HTTP错误码不进行重试
            if status_code in [404, 403, 401]:
                logger.error(f"下载图片失败 - HTTP {status_code} 错误，不重试: {image_url}")
                break

            if attempt < max_retries:
                time.sleep(retry_delay * (attempt + 1))
                continue
            else:
                logger.error(f"下载图片最终失败 - HTTP错误: {image_url}")

        except (ValueError, IOError) as e:
            logger.warning(f"文件处理错误 (尝试 {attempt + 1}/{max_retries + 1}): {str(e)}")
            if attempt < max_retries:
                time.sleep(retry_delay)
                continue
            else:
                logger.error(f"下载图片最终失败 - 文件处理错误: {image_url}")

        except Exception as e:
            logger.warning(f"未知错误 (尝试 {attempt + 1}/{max_retries + 1}): {str(e)}")
            if attempt < max_retries:
                time.sleep(retry_delay)
                continue
            else:
                logger.error(f"下载图片最终失败 - 未知错误: {image_url}")

    return None

if __name__ == "__main__":
    # 示例使用（带重试机制）
    image_folder = os.getenv(
        "RUNNINGHUB_IMAGE_FOLDER",
        "./workflows/file/image/background_material_picture/runninghub",
    )
    results = run_runninghub_task(
        image_folder=image_folder,
        download_max_retries=5,  # 图片下载最大重试5次
        download_retry_delay=3   # 重试间隔3秒
    )
    print(json.dumps(results, indent=2, ensure_ascii=False))
