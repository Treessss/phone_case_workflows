import glob

import requests
import json
import os
import base64
import time
import logging
import pandas as pd
import concurrent.futures
import requests
from typing import List, Dict, Any, Optional
from pathlib import Path

DEFAULT_KONTEXT_ACCOUNTS_EXCEL = os.getenv("KONTEXT_ACCOUNTS_EXCEL", "./kontext_accounts.xlsx")
DEFAULT_KONTEXT_IMAGE_FOLDER = os.getenv("KONTEXT_IMAGE_FOLDER", "./workflows/file/image/labubu")

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_api_keys_from_excel(excel_path: str) -> List[str]:
    """
    从Excel文件中读取API密钥
    :param excel_path: Excel文件路径
    :return: API密钥列表
    """
    try:
        df = pd.read_excel(excel_path)
        # 筛选状态为"已完成"且有API密钥的行
        valid_rows = df[(df['status'] == '已完成') & (df['api_key'].notna())]
        api_keys = valid_rows['api_key'].tolist()
        logger.info(f"从Excel文件读取到 {len(api_keys)} 个有效API密钥")
        return api_keys
    except Exception as e:
        logger.error(f"读取Excel文件失败: {str(e)}")
        return []


def remove_invalid_api_key_from_excel(excel_path: str, api_key: str):
    """
    从Excel文件中删除无效的API密钥行
    :param excel_path: Excel文件路径
    :param api_key: 要删除的API密钥
    """
    try:
        df = pd.read_excel(excel_path)
        # 删除对应的API密钥行
        df = df[df['api_key'] != api_key]
        df.to_excel(excel_path, index=False)
        logger.info(f"已从Excel文件中删除无效API密钥: {api_key[:8]}...")
    except Exception as e:
        logger.error(f"删除无效API密钥失败: {str(e)}")


class FluxKontextAPI:
    """
    Flux Kontext Pro API 客户端
    用于图像生成和编辑
    """

    def __init__(self, api_keys: List[str], excel_path: Optional[str] = None):
        """
        初始化API客户端
        :param api_keys: BFL API密钥列表
        :param excel_path: Excel文件路径，用于删除失效的API密钥
        """
        self.api_keys = api_keys if isinstance(api_keys, list) else [api_keys]
        self.excel_path = excel_path
        self.current_key_index = 0
        self.base_url = "https://api.bfl.ai/v1"
        self._update_headers()

    def _update_headers(self):
        """更新请求头中的API密钥"""
        if self.current_key_index < len(self.api_keys):
            self.headers = {
                "x-key": self.api_keys[self.current_key_index],
                "Content-Type": "application/json"
            }
        else:
            raise Exception("所有API密钥都已失效")

    def _switch_api_key(self) -> bool:
        """
        切换到下一个API密钥
        :return: 是否还有可用的API密钥
        """
        self.current_key_index += 1
        if self.current_key_index < len(self.api_keys):
            self._update_headers()
            logger.info(f"切换到API密钥 {self.current_key_index + 1}/{len(self.api_keys)}")
            return True
        else:
            logger.error("所有API密钥都已失效")
            return False

    def encode_image_to_base64(self, image_path: str) -> Optional[str]:
        """
        将图片文件编码为base64字符串
        :param image_path: 图片文件路径
        :return: base64编码的图片字符串
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(image_path):
                logger.error(f"图片文件不存在: {image_path}")
                return None

            # 检查文件大小（建议不超过10MB）
            file_size = os.path.getsize(image_path)
            if file_size > 10 * 1024 * 1024:  # 10MB
                logger.error(f"图片文件过大: {image_path} ({file_size / 1024 / 1024:.2f}MB > 10MB)")
                return None

            with open(image_path, 'rb') as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')
                logger.info(f"图片编码成功: {image_path}")
                return image_data

        except Exception as e:
            logger.error(f"图片编码失败 {image_path}: {str(e)}")
            return None

    def generate_image(self,
                       prompt: str,
                       input_image_path: Optional[str] = None,
                       seed: Optional[int] = None,
                       aspect_ratio: str = "1:1",
                       output_format: str = "jpeg",
                       prompt_upsampling: bool = False,
                       safety_tolerance: int = 2,
                       webhook_url: Optional[str] = None,
                       webhook_secret: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        生成图像（支持API密钥轮换）
        :param prompt: 图像描述提示词
        :param input_image_path: 输入图片路径（可选）
        :param seed: 随机种子（可选）
        :param aspect_ratio: 宽高比 ("1:1", "16:9", "9:16", "4:3", "3:4")
        :param output_format: 输出格式 ("jpeg", "png")
        :param prompt_upsampling: 是否启用提示词增强
        :param safety_tolerance: 安全容忍度 (1-6)
        :param webhook_url: Webhook URL（可选）
        :param webhook_secret: Webhook密钥（可选）
        :return: API响应结果
        """
        url = f"{self.base_url}/flux-kontext-pro"

        # 构建请求参数
        payload = {
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "output_format": output_format,
            "prompt_upsampling": prompt_upsampling,
            "safety_tolerance": safety_tolerance
        }

        # 添加可选参数
        if seed is not None:
            payload["seed"] = seed

        if webhook_url:
            payload["webhook_url"] = webhook_url

        if webhook_secret:
            payload["webhook_secret"] = webhook_secret

        # 处理输入图片
        if input_image_path:
            image_base64 = self.encode_image_to_base64(input_image_path)
            if not image_base64:
                logger.error("输入图片处理失败")
                return None
            payload["input_image"] = image_base64

        # 尝试所有可用的API密钥
        while self.current_key_index < len(self.api_keys):
            try:
                logger.info(f"使用API密钥 {self.current_key_index + 1}/{len(self.api_keys)} 发送图像生成请求: {prompt[:50]}...")
                response = requests.post(url, headers=self.headers, json=payload, timeout=60)

                # 检查是否是402错误（API密钥无效）
                if response.status_code == 402:
                    invalid_key = self.api_keys[self.current_key_index]
                    logger.warning(f"API密钥 {self.current_key_index + 1} 无效 (402错误)，尝试切换密钥")

                    # 从Excel文件中删除无效的API密钥
                    if self.excel_path:
                        remove_invalid_api_key_from_excel(self.excel_path, invalid_key)

                    if not self._switch_api_key():
                        return None
                    continue

                response.raise_for_status()
                result = response.json()
                logger.info(f"API响应: {result}")
                return result

            except requests.exceptions.Timeout:
                logger.error("请求超时")
                if not self._switch_api_key():
                    return None
                continue
            except requests.exceptions.RequestException as e:
                logger.error(f"网络请求错误: {str(e)}")
                if not self._switch_api_key():
                    return None
                continue
            except Exception as e:
                logger.error(f"生成图像时发生错误: {str(e)}")
                if not self._switch_api_key():
                    return None
                continue

        logger.error("所有API密钥都已尝试，请求失败")
        return None

    def get_result(self, request_id: str) -> Optional[Dict[str, Any]]:
        """
        获取异步任务结果
        :param request_id: 请求ID
        :return: 任务结果
        """
        url = f"{self.base_url}/get_result"

        try:
            params = {"id": request_id}
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()

            result = response.json()
            logger.info(f"获取结果: {result}")
            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"获取结果时发生网络错误: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"获取结果时发生错误: {str(e)}")
            return None

    def wait_for_result(self, request_id: str, max_wait_time: int = 300, check_interval: int = 5) -> \
            Optional[Dict[str, Any]]:
        """
        等待异步任务完成并获取结果
        :param request_id: 请求ID
        :param max_wait_time: 最大等待时间（秒）
        :param check_interval: 检查间隔（秒）
        :return: 最终结果
        """
        start_time = time.time()

        while time.time() - start_time < max_wait_time:
            result = self.get_result(request_id)

            if result:
                status = result.get('status')

                if status == 'Ready':
                    logger.info(f"任务完成: {request_id}")
                    return result
                elif status == 'Error':
                    logger.error(f"任务失败: {result.get('result', {}).get('error', '未知错误')}")
                    return result
                elif status in ['Task not found', 'Request not found']:
                    logger.error(f"任务未找到: {request_id}")
                    return result
                elif status == 'Content Moderated':
                    logger.info(f"任务状态: Content Moderated, 尝试切换API密钥...")
                    # 检查是否需要切换API key
                    if self._switch_api_key():
                        logger.info("已切换到新的API密钥")
                        # 返回特殊状态，让调用方重新提交任务
                        return {'status': 'Content Moderated', 'switch_key': True}
                    else:
                        logger.error("没有更多可用的API密钥")
                        return {'status': 'Content Moderated', 'switch_key': False}
                else:
                    logger.info(f"任务状态: {status}, 继续等待...")

            time.sleep(check_interval)

        logger.error(f"等待超时: {request_id}")
        return None

    def download_image(self, image_url: str, save_path: str, max_retries: int = 3, retry_delay: int = 2) -> bool:
        """
        下载生成的图片（带重试机制）
        :param image_url: 图片URL
        :param save_path: 保存路径
        :param max_retries: 最大重试次数
        :param retry_delay: 重试间隔（秒）
        :return: 是否下载成功
        """
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    logger.info(f"第 {attempt + 1} 次尝试下载图片: {image_url}")
                else:
                    logger.info(f"开始下载图片: {image_url}")

                response = requests.get(image_url, timeout=60)
                response.raise_for_status()

                # 检查响应内容是否为有效图片
                if len(response.content) == 0:
                    raise ValueError("下载的图片内容为空")

                # 检查Content-Type是否为图片类型
                content_type = response.headers.get('content-type', '').lower()
                if not any(img_type in content_type for img_type in ['image/', 'application/octet-stream']):
                    logger.warning(f"响应Content-Type可能不是图片: {content_type}")

                # 确保保存目录存在
                os.makedirs(os.path.dirname(save_path), exist_ok=True)

                with open(save_path, 'wb') as f:
                    f.write(response.content)

                # 验证文件是否成功写入
                if not os.path.exists(save_path) or os.path.getsize(save_path) == 0:
                    raise IOError(f"文件写入失败或文件为空: {save_path}")

                logger.info(f"图片下载成功: {save_path} (大小: {len(response.content)} 字节)")
                return True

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

        return False


def process_single_prompt(task_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    处理单个纯prompt生成任务

    Args:
        task_info (Dict[str, Any]): 任务信息，包含：
            - filename: 文件名
            - api_client: API客户端
            - prompt: 提示词
            - output_folder: 输出文件夹
            - download_max_retries: 下载重试次数
            - download_retry_delay: 下载重试延迟
            - kwargs: 其他API参数

    Returns:
        Dict[str, Any]: 处理结果
    """
    filename = task_info['filename']
    api_client = task_info['api_client']
    prompt = task_info['prompt']
    output_folder = task_info['output_folder']
    download_max_retries = task_info['download_max_retries']
    download_retry_delay = task_info['download_retry_delay']
    kwargs = task_info['kwargs']

    try:
        logger.info(f"开始生成图片: {filename}")

        # 调用API生成图片（不传入图片路径）
        response = api_client.generate_image(
            prompt=prompt,
            input_image_path=None,  # 纯prompt模式不需要输入图片
            **kwargs
        )

        if response and 'id' in response:
            task_id = response['id']
            logger.info(f"API调用成功，任务ID: {task_id}")

            # 等待任务完成
            logger.info(f"等待任务完成: {filename}")
            final_result = api_client.wait_for_result(task_id, max_wait_time=300, check_interval=5)

            # 处理Content Moderated状态并重新提交任务
            if final_result and final_result.get('status') == 'Content Moderated' and final_result.get('switch_key'):
                logger.info(f"检测到Content Moderated状态，重新提交任务: {filename}")
                # 重新调用API生成图片
                response = api_client.generate_image(
                    prompt=prompt,
                    input_image_path=None,
                    **kwargs
                )

                if response and 'id' in response:
                    task_id = response['id']
                    logger.info(f"重新提交成功，新任务ID: {task_id}")
                    # 重新等待任务完成
                    final_result = api_client.wait_for_result(task_id, max_wait_time=300, check_interval=5)
                else:
                    logger.error(f"重新提交任务失败: {filename}")
                    return {
                        "prompt": prompt,
                        "filename": filename,
                        "error": "重新提交任务失败",
                        "status": "resubmit_failed"
                    }

            if final_result and final_result.get('status') == 'Ready':
                # 任务完成，下载结果
                if 'result' in final_result and 'sample' in final_result['result']:
                    image_url = final_result['result']['sample']

                    # 生成保存文件名
                    name_without_ext = os.path.splitext(filename)[0]
                    output_format = kwargs.get('output_format', 'jpeg')
                    # 从URL中提取文件扩展名
                    if '.' in image_url.split('/')[-1].split('?')[0]:
                        url_ext = image_url.split('/')[-1].split('?')[0].split('.')[-1]
                        if url_ext.lower() in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
                            output_format = url_ext

                    save_path = os.path.join(output_folder, filename)

                    if api_client.download_image(image_url, save_path, download_max_retries, download_retry_delay):
                        logger.info(f"图片生成成功: {filename}")
                        return {
                            "prompt": prompt,
                            "filename": filename,
                            "response": final_result,
                            "saved_images": [save_path],
                            "status": "success"
                        }
                    else:
                        logger.error(f"图片下载失败: {filename}")
                        return {
                            "prompt": prompt,
                            "filename": filename,
                            "response": final_result,
                            "error": "图片下载失败",
                            "status": "download_failed"
                        }
                else:
                    return {
                        "prompt": prompt,
                        "filename": filename,
                        "response": final_result,
                        "error": "响应中缺少sample字段",
                        "status": "no_sample"
                    }
            elif final_result and final_result.get('status') == 'Error':
                # 任务失败
                error_msg = final_result.get('result', {}).get('error', '未知错误')
                logger.error(f"任务失败: {filename} - {error_msg}")
                return {
                    "prompt": prompt,
                    "filename": filename,
                    "response": final_result,
                    "error": f"任务失败: {error_msg}",
                    "status": "failed"
                }
            else:
                # 等待超时或其他状态
                logger.error(f"任务等待超时: {filename}")
                return {
                    "prompt": prompt,
                    "filename": filename,
                    "response": final_result,
                    "error": "任务等待超时或状态异常",
                    "status": "timeout"
                }
        else:
            logger.error(f"API调用失败: {filename}")
            return {
                "prompt": prompt,
                "filename": filename,
                "error": "API调用失败",
                "status": "failed"
            }

    except Exception as e:
        logger.error(f"处理图片时发生异常 {filename}: {str(e)}")
        return {
            "prompt": prompt,
            "filename": filename,
            "error": f"处理异常: {str(e)}",
            "status": "exception"
        }


def process_single_image(task_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    处理单个图片的函数，用于并发执行

    Args:
        task_info: 包含图片信息和处理参数的字典

    Returns:
        处理结果字典
    """
    filename = task_info['filename']
    image_path = task_info['image_path']
    api_client = task_info['api_client']
    prompt = task_info['prompt']
    output_folder = task_info['output_folder']
    filename_suffix = task_info['filename_suffix']
    download_max_retries = task_info['download_max_retries']
    download_retry_delay = task_info['download_retry_delay']
    kwargs = task_info['kwargs']

    logger.info(f"开始处理图片: {filename}")

    try:
        # 生成图像
        result = api_client.generate_image(
            prompt=prompt,
            input_image_path=image_path,
            **kwargs
        )

        if not result:
            return {
                "image": image_path,
                "filename": filename,
                "error": "API请求失败",
                "status": "failed"
            }

        # 检查响应格式并获取任务ID
        task_id = None

        if 'id' in result:
            task_id = result['id']
            logger.info(f"任务提交成功: {filename} -> {task_id}")

            # 立即等待任务完成
            logger.info(f"等待任务完成: {filename}")
            final_result = api_client.wait_for_result(task_id, max_wait_time=300, check_interval=5)

            # 处理Content Moderated状态并重新提交任务
            if final_result and final_result.get('status') == 'Content Moderated' and final_result.get('switch_key'):
                logger.info(f"检测到Content Moderated状态，重新提交任务: {filename}")
                # 重新调用API生成图片
                result = api_client.generate_image(
                    prompt=prompt,
                    input_image_path=image_path,
                    **kwargs
                )

                if result and 'id' in result:
                    task_id = result['id']
                    logger.info(f"重新提交成功，新任务ID: {task_id}")
                    # 重新等待任务完成
                    final_result = api_client.wait_for_result(task_id, max_wait_time=300, check_interval=5)
                else:
                    logger.error(f"重新提交任务失败: {filename}")
                    return {
                        "image": image_path,
                        "filename": filename,
                        "error": "重新提交任务失败",
                        "status": "resubmit_failed"
                    }

            if final_result and final_result.get('status') == 'Ready':
                # 任务完成，立即下载结果
                if 'result' in final_result and 'sample' in final_result['result']:
                    image_url = final_result['result']['sample']

                    # 生成保存文件名
                    name_without_ext = os.path.splitext(filename)[0]
                    output_format = kwargs.get('output_format', 'jpeg')
                    # 从URL中提取文件扩展名
                    if '.' in image_url.split('/')[-1].split('?')[0]:
                        url_ext = image_url.split('/')[-1].split('?')[0].split('.')[-1]
                        if url_ext.lower() in ['png', 'jpg', 'jpeg', 'gif', 'bmp']:
                            output_format = url_ext

                    save_filename = f"{name_without_ext}{filename_suffix}.{output_format}"
                    save_path = os.path.join(output_folder, save_filename)

                    if api_client.download_image(image_url, save_path, download_max_retries, download_retry_delay):
                        logger.info(f"图片处理完成并下载成功: {filename}")
                        return {
                            "image": image_path,
                            "filename": filename,
                            "response": final_result,
                            "saved_images": [save_path],
                            "status": "success"
                        }
                    else:
                        return {
                            "image": image_path,
                            "filename": filename,
                            "response": final_result,
                            "error": "图片下载失败",
                            "status": "download_failed"
                        }
                else:
                    return {
                        "image": image_path,
                        "filename": filename,
                        "response": final_result,
                        "error": "响应中缺少sample字段",
                        "status": "no_sample"
                    }
            elif final_result and final_result.get('status') == 'Error':
                # 任务失败
                error_msg = final_result.get('result', {}).get('error', '未知错误')
                logger.error(f"任务失败: {filename} - {error_msg}")
                return {
                    "image": image_path,
                    "filename": filename,
                    "response": final_result,
                    "error": f"任务失败: {error_msg}",
                    "status": "failed"
                }
            else:
                # 等待超时或其他状态
                logger.error(f"任务等待超时: {filename}")
                return {
                    "image": image_path,
                    "filename": filename,
                    "response": final_result,
                    "error": "任务等待超时或状态异常",
                    "status": "timeout"
                }
        else:
            return {
                "image": image_path,
                "filename": filename,
                "error": "响应格式异常，缺少id字段",
                "status": "invalid_response"
            }

    except Exception as e:
        logger.error(f"处理图片时发生错误 {filename}: {str(e)}")
        return {
            "image": image_path,
            "filename": filename,
            "error": str(e),
            "status": "error"
        }


def batch_generate_from_prompts(prompts: List[str],
                                 excel_path: str = DEFAULT_KONTEXT_ACCOUNTS_EXCEL,
                                 output_folder: str = "./generated_images",
                                 filename_prefix: str = "generated",
                                 aspect_ratio: str = "1:1",
                                 output_format: str = "png",
                                 safety_tolerance: int = 2,
                                 max_workers: int = 3,
                                 download_max_retries: int = 5,
                                 download_retry_delay: int = 3,
                                 **kwargs) -> List[Dict[str, Any]]:
    """
    批量生成基于多个prompt的图片（纯文本生成模式）

    Args:
        prompts: 图片生成提示词列表
        excel_path: API密钥Excel文件路径
        output_folder: 输出文件夹路径
        filename_prefix: 文件名前缀
        aspect_ratio: 图片宽高比
        output_format: 输出格式
        safety_tolerance: 安全容忍度
        max_workers: 最大并发数
        download_max_retries: 下载重试次数
        download_retry_delay: 下载重试延迟
        **kwargs: 其他API参数

    Returns:
        List[Dict[str, Any]]: 处理结果列表
    """
    import re

    # 确保输出文件夹存在
    os.makedirs(output_folder, exist_ok=True)

    # 读取API密钥
    api_keys = load_api_keys_from_excel(excel_path)
    if not api_keys:
        logger.error("无法加载API密钥")
        return []

    logger.info(f"加载了 {len(api_keys)} 个API密钥")

    # 准备任务列表
    tasks = []
    for i, prompt in enumerate(prompts):
        # 为每个任务分配一个API密钥（循环分配）
        api_key_index = i % len(api_keys)
        api_client = FluxKontextAPI([api_keys[api_key_index]], excel_path)

        # 生成唯一文件名
        timestamp = int(time.time() * 1000)
        safe_prompt = re.sub(r'[^\w\s-]', '', prompt)[:30].strip().replace(' ', '_')
        filename = f"{filename_prefix}_{safe_prompt}_{i+1}_{timestamp}.{output_format}"

        # 过滤掉不支持的参数
        supported_params = {
            'aspect_ratio': aspect_ratio,
            'output_format': output_format,
            'safety_tolerance': safety_tolerance
        }

        # 从kwargs中只添加API支持的参数
        api_supported_keys = {'seed', 'prompt_upsampling', 'webhook_url', 'webhook_secret'}
        for key, value in kwargs.items():
            if key in api_supported_keys:
                supported_params[key] = value

        task_info = {
            'filename': filename,
            'api_client': api_client,
            'prompt': prompt,
            'output_folder': output_folder,
            'download_max_retries': download_max_retries,
            'download_retry_delay': download_retry_delay,
            'kwargs': supported_params
        }
        tasks.append(task_info)

    # 使用线程池并发处理
    logger.info(f"开始并发生成图片，最大并发数: {max_workers}")
    final_results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_task = {executor.submit(process_single_prompt, task): task for task in tasks}

        # 收集结果
        for future in concurrent.futures.as_completed(future_to_task):
            task = future_to_task[future]
            try:
                result = future.result()
                final_results.append(result)
                logger.info(f"完成生成: {task['filename']} - 状态: {result['status']}")
            except Exception as e:
                logger.error(f"生成任务时发生异常 {task['filename']}: {str(e)}")
                final_results.append({
                    "prompt": task['prompt'],
                    "filename": task['filename'],
                    "error": f"生成异常: {str(e)}",
                    "status": "exception"
                })

    logger.info(f"批量生成完成：总计 {len(final_results)} 个任务")
    return final_results


def generate_images_from_single_prompt(prompt: str,
                                       excel_path: str = DEFAULT_KONTEXT_ACCOUNTS_EXCEL,
                                       output_folder: str = "./generated_images",
                                       num_images: int = 1,
                                       filename_prefix: str = "generated",
                                       aspect_ratio: str = "1:1",
                                       output_format: str = "png",
                                       safety_tolerance: int = 2,
                                       max_workers: int = 3,
                                       download_max_retries: int = 5,
                                       download_retry_delay: int = 3,
                                       **kwargs) -> List[Dict[str, Any]]:
    """
    从单个prompt生成多张图片（纯文本生成模式）

    Args:
        prompt: 图片生成提示词
        excel_path: API密钥Excel文件路径
        output_folder: 输出文件夹路径
        num_images: 生成图片数量
        filename_prefix: 文件名前缀
        aspect_ratio: 图片宽高比
        output_format: 输出格式
        safety_tolerance: 安全容忍度
        max_workers: 最大并发数
        download_max_retries: 下载重试次数
        download_retry_delay: 下载重试延迟
        **kwargs: 其他API参数

    Returns:
        List[Dict[str, Any]]: 处理结果列表
    """
    # 创建多个相同的prompt
    prompts = [prompt] * num_images

    return batch_generate_from_prompts(
        prompts=prompts,
        excel_path=excel_path,
        output_folder=output_folder,
        filename_prefix=filename_prefix,
        aspect_ratio=aspect_ratio,
        output_format=output_format,
        safety_tolerance=safety_tolerance,
        max_workers=max_workers,
        download_max_retries=download_max_retries,
        download_retry_delay=download_retry_delay,
        **kwargs
    )


def batch_process_image_variations(image_folder: str,
                                    excel_path: str = DEFAULT_KONTEXT_ACCOUNTS_EXCEL,
                                    prompt: str = "enhance this image with artistic style",
                                    output_folder: Optional[str] = None,
                                    filename_suffix: str = "_variation",
                                    aspect_ratio: str = "1:1",
                                    output_format: str = "png",
                                    safety_tolerance: int = 2,
                                    max_workers: int = 3,
                                    download_max_retries: int = 5,
                                    download_retry_delay: int = 3,
                                    **kwargs) -> List[Dict[str, Any]]:
    """
    批量处理图片文件夹中的图片，生成变体（基于输入图片的处理模式）

    Args:
        image_folder: 输入图片文件夹路径
        excel_path: API密钥Excel文件路径
        prompt: 图片处理提示词
        output_folder: 输出文件夹路径，如果为None则在输入文件夹下创建variations子文件夹
        filename_suffix: 保存文件名的后缀
        aspect_ratio: 图片宽高比
        output_format: 输出格式
        safety_tolerance: 安全容忍度
        max_workers: 最大并发数
        download_max_retries: 下载重试次数
        download_retry_delay: 下载重试延迟
        **kwargs: 其他API参数

    Returns:
        List[Dict[str, Any]]: 处理结果列表
    """
    # 设置输出文件夹
    if output_folder is None:
        output_folder = os.path.join(image_folder, "variations")
    os.makedirs(output_folder, exist_ok=True)

    # 获取图片文件列表
    image_files = []
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.gif', '*.webp']:
        image_files.extend(glob.glob(os.path.join(image_folder, ext)))
        image_files.extend(glob.glob(os.path.join(image_folder, ext.upper())))

    if not image_files:
        logger.warning(f"在文件夹 {image_folder} 中没有找到图片文件")
        return []

    logger.info(f"找到 {len(image_files)} 个图片文件")

    # 从Excel文件读取API密钥
    api_keys = load_api_keys_from_excel(excel_path)
    if not api_keys:
        logger.error("没有可用的API密钥")
        return []

    logger.info(f"读取到 {len(api_keys)} 个API密钥")

    # 准备并发处理的任务列表
    tasks = []
    for i, image_path in enumerate(image_files):
        # 为每个任务分配一个API密钥（循环分配）
        api_key = api_keys[i % len(api_keys)]
        api_client = FluxKontextAPI(api_key)

        filename = os.path.basename(image_path)

        # 过滤掉不支持的参数
        supported_params = {
            'aspect_ratio': aspect_ratio,
            'output_format': output_format,
            'safety_tolerance': safety_tolerance
        }

        # 从kwargs中只添加API支持的参数
        api_supported_keys = {'seed', 'prompt_upsampling', 'webhook_url', 'webhook_secret'}
        for key, value in kwargs.items():
            if key in api_supported_keys:
                supported_params[key] = value

        task_info = {
            'filename': filename,
            'image_path': image_path,
            'api_client': api_client,
            'prompt': prompt,
            'output_folder': output_folder,
            'filename_suffix': filename_suffix,
            'download_max_retries': download_max_retries,
            'download_retry_delay': download_retry_delay,
            'kwargs': supported_params
        }
        tasks.append(task_info)

    # 使用线程池并发处理图片
    logger.info(f"开始并发处理图片，最大并发数: {max_workers}")
    final_results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_task = {executor.submit(process_single_image, task): task for task in tasks}

        # 收集结果
        for future in concurrent.futures.as_completed(future_to_task):
            task = future_to_task[future]
            try:
                result = future.result()
                final_results.append(result)
                logger.info(f"完成处理: {task['filename']} - 状态: {result['status']}")
            except Exception as e:
                logger.error(f"处理任务时发生异常 {task['filename']}: {str(e)}")
                final_results.append({
                    "image": task['image_path'],
                    "filename": task['filename'],
                    "error": f"处理异常: {str(e)}",
                    "status": "exception"
                })

    logger.info(f"批量处理完成：总计 {len(final_results)} 个任务")
    return final_results


def process_images_with_kontext(image_folder: str,
                                excel_path: str = DEFAULT_KONTEXT_ACCOUNTS_EXCEL,
                                prompt: str = "a beautiful landscape",
                                output_folder: Optional[str] = None,
                                filename_suffix: str = "_kontext",
                                download_max_retries: int = 3,
                                download_retry_delay: int = 2,
                                max_workers: int = 4,
                                **kwargs) -> List[Dict[str, Any]]:
    """
    批量处理图片，使用Kontext API生成新图片（支持并发处理）

    采用并发处理策略：
    使用多个API密钥并发处理多个图片，每个图片：提交任务 -> 等待完成 -> 立即下载结果

    Args:
        image_folder (str): 输入图片文件夹路径
        excel_path (str): Excel文件路径，默认为指定路径
        prompt (str): 生成图片的提示词
        output_folder (str): 输出图片文件夹路径
        filename_suffix (str): 保存文件名的后缀，默认为"_kontext"
        download_max_retries (int): 图片下载最大重试次数，默认3次
        download_retry_delay (float): 图片下载重试间隔（秒），默认2秒
        max_workers (int): 最大并发数，默认4
        **kwargs: 其他API参数

    Returns:
        List[Dict[str, Any]]: 处理结果列表，每个元素包含：
            - image: 原始图片路径
            - filename: 文件名
            - response: API响应（如果成功）
            - saved_images: 保存的图片路径列表（如果成功）
            - error: 错误信息（如果失败）
            - status: 处理状态 (success/failed/timeout/download_failed等)
    """
    # 输入验证
    if not os.path.exists(image_folder):
        logger.error(f"图片文件夹不存在: {image_folder}")
        return []

    # 设置输出文件夹
    if not output_folder:
        output_folder = os.path.join(os.path.dirname(image_folder), "kontext_output")
    os.makedirs(output_folder, exist_ok=True)

    # 从Excel文件读取API密钥
    api_keys = load_api_keys_from_excel(excel_path)
    if not api_keys:
        logger.error("没有可用的API密钥")
        return []
    logger.info(f"{api_keys}")
    logger.info(f"读取到 {len(api_keys)} 个API密钥")

    # 获取图片文件列表
    image_files = [f for f in os.listdir(image_folder)
                   if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]

    if not image_files:
        logger.warning(f"文件夹中没有找到有效的图片文件: {image_folder}")
        return []

    logger.info(f"找到 {len(image_files)} 个图片文件")

    # 准备并发处理的任务列表
    tasks = []
    for i, filename in enumerate(image_files):
        image_path = os.path.join(image_folder, filename)
        # 为每个任务分配一个API客户端（使用不同的API密钥）
        api_key_index = i % len(api_keys)
        api_client = FluxKontextAPI([api_keys[api_key_index]], excel_path)

        task_info = {
            'filename': filename,
            'image_path': image_path,
            'api_client': api_client,
            'prompt': prompt,
            'output_folder': output_folder,
            'filename_suffix': filename_suffix,
            'download_max_retries': download_max_retries,
            'download_retry_delay': download_retry_delay,
            'kwargs': kwargs
        }
        tasks.append(task_info)

    # 使用线程池并发处理图片
    logger.info(f"开始并发处理图片，最大并发数: {max_workers}")
    final_results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_task = {executor.submit(process_single_image, task): task for task in tasks}

        # 收集结果
        for future in concurrent.futures.as_completed(future_to_task):
            task = future_to_task[future]
            try:
                result = future.result()
                final_results.append(result)
                logger.info(f"完成处理: {task['filename']} - 状态: {result['status']}")
            except Exception as e:
                logger.error(f"处理任务时发生异常 {task['filename']}: {str(e)}")
                final_results.append({
                    "image": task['image_path'],
                    "filename": task['filename'],
                    "error": f"处理异常: {str(e)}",
                    "status": "exception"
                })

    logger.info(f"批量处理完成：总计 {len(final_results)} 个任务")
    return final_results


if __name__ == "__main__":
    # Excel文件路径
    excel_path = DEFAULT_KONTEXT_ACCOUNTS_EXCEL
    # 摄影室灯光
    x = "Add professional studio-style lighting to this product image. Keep the original figure exactly the same — do not alter the position, shape, facial features, clothing textures, or any visual details. Maintain the white background, but introduce soft, diffused shadows and realistic lighting gradients to simulate a clean photography studio setup. Enhance material highlights subtly to bring out fabric texture and depth, while preserving a clean, high-end aesthetic suitable for e-commerce display.4k"
    #白底图
    prompt = "Front-facing product image on a pure white background. Retain the original object in its entirety—no changes to position, shape, or texture. Use clean, professional studio lighting with soft, diffused shadows for subtle depth. Apply gentle highlights to enhance material texture without adding color cast or extraneous reflections. Maintain a crisp, high‑end e-commerce aesthetic at 4K resolution."
    # 侧边图
    y = "Side‑view product shot on a pure white background. Retain the original object exactly—no changes to position, shape, fabric texture or visual details. Use clean, professional studio lighting: apply a key light from one side (45° to the product) and a softer fill or reflector on the opposite side to gently balance shadows. Add subtle rim/back light if needed to separate edges. Introduce soft, diffused shadows and natural lighting gradients to enhance texture depth without harsh contrast. Maintain a crisp, high‑end e‑commerce aesthetic at 4K resolution."
    # 场景图
    z = "Scene: front‑view product centered on a clean white seamless backdrop with minimal lifestyle props (e.g. a small riser, neutral-tone decor elements) arranged to the side – maintain exact product position, shape, textures; lighting: professional studio setup using three‑point lighting—key softbox at 45° front-side, fill light from opposite side, optional rim/back light for edge separation—all at ~5500K with high CRI; soft, diffused shadows and gentle light gradients; subtle specular highlights to bring out material depth without glare; clean, high‑end e‑commerce aesthetic in 4K resolution"
    # 手办
    c = "Generate a high-tech, futuristic sci-fi illustration based on the uploaded figure photo. The figure's pose, proportions, facial features, outfit, colors, and accessories must remain 100% unchanged — preserve all original details. Integrate a sleek, dynamic background with glowing neon circuits, holographic HUD elements, shattered glass, digital particles, floating geometric shapes, and a high-contrast light source. Emphasize cinematic lighting, depth, and atmospheric glow. Style should feel like cyberpunk x anime fusion: cool, powerful, and elegant — suitable for collector-grade promotional artwork. Do not stylize or redraw the character, only enhance the environment."
    # 测试
    sd = "Transform the uploaded figure photo into a futuristic battle-ready sci-fi illustration. Keep the character’s pose, outfit, proportions, facial details, and all physical features completely unchanged — do not alter the original appearance. Place the figure in a high-tech combat environment filled with glowing energy circuits, floating drones, digital distortion effects, and an abstract mechanical backdrop. Incorporate electric arcs, laser light beams, and particle trails to suggest motion and intensity. Use a vivid color palette of deep blues, purples, and cyan with bright highlights to create a cinematic, powerful, and immersive mood. This image should feel like key art from a AAA-level anime sci-fi universe. Absolutely no changes to the figure — only enhance the environment with futuristic visual effects."


    #en广告
    x1 = "Ultra realistic, hyper-detailed photograph of the London financial district skyline with iconic UK landmarks such as Big Ben and Tower Bridge, captured at golden hour with warm cinematic lighting. A semi-transparent, softly blurred candlestick chart subtly overlaid in the sky, not too visible, just enough to suggest finance. In the foreground, a wooden desk with a vintage brass desk lamp illuminating a sheet of paper with faint handwritten numbers and arrows. Shot on a Canon EOS R5 with a 50mm f/1.2 lens, shallow depth of field, photorealistic textures, 8k resolution. --ar 16:9 --v 6 --q 2 --style ultra-realistic --lighting cinematic --texture high-detail --color-grading filmic --no explicit financial charts --no clear candlestick charts --no visible company logos --no obvious text --no bank notes --no coins --no stock tickers --no trading app UI --no people pointing at charts --no exaggerated money imagery"
    #不太行
    x2 = "Ultra realistic, high-detail interior of a traditional British tea room with polished wooden tables, ornate teapots, and fine china, lit by soft natural daylight. On the table, next to a porcelain teacup, lies a leather-bound notebook open to pages with faint sketches, numbers, and arrows. Through the window, a blurred London skyline hints at finance without explicit charts. Photographed with a Leica SL2-S and 35mm f/1.4 lens, cinematic composition, realistic lighting, 8k ultra sharp detail. --ar 16:9 --v 6 --q 2 --style ultra-realistic --lighting cinematic --texture high-detail --color-grading filmic --no explicit financial charts --no clear candlestick charts --no visible company logos --no obvious text --no bank notes --no coins --no stock tickers --no trading app UI --no people pointing at charts --no exaggerated money imagery"
    x3 = "Ultra realistic, artistic-style photograph blending London landmarks such as Big Ben, Tower Bridge, and The Gherkin with abstract, faint stock-like trend lines integrated into the textures of walls and buildings, making them part of the architecture. Rich, elegant colors in blues, golds, and deep greys. Captured with Sony A1 and 50mm f/1.2 lens, HDR lighting, cinematic depth, photorealism, 8k ultra high detail. --ar 16:9 --v 6 --q 2 --style ultra-realistic --lighting cinematic --texture high-detail --color-grading filmic --no explicit financial charts --no clear candlestick charts --no visible company logos --no obvious text --no bank notes --no coins --no stock tickers --no trading app UI --no people pointing at charts --no exaggerated money imagery"
    # 示例1: 批量处理图片变体（基于输入图片生成变体）
    print("\n=== 批量处理图片变体示例 ===")
    image_folder = DEFAULT_KONTEXT_IMAGE_FOLDER
    variation_results = batch_process_image_variations(
        image_folder=image_folder,
        excel_path=excel_path,
        prompt=y,  # 场景图prompt
        output_folder="./image_variations",
        filename_suffix="_y",
        aspect_ratio="1:1",
        output_format="png",
        safety_tolerance=2,
        max_workers=10,
        download_max_retries=5,
        download_retry_delay=3
    )

    # 统计处理结果
    variation_success_count = len([r for r in variation_results if r.get('status') == 'success'])
    variation_total_count = len(variation_results)
    print(f"图片变体生成完成：成功 {variation_success_count}/{variation_total_count} 个任务")

    # 示例2: 多prompt批量生成（每个prompt生成一张图片）
    # print("\n=== 多prompt批量生成示例 ===")
    # prompts_list = [prompt]  # 使用定义的不同风格prompt
    # batch_prompt_results = batch_generate_from_prompts(
    #     prompts=prompts_list,
    #     excel_path=excel_path,
    #     output_folder="./generated_batch_prompts",
    #     filename_prefix="style",
    #     aspect_ratio="1:1",
    #     output_format="png",
    #     max_workers=3,
    #     download_max_retries=5,
    #     download_retry_delay=3
    # )
    #
    # # 统计生成结果
    # batch_prompt_success_count = len([r for r in batch_prompt_results if r.get('status') == 'success'])
    # batch_prompt_total_count = len(batch_prompt_results)
    # print(f"多prompt批量生成完成：成功 {batch_prompt_success_count}/{batch_prompt_total_count} 个任务")

    # 示例3: 纯prompt模式生成图片（单个prompt生成多张图片）
    # print("\n=== 单prompt多图生成示例 ===")
    # prompt_results = generate_images_from_single_prompt(
    #     prompt=x3,
    #     excel_path=excel_path,
    #     output_folder="./generated_images",
    #     num_images=3,  # 生成3张图片
    #     filename_prefix="cyberpunk",
    #     aspect_ratio="1:1",
    #     output_format="png",
    #     max_workers=3,
    #     download_max_retries=5,
    #     download_retry_delay=3
    # )
    #
    # # 统计生成结果
    # prompt_success_count = len([r for r in prompt_results if r.get('status') == 'success'])
    # prompt_total_count = len(prompt_results)
    # print(f"纯prompt生成完成：成功 {prompt_success_count}/{prompt_total_count} 个任务")
    # print("生成结果:", json.dumps(prompt_results, indent=2, ensure_ascii=False))
