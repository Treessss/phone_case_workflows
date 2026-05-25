#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片去重工具 - Kontext AI增强版

这个工具可以：
1. 检测重复图片（使用多种图像哈希算法）
2. 利用Kontext AI模型生成风格相似但内容不同的变体图片
3. 批量处理大量图片文件

参考了kontext.py中的API密钥管理方法
"""

import os
import sys
import time
import random
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import pandas as pd
import numpy as np
import requests
import threading
import queue
import imagehash
from PIL import Image, ImageTk
import cv2
import re
import uuid
from datetime import datetime
import urllib3
try:
    import easyocr
except ImportError:
    easyocr = None
    print("警告: easyocr未安装，无法使用OCR文字识别功能")

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 全局变量
API_KEYS = []
CURRENT_API_KEY_INDEX = 0
EXCEL_FILE_PATH = ""

# Google Ads金融服务验证相关关键词
FINANCIAL_KEYWORDS = [
    # 投资相关
    "投资", "理财", "收益", "回报", "利润", "赚钱", "盈利", "财富", "资产", "基金",
    "股票", "证券", "期货", "外汇", "债券", "保险", "银行", "贷款", "信贷", "融资",
    "借款", "放贷", "利息", "利率", "分红", "股息", "投机", "炒股", "炒币", "数字货币",
    "比特币", "以太坊", "加密货币", "区块链", "挖矿", "交易所", "钱包", "代币",
    # 承诺性词汇
    "保证", "承诺", "确保", "必赚", "稳赚", "无风险", "零风险", "100%", "百分百",
    "绝对", "肯定", "一定", "保本", "保息", "固定收益", "稳定收益", "高收益",
    "快速致富", "暴富", "发财", "致富", "一夜暴富", "轻松赚钱", "躺赚", "被动收入",
    # 英文关键词
    "investment", "finance", "profit", "return", "money", "cash", "loan", "credit",
    "bitcoin", "crypto", "trading", "forex", "stock", "fund", "insurance", "bank",
    "guarantee", "promise", "risk-free", "100%", "profit", "earn", "income", "wealth"
]

# 替换词典
REPLACEMENT_DICT = {
    "投资": "选择", "理财": "管理", "收益": "效果", "回报": "反馈", "利润": "价值",
    "赚钱": "获得", "盈利": "成功", "财富": "资源", "资产": "物品", "基金": "产品",
    "股票": "商品", "证券": "凭证", "期货": "商品", "外汇": "货币", "债券": "凭证",
    "保险": "保障", "银行": "机构", "贷款": "支持", "信贷": "信用", "融资": "支持",
    "借款": "获取", "放贷": "提供", "利息": "费用", "利率": "比率", "分红": "分享",
    "股息": "收入", "投机": "尝试", "炒股": "交易", "炒币": "交易", "数字货币": "数字资产",
    "比特币": "数字币", "以太坊": "数字币", "加密货币": "数字资产", "区块链": "技术",
    "挖矿": "计算", "交易所": "平台", "钱包": "工具", "代币": "凭证",
    "保证": "努力", "承诺": "目标", "确保": "尽力", "必赚": "可能获得", "稳赚": "稳定",
    "无风险": "低风险", "零风险": "风险较小", "100%": "很高", "百分百": "很高",
    "绝对": "通常", "肯定": "可能", "一定": "通常", "保本": "稳定", "保息": "稳定",
    "固定收益": "稳定效果", "稳定收益": "稳定效果", "高收益": "好效果",
    "快速致富": "快速成功", "暴富": "成功", "发财": "成功", "致富": "成功",
    "一夜暴富": "快速成功", "轻松赚钱": "轻松获得", "躺赚": "轻松获得", "被动收入": "额外收入"
}

# Kontext API类，参考自kontext.py
class FluxKontextAPI:
    """Kontext API封装类，处理API密钥轮换和请求"""

    def __init__(self, api_keys):
        self.api_keys = api_keys
        self.current_key_index = 0
        self.headers = self._update_headers()
        self.base_url = "https://api.bfl.ai/v1"
        self.invalid_keys = set()

    def _update_headers(self):
        """更新请求头部信息"""
        if not self.api_keys:
            return {}
        return {
            "Content-Type": "application/json",
            "x-key": self.api_keys[self.current_key_index]
        }

    def rotate_key(self):
        """轮换到下一个API密钥"""
        if not self.api_keys or len(self.api_keys) <= 1:
            return False

        # 标记当前密钥为无效
        self.invalid_keys.add(self.api_keys[self.current_key_index])

        # 尝试找到一个有效的密钥
        original_index = self.current_key_index
        while True:
            self.current_key_index = (self.current_key_index + 1) % len(self.api_keys)
            # 如果找到一个未被标记为无效的密钥，或者已经尝试了所有密钥
            if self.api_keys[self.current_key_index] not in self.invalid_keys or self.current_key_index == original_index:
                break

        # 更新请求头
        self.headers = self._update_headers()
        return self.current_key_index != original_index

    def generate_image(self, image_path, prompt=None, style=None, strength=0.5, creativity_level="高"):
        """生成图片变体

        Args:
            image_path: 原始图片路径
            prompt: 提示词，用于引导生成方向
            style: 风格描述
            strength: 变化强度，0.1-1.0之间
            creativity_level: 创新程度（"低", "中", "高", "极高"）

        Returns:
            生成的图片数据或None（如果失败）
        """
        if not self.api_keys:
            return None

        # 准备图片数据
        try:
            with open(image_path, "rb") as img_file:
                image_data = img_file.read()

            # 根据创新程度调整参数
            if creativity_level == "低":
                strength_multiplier = 0.8
                variation_params = {"temperature": 0.3, "diversity": 0.2}
            elif creativity_level == "中":
                strength_multiplier = 1.0
                variation_params = {"temperature": 0.5, "diversity": 0.4}
            elif creativity_level == "高":
                strength_multiplier = 1.2
                variation_params = {"temperature": 0.7, "diversity": 0.6}
            else:  # 极高
                strength_multiplier = 1.5
                variation_params = {"temperature": 0.9, "diversity": 0.8}

            # 调整强度并添加随机变化
            adjusted_strength = min(1.0, strength * strength_multiplier)
            random_strength_offset = random.uniform(-0.1, 0.1)
            final_strength = max(0.1, min(1.0, adjusted_strength + random_strength_offset))

            # 将图片编码为base64
            import base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')

            # 构建请求数据（使用正确的API格式）
            payload = {
                "prompt": prompt or "high quality image variation",
                "input_image": image_base64,
                "seed": random.randint(1, 10000000),
                "aspect_ratio": "1:1",
                "output_format": "jpeg",
                "prompt_upsampling": False,
                "safety_tolerance": 2
            }

            # 发送请求
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = requests.post(
                        f"{self.base_url}/flux-kontext-pro",
                        headers=self.headers,
                        json=payload,
                        timeout=60,
                        verify=False  # 跳过SSL证书验证
                    )

                    if response.status_code == 200:
                        result = response.json()
                        if "id" in result:
                            # 获取任务ID并等待完成
                            task_id = result["id"]
                            print(f"任务提交成功，ID: {task_id}")

                            # 等待任务完成
                            final_result = self.wait_for_result(task_id)
                            if final_result and final_result.get('status') == 'Ready':
                                if 'result' in final_result and 'sample' in final_result['result']:
                                    # 下载图片
                                    image_url = final_result['result']['sample']
                                    image_response = requests.get(image_url, timeout=60)
                                    if image_response.status_code == 200:
                                        return image_response.content
                            elif final_result and final_result.get('status') == 'Content Moderated':
                                if final_result.get('switch_key'):
                                    print("检测到Content Moderated状态，已切换API密钥，重新提交任务")
                                    # 重新提交任务，继续当前循环
                                    continue
                                else:
                                    print("检测到Content Moderated状态，但没有更多可用的API密钥")
                                    return None
                            return None
                    elif response.status_code == 402:
                        # API密钥无效，尝试轮换
                        if not self.rotate_key():
                            # 没有更多可用的密钥
                            return None
                        # 更新了密钥，重试
                        continue
                    else:
                        # 其他错误，等待后重试
                        time.sleep(2 ** attempt)  # 指数退避
                except Exception as e:
                    print(f"API请求异常: {e}")
                    time.sleep(2 ** attempt)  # 指数退避

            # 所有重试都失败
            return None

        except Exception as e:
            print(f"准备图片数据时出错: {e}")
            return None

    def get_result(self, request_id: str):
        """获取异步任务结果"""
        url = f"{self.base_url}/get_result"
        try:
            params = {"id": request_id}
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"获取结果时发生错误: {str(e)}")
            return None

    def wait_for_result(self, request_id: str, max_wait_time: int = 300, check_interval: int = 5):
        """等待异步任务完成并获取结果"""
        start_time = time.time()

        while time.time() - start_time < max_wait_time:
            result = self.get_result(request_id)

            if result:
                status = result.get('status')

                if status == 'Ready':
                    print(f"任务完成: {request_id}")
                    return result
                elif status == 'Error':
                    print(f"任务失败: {result.get('result', {}).get('error', '未知错误')}")
                    return result
                elif status in ['Task not found', 'Request not found']:
                    print(f"任务未找到: {request_id}")
                    return result
                elif status == 'Content Moderated':
                    print(f"任务状态: Content Moderated, 继续等待...")
                    # 检查是否需要切换API key
                    if self.rotate_key():
                        print("已切换到新的API密钥")
                        # 返回特殊状态，让调用方重新提交任务
                        return {'status': 'Content Moderated', 'switch_key': True}
                    else:
                        print("没有更多可用的API密钥")
                        return {'status': 'Content Moderated', 'switch_key': False}
                else:
                    print(f"任务状态: {status}, 继续等待...")

            time.sleep(check_interval)

        print(f"等待超时: {request_id}")
        return None

# 辅助函数
def load_api_keys_from_excel(file_path):
    """从Excel文件加载API密钥

    Args:
        file_path: Excel文件路径

    Returns:
        API密钥列表
    """
    try:
        df = pd.read_excel(file_path)
        if 'status' in df.columns and 'api_key' in df.columns:
            # 只获取状态为"已完成"的API密钥
            valid_keys = df[df['status'] == "已完成"]['api_key'].tolist()
            return [key for key in valid_keys if key and isinstance(key, str)]
        else:
            messagebox.showerror("错误", "Excel文件格式不正确，需要包含'status'和'api_key'列")
            return []
    except Exception as e:
        messagebox.showerror("错误", f"加载API密钥失败: {e}")
        return []

def remove_invalid_api_key_from_excel(file_path, invalid_key):
    """从Excel文件中移除无效的API密钥

    Args:
        file_path: Excel文件路径
        invalid_key: 无效的API密钥
    """
    try:
        df = pd.read_excel(file_path)
        if 'api_key' in df.columns and 'status' in df.columns:
            # 找到匹配的行并更新状态
            mask = df['api_key'] == invalid_key
            if mask.any():
                df.loc[mask, 'status'] = "无效"
                df.to_excel(file_path, index=False)
                return True
        return False
    except Exception as e:
        print(f"更新Excel文件失败: {e}")
        return False

def compute_image_hashes(image_path):
    """计算图片的多种哈希值

    Args:
        image_path: 图片路径

    Returns:
        包含不同哈希值的字典或None（如果失败）
    """
    try:
        img = Image.open(image_path)
        # 转换为RGB模式（处理RGBA等其他模式）
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # 计算不同类型的哈希
        phash = imagehash.phash(img)
        ahash = imagehash.average_hash(img)
        dhash = imagehash.dhash(img)

        return {
            'phash': phash,
            'ahash': ahash,
            'dhash': dhash,
            'path': image_path,
            'filename': os.path.basename(image_path)
        }
    except Exception as e:
        print(f"计算图片哈希失败 {image_path}: {e}")
        return None

def detect_financial_keywords(text):
    """检测文本中的金融关键词

    Args:
        text: 要检测的文本

    Returns:
        包含检测到的关键词列表
    """
    detected_keywords = []
    text_lower = text.lower()

    for keyword in FINANCIAL_KEYWORDS:
        if keyword.lower() in text_lower:
            detected_keywords.append(keyword)

    return detected_keywords

def replace_financial_keywords(text):
    """替换文本中的金融关键词

    Args:
        text: 要替换的文本

    Returns:
        替换后的文本和替换记录
    """
    replaced_text = text
    replacements = []

    for keyword, replacement in REPLACEMENT_DICT.items():
        if keyword in replaced_text:
            replaced_text = replaced_text.replace(keyword, replacement)
            replacements.append(f"{keyword} -> {replacement}")

    return replaced_text, replacements

def extract_text_from_image(image_path):
    """从图片中提取文字

    Args:
        image_path: 图片路径

    Returns:
        提取到的文字内容
    """
    if easyocr is None:
        return "OCR功能不可用，请安装easyocr库"

    try:
        # 初始化OCR读取器（支持中英文）
        reader = easyocr.Reader(['ch_sim', 'en'])

        # 读取图片中的文字
        results = reader.readtext(image_path)

        # 提取文字内容
        extracted_text = ""
        for (bbox, text, confidence) in results:
            if confidence > 0.5:  # 只保留置信度较高的文字
                extracted_text += text + " "

        return extracted_text.strip()

    except Exception as e:
        return f"文字提取失败: {str(e)}"

def check_google_ads_compliance(image_path):
    """检查图片是否符合Google Ads金融服务政策

    Args:
        image_path: 图片路径

    Returns:
        检查结果字典，包含是否合规、检测到的关键词、建议替换等
    """
    result = {
        'compliant': True,
        'extracted_text': '',
        'detected_keywords': [],
        'suggested_replacements': [],
        'modified_text': ''
    }

    try:
        # 提取图片中的文字
        extracted_text = extract_text_from_image(image_path)
        result['extracted_text'] = extracted_text

        if "OCR功能不可用" in extracted_text or "文字提取失败" in extracted_text:
            result['compliant'] = None  # 无法检测
            return result

        # 检测金融关键词
        detected_keywords = detect_financial_keywords(extracted_text)
        result['detected_keywords'] = detected_keywords

        if detected_keywords:
            result['compliant'] = False

            # 生成替换建议
            modified_text, replacements = replace_financial_keywords(extracted_text)
            result['suggested_replacements'] = replacements
            result['modified_text'] = modified_text

        return result

    except Exception as e:
        result['compliant'] = None
        result['extracted_text'] = f"检查失败: {str(e)}"
        return result

def find_duplicate_images(image_files, threshold=0.85, hash_mode="平衡"):
    """查找重复图片

    Args:
        image_files: 图片文件路径列表
        threshold: 相似度阈值（0-1之间）
        hash_mode: 检测模式（"严格", "平衡", "宽松"）

    Returns:
        重复图片组列表
    """
    # 计算所有图片的哈希值
    image_hashes = []
    for img_path in image_files:
        hash_data = compute_image_hashes(img_path)
        if hash_data:
            image_hashes.append(hash_data)

    # 根据模式设置权重
    if hash_mode == "严格":
        # 严格模式：三种哈希都要相似
        weights = {'phash': 0.4, 'ahash': 0.3, 'dhash': 0.3}
        min_matches = 3  # 需要所有哈希都匹配
    elif hash_mode == "宽松":
        # 宽松模式：主要依赖感知哈希
        weights = {'phash': 0.7, 'ahash': 0.2, 'dhash': 0.1}
        min_matches = 1  # 只需要一种哈希匹配
    else:  # 平衡模式
        weights = {'phash': 0.5, 'ahash': 0.3, 'dhash': 0.2}
        min_matches = 2  # 需要至少两种哈希匹配

    # 查找重复
    duplicates = []
    processed = set()

    for i, img1 in enumerate(image_hashes):
        if img1['path'] in processed:
            continue

        group = [img1]
        for j, img2 in enumerate(image_hashes):
            if i == j or img2['path'] in processed:
                continue

            # 计算三种哈希的相似度
            phash_sim = 1 - (img1['phash'] - img2['phash']) / 64.0
            ahash_sim = 1 - (img1['ahash'] - img2['ahash']) / 64.0
            dhash_sim = 1 - (img1['dhash'] - img2['dhash']) / 64.0

            # 计算匹配的哈希数量
            matches = 0
            if phash_sim >= threshold: matches += 1
            if ahash_sim >= threshold: matches += 1
            if dhash_sim >= threshold: matches += 1

            # 计算加权平均相似度
            weighted_sim = (phash_sim * weights['phash'] +
                          ahash_sim * weights['ahash'] +
                          dhash_sim * weights['dhash'])

            # 根据模式判断是否为重复
            is_duplicate = False
            if hash_mode == "严格":
                is_duplicate = matches >= min_matches and weighted_sim >= threshold
            elif hash_mode == "宽松":
                is_duplicate = matches >= min_matches or weighted_sim >= threshold * 0.8
            else:  # 平衡模式
                is_duplicate = matches >= min_matches and weighted_sim >= threshold * 0.9

            if is_duplicate:
                group.append(img2)
                processed.add(img2['path'])

        if len(group) > 1:
            # 只有当找到重复时才添加组
            duplicates.append(group)
            processed.add(img1['path'])

    return duplicates

def generate_random_prompt(creativity_level="高"):
    """生成阳光明媚积极向上的金融广告素材提示词

    Args:
        creativity_level: 创新程度（"低", "中", "高", "极高"）
    """
    # 阳光明媚积极向上的形容词
    if creativity_level == "低":
        adjectives = ["bright", "cheerful", "optimistic", "positive", "sunny", "uplifting", "confident", "trustworthy"]
        actions = ["enhance", "brighten", "optimize", "improve"]
        variations = ["with sunny atmosphere", "with positive energy", "with confident appeal"]
    elif creativity_level == "中":
        adjectives = ["radiant", "inspiring", "energetic", "successful", "prosperous", "dynamic", "professional", "reliable", "vibrant", "engaging"]
        actions = ["transform", "energize", "revitalize", "modernize", "enhance"]
        variations = ["with professional appeal", "with energetic vibes", "with trustworthy atmosphere"]
    elif creativity_level == "高":
        adjectives = [
            "luminous", "brilliant", "triumphant", "empowering", "motivational", "aspirational", "innovative",
            "forward-thinking", "progressive", "cutting-edge", "visionary", "breakthrough"
        ]
        actions = ["revolutionize", "illuminate", "empower", "inspire", "transform brilliantly"]
        variations = [
            "with empowering energy", "with aspirational appeal", "with innovative spirit",
            "with breakthrough confidence", "with visionary optimism"
        ]
    else:  # 极高
        adjectives = [
            "extraordinary", "phenomenal", "game-changing", "life-transforming", "revolutionary", "paradigm-shifting",
            "future-defining", "wealth-building", "success-oriented", "achievement-focused", "prosperity-driven"
        ]
        actions = [
            "completely transform", "revolutionize brilliantly", "empower dramatically", "inspire magnificently",
            "illuminate powerfully", "energize spectacularly"
        ]
        variations = [
            "with life-changing potential", "with wealth-building confidence", "with success-oriented energy",
            "with prosperity-focused appeal", "with achievement-driven motivation"
        ]

    # 金融广告相关的积极名词
    if creativity_level in ["低", "中"]:
        nouns = ["design", "advertisement", "marketing material", "promotional content", "visual", "campaign", "presentation"]
    else:
        nouns = [
            "financial advertisement", "investment promotion", "wealth-building campaign", "success story visual",
            "prosperity showcase", "achievement presentation", "opportunity highlight", "growth visualization"
        ]

    # 金融广告特有的积极元素
    financial_elements = [
        "featuring growth charts", "showcasing success stories", "highlighting opportunities", "emphasizing security",
        "displaying progress indicators", "presenting achievement milestones", "illustrating financial growth",
        "demonstrating value creation", "showing positive outcomes", "featuring satisfied clients"
    ]

    # 像素化风格元素
    pixel_elements = [
        "with clean pixelated style", "in modern pixel art format", "with retro-digital aesthetic",
        "featuring pixel-perfect graphics", "in contemporary 8-bit style", "with stylized pixel design"
    ]

    adj = random.choice(adjectives)
    noun = random.choice(nouns)
    action = random.choice(actions)
    variation = random.choice(variations)
    financial_element = random.choice(financial_elements)
    pixel_element = random.choice(pixel_elements)

    # 专门针对金融广告的模板
    if creativity_level == "低":
        templates = [
            f"{action} this {noun} to be more {adj} and professional",
            f"Create a {adj} financial {noun} {pixel_element}",
            f"Design a {adj} {noun} {financial_element}"
        ]
    elif creativity_level == "中":
        templates = [
            f"{action} this {noun} to be more {adj} {variation} {pixel_element}",
            f"Create a {adj} financial {noun} {financial_element} {pixel_element}",
            f"Design a {adj} {noun} {variation} {financial_element}"
        ]
    else:  # 高或极高
        templates = [
            f"{action} this {noun} to be more {adj} {variation} {pixel_element}",
            f"Create a {adj} financial {noun} {financial_element} {pixel_element} while maintaining professional appeal",
            f"{action} the {noun} with {adj} characteristics {variation} {financial_element}",
            f"Generate a {adj} financial advertisement {financial_element} {pixel_element} {variation}",
            f"Transform this into a {adj} {noun} {financial_element} {pixel_element}",
            f"Design a {adj} wealth-focused {noun} {financial_element} {variation} {pixel_element}",
            f"Create an inspiring financial {noun} {financial_element} {variation} with sunny optimism"
        ]

    return random.choice(templates)

def generate_random_style():
    """生成阳光明媚积极向上的金融广告素材风格描述"""
    # 阳光明媚的颜色风格
    color_styles = [
        "bright sunny color palette", "warm golden tones", "vibrant optimistic colors",
        "fresh morning light colors", "energetic blue and gold scheme", "confident green and white palette",
        "professional blue and silver tones", "trustworthy navy and gold colors", "success-oriented green palette",
        "prosperity gold and white scheme", "clean corporate color harmony", "uplifting bright color combination"
    ]

    # 积极向上的纹理和材质
    texture_styles = [
        "clean professional finish", "smooth polished surface", "premium metallic accents",
        "crisp paper texture", "elegant fabric simulation", "modern glass effect",
        "high-quality matte finish", "luxurious glossy shine", "sophisticated texture blend",
        "pixel-perfect digital texture", "clean geometric patterns", "professional gradient overlay"
    ]

    # 专业的构图和布局
    composition_styles = [
        "balanced professional composition", "centered trust-building layout", "dynamic upward diagonal emphasis",
        "golden ratio placement", "clean minimalist spacing", "organized grid arrangement",
        "layered depth for credibility", "modern flat design approach", "confident 3D perspective",
        "focused detail highlighting", "wide success-oriented view", "structured professional arrangement"
    ]

    # 明亮积极的光照效果
    lighting_styles = [
        "bright natural daylight", "soft professional lighting", "warm golden hour glow",
        "clean studio lighting setup", "optimistic bright illumination", "confident directional light",
        "high-key brightness for positivity", "even professional lighting", "uplifting ambient glow",
        "success-highlighting spotlight", "trustworthy soft shadows", "energetic bright contrast"
    ]

    # 金融广告专业艺术风格
    artistic_styles = [
        "modern corporate design style", "clean professional aesthetic", "trustworthy business look",
        "contemporary financial design", "sophisticated pixel art style", "premium brand aesthetic",
        "confident minimalist approach", "success-oriented visual style", "professional infographic look",
        "modern wealth-building design", "clean investment-focused style", "upscale financial presentation"
    ]

    # 金融广告特有的视觉元素
    financial_visual_elements = [
        "featuring upward trending arrows", "with growth chart overlays", "including success indicators",
        "showing progress bars", "displaying achievement badges", "highlighting milestone markers",
        "with prosperity symbols", "featuring security shields", "including trust seals",
        "showing positive statistics", "with professional certifications", "featuring client testimonials"
    ]

    # 像素化风格的专业表现
    pixel_style_elements = [
        "in crisp pixel art format", "with clean 8-bit professional style", "featuring modern pixelated design",
        "in retro-digital business aesthetic", "with pixel-perfect corporate graphics", "in contemporary pixel art style",
        "featuring stylized pixel elements", "with clean digital art approach", "in modern pixel-based design"
    ]

    # 随机选择不同类型的风格
    style_categories = [color_styles, texture_styles, composition_styles, lighting_styles, artistic_styles]
    selected_category = random.choice(style_categories)
    primary_style = random.choice(selected_category)

    # 添加金融和像素元素
    financial_element = random.choice(financial_visual_elements)
    pixel_element = random.choice(pixel_style_elements)

    # 有40%的概率添加第二个风格元素
    if random.random() < 0.4:
        secondary_category = random.choice([cat for cat in style_categories if cat != selected_category])
        secondary_style = random.choice(secondary_category)
        return f"{primary_style} with {secondary_style} {financial_element} {pixel_element}"

    # 有60%的概率添加金融或像素元素
    if random.random() < 0.6:
        return f"{primary_style} {financial_element} {pixel_element}"

    return f"{primary_style} {pixel_element}"

# GUI类
class ImageDeduplicationApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("图片去重工具 - Kontext AI增强版")
        self.geometry("900x700")
        self.minsize(800, 600)

        # 全局变量
        self.api_keys = []
        self.kontext_api = None
        self.input_image = ""
        self.output_folder = ""
        self.duplicate_groups = []
        self.current_group_index = 0
        self.processing_queue = queue.Queue()
        self.stop_processing = False
        self.cached_image_files = []

        # 创建主框架
        self.create_widgets()

        # 绑定关闭事件
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        """创建GUI组件"""
        # 创建标签页控件
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 设置页面
        self.setup_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.setup_frame, text="设置")

        # 图片预览页面
        self.duplicates_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.duplicates_frame, text="图片预览")

        # 日志页面
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text="日志")

        # 设置页面内容
        self.create_setup_widgets()

        # 重复图片页面内容
        self.create_duplicates_widgets()

        # 日志页面内容
        self.create_log_widgets()

    def create_setup_widgets(self):
        """创建设置页面组件"""
        # API密钥设置
        api_frame = ttk.LabelFrame(self.setup_frame, text="API密钥设置")
        api_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(api_frame, text="API密钥Excel文件:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)

        self.api_file_var = tk.StringVar()
        ttk.Entry(api_frame, textvariable=self.api_file_var, width=50).grid(row=0, column=1, padx=5, pady=5, sticky=tk.W+tk.E)

        ttk.Button(api_frame, text="浏览", command=self.browse_api_file).grid(row=0, column=2, padx=5, pady=5)
        ttk.Button(api_frame, text="加载API密钥", command=self.load_api_keys).grid(row=0, column=3, padx=5, pady=5)

        self.api_status_var = tk.StringVar(value="未加载API密钥")
        ttk.Label(api_frame, textvariable=self.api_status_var).grid(row=1, column=0, columnspan=4, padx=5, pady=5, sticky=tk.W)

        # 图片选择设置
        image_frame = ttk.LabelFrame(self.setup_frame, text="图片选择")
        image_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(image_frame, text="选择图片:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)

        self.input_image_var = tk.StringVar()
        ttk.Entry(image_frame, textvariable=self.input_image_var, width=50).grid(row=0, column=1, padx=5, pady=5, sticky=tk.W+tk.E)

        ttk.Button(image_frame, text="浏览", command=self.browse_input_image).grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(image_frame, text="输出文件夹:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)

        self.output_folder_var = tk.StringVar()
        ttk.Entry(image_frame, textvariable=self.output_folder_var, width=50).grid(row=1, column=1, padx=5, pady=5, sticky=tk.W+tk.E)

        ttk.Button(image_frame, text="浏览", command=self.browse_output_folder).grid(row=1, column=2, padx=5, pady=5)

        # 参数设置
        param_frame = ttk.LabelFrame(self.setup_frame, text="参数设置")
        param_frame.pack(fill=tk.X, padx=10, pady=5)
        param_frame.columnconfigure(1, weight=1)

        # 相似度阈值设置
        ttk.Label(param_frame, text="相似度阈值 (0.1-1.0):").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)

        self.threshold_var = tk.DoubleVar(value=0.75)  # 降低默认阈值，使检测更宽松
        threshold_scale = ttk.Scale(param_frame, from_=0.1, to=1.0, variable=self.threshold_var, orient=tk.HORIZONTAL, length=200)
        threshold_scale.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W+tk.E)
        threshold_scale.set(0.75)

        threshold_value = ttk.Label(param_frame, text="0.75")
        threshold_value.grid(row=0, column=2, padx=5, pady=5)

        # 更新阈值显示
        def update_threshold_value(*args):
            threshold_value.config(text=f"{self.threshold_var.get():.2f}")

        self.threshold_var.trace_add("write", update_threshold_value)

        # 变化强度设置
        ttk.Label(param_frame, text="变化强度 (0.1-1.0):").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)

        self.strength_var = tk.DoubleVar(value=0.7)  # 增加默认强度
        strength_scale = ttk.Scale(param_frame, from_=0.1, to=1.0, variable=self.strength_var, orient=tk.HORIZONTAL, length=200)
        strength_scale.grid(row=1, column=1, padx=5, pady=5, sticky=tk.W+tk.E)
        strength_scale.set(0.7)

        strength_value = ttk.Label(param_frame, text="0.70")
        strength_value.grid(row=1, column=2, padx=5, pady=5)

        # 更新强度显示
        def update_strength_value(*args):
            strength_value.config(text=f"{self.strength_var.get():.2f}")

        self.strength_var.trace_add("write", update_strength_value)

        # 变体数量设置
        ttk.Label(param_frame, text="每张图片生成变体数量:").grid(row=2, column=0, padx=5, pady=5, sticky=tk.W)

        self.variant_count_var = tk.IntVar(value=2)
        variant_count_scale = ttk.Scale(param_frame, from_=1, to=5, variable=self.variant_count_var, orient=tk.HORIZONTAL, length=200)
        variant_count_scale.grid(row=2, column=1, padx=5, pady=5, sticky=tk.W+tk.E)
        variant_count_scale.set(2)

        variant_count_value = ttk.Label(param_frame, text="2")
        variant_count_value.grid(row=2, column=2, padx=5, pady=5)

        # 更新变体数量显示
        def update_variant_count_value(*args):
            variant_count_value.config(text=f"{self.variant_count_var.get()}")

        self.variant_count_var.trace_add("write", update_variant_count_value)

        # 提示词创新程度
        ttk.Label(param_frame, text="提示词创新程度:").grid(row=3, column=0, padx=5, pady=5, sticky=tk.W)

        self.creativity_var = tk.StringVar(value="高")
        creativity_combo = ttk.Combobox(param_frame, textvariable=self.creativity_var, values=["低", "中", "高", "极高"], state="readonly")
        creativity_combo.grid(row=3, column=1, padx=5, pady=5, sticky=tk.W)

        # 哈希算法权重设置
        ttk.Label(param_frame, text="检测算法模式:").grid(row=4, column=0, padx=5, pady=5, sticky=tk.W)

        self.hash_mode_var = tk.StringVar(value="平衡")
        hash_mode_combo = ttk.Combobox(param_frame, textvariable=self.hash_mode_var, values=["严格", "平衡", "宽松"], state="readonly")
        hash_mode_combo.grid(row=4, column=1, padx=5, pady=5, sticky=tk.W)

        # Google Ads金融服务验证检测
        self.google_ads_check_var = tk.BooleanVar(value=False)
        google_ads_check = ttk.Checkbutton(param_frame, text="检测并修改可能触发Google Ads金融服务验证的文案", variable=self.google_ads_check_var)
        google_ads_check.grid(row=5, column=0, columnspan=2, padx=5, pady=5, sticky=tk.W)

        # 操作按钮
        button_frame = ttk.Frame(self.setup_frame)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        self.generate_button = ttk.Button(button_frame, text="生成变体图片", command=self.generate_variations)
        self.generate_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = ttk.Button(button_frame, text="停止处理", command=self.stop_processing_task)
        self.stop_button.pack(side=tk.LEFT, padx=5)

        # 进度条
        self.progress_var = tk.DoubleVar(value=0.0)
        self.progress_bar = ttk.Progressbar(self.setup_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, padx=10, pady=5)

        self.progress_label = ttk.Label(self.setup_frame, text="就绪")
        self.progress_label.pack(anchor=tk.W, padx=10)

    def create_duplicates_widgets(self):
        """创建图片预览页面组件"""
        # 图片预览框架
        preview_frame = ttk.LabelFrame(self.duplicates_frame, text="选中的图片预览")
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 创建画布用于显示图片
        self.preview_canvas = tk.Canvas(preview_frame, bg="white")
        self.preview_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 图片信息标签
        self.image_info_label = ttk.Label(preview_frame, text="请选择一张图片")
        self.image_info_label.pack(anchor=tk.W, padx=5, pady=5)

        # 刷新预览按钮
        refresh_button = ttk.Button(preview_frame, text="刷新预览", command=self.refresh_preview)
        refresh_button.pack(anchor=tk.W, padx=5, pady=5)

    def create_log_widgets(self):
        """创建日志页面组件"""
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(self.log_frame, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.log_text.config(state=tk.DISABLED)

        # 清除按钮
        ttk.Button(self.log_frame, text="清除日志", command=self.clear_log).pack(anchor=tk.E, padx=10, pady=5)

    def log(self, message):
        """添加日志消息"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"

        # 在主线程中更新UI
        def update_log():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, log_message)
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)

        if threading.current_thread() is threading.main_thread():
            update_log()
        else:
            self.after(0, update_log)

    def clear_log(self):
        """清除日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def browse_api_file(self):
        """浏览API密钥Excel文件"""
        file_path = filedialog.askopenfilename(filetypes=[("Excel文件", "*.xlsx *.xls")])
        if file_path:
            self.api_file_var.set(file_path)

    def browse_input_image(self):
        """浏览输入图片文件"""
        file_path = filedialog.askopenfilename(
            title="选择图片文件",
            filetypes=[
                ("图片文件", "*.jpg *.jpeg *.png *.bmp *.gif"),
                ("JPEG文件", "*.jpg *.jpeg"),
                ("PNG文件", "*.png"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.input_image_var.set(file_path)
            self.input_image = file_path
            self.refresh_preview()

    def refresh_preview(self):
        """刷新图片预览"""
        if not self.input_image or not os.path.exists(self.input_image):
            self.preview_canvas.delete("all")
            self.image_info_label.config(text="请选择一张图片")
            return

        try:
            # 清除画布
            self.preview_canvas.delete("all")

            # 获取画布大小
            canvas_width = self.preview_canvas.winfo_width()
            canvas_height = self.preview_canvas.winfo_height()

            # 确保画布有合理的大小
            if canvas_width < 50 or canvas_height < 50:
                canvas_width = 600
                canvas_height = 400

            # 加载图片
            img = Image.open(self.input_image)

            # 计算缩放比例，保持宽高比
            img_width, img_height = img.size
            scale_w = (canvas_width - 40) / img_width
            scale_h = (canvas_height - 40) / img_height
            scale = min(scale_w, scale_h, 1.0)  # 不放大图片

            new_width = int(img_width * scale)
            new_height = int(img_height * scale)

            # 调整图片大小
            img = img.resize((new_width, new_height), Image.LANCZOS)

            # 转换为PhotoImage
            self.preview_photo = ImageTk.PhotoImage(img)

            # 在画布中心显示图片
            x = canvas_width // 2
            y = canvas_height // 2
            self.preview_canvas.create_image(x, y, image=self.preview_photo)

            # 更新图片信息
            filename = os.path.basename(self.input_image)
            file_size = os.path.getsize(self.input_image)
            size_mb = file_size / (1024 * 1024)
            info_text = f"文件: {filename} | 尺寸: {img_width}x{img_height} | 大小: {size_mb:.2f}MB"
            self.image_info_label.config(text=info_text)

        except Exception as e:
            self.log(f"预览图片时出错: {e}")
            self.image_info_label.config(text=f"预览失败: {str(e)}")

    def browse_output_folder(self):
        """浏览输出文件夹"""
        folder_path = filedialog.askdirectory(title="选择输出文件夹")
        if folder_path:
            self.output_folder_var.set(folder_path)
            self.output_folder = folder_path

    def load_api_keys(self):
        """加载API密钥"""
        file_path = self.api_file_var.get()
        if not file_path:
            messagebox.showerror("错误", "请选择API密钥Excel文件")
            return

        global API_KEYS, EXCEL_FILE_PATH
        API_KEYS = load_api_keys_from_excel(file_path)
        EXCEL_FILE_PATH = file_path

        if API_KEYS:
            self.api_keys = API_KEYS
            self.kontext_api = FluxKontextAPI(self.api_keys)
            self.api_status_var.set(f"已加载 {len(self.api_keys)} 个API密钥")
            self.log(f"成功加载 {len(self.api_keys)} 个API密钥")
        else:
            self.api_status_var.set("未找到有效的API密钥")
            self.log("未找到有效的API密钥")

    def detect_duplicates(self):
        """检测重复图片"""
        if not self.input_folder:
            messagebox.showerror("错误", "请选择输入文件夹")
            return

        # 清除之前的结果
        self.duplicate_groups = []
        self.group_listbox.delete(0, tk.END)
        self.preview_canvas.delete("all")

        # 启动处理线程
        self.stop_processing = False
        threading.Thread(target=self.detect_duplicates_thread, daemon=True).start()

    def detect_duplicates_thread(self):
        """检测重复图片的线程"""
        try:
            self.log(f"开始检测重复图片，文件夹: {self.input_folder}")
            self.update_progress(0, "正在扫描图片文件...")

            # 获取所有图片文件
            image_extensions = (".jpg", ".jpeg", ".png", ".bmp", ".gif")
            image_files = []

            for root, _, files in os.walk(self.input_folder):
                for file in files:
                    if file.lower().endswith(image_extensions):
                        image_files.append(os.path.join(root, file))

            # 缓存图片文件列表，用于手动调整
            self.cached_image_files = image_files

            if not image_files:
                self.after(0, lambda: messagebox.showinfo("信息", "未找到图片文件"))
                self.update_progress(0, "就绪")
                return

            self.log(f"找到 {len(image_files)} 个图片文件")
            self.update_progress(10, f"正在处理 {len(image_files)} 个图片文件...")

            # 检测重复
            threshold = self.threshold_var.get()
            hash_mode = self.hash_mode_var.get()
            self.log(f"使用相似度阈值: {threshold:.2f}")
            self.log(f"使用检测模式: {hash_mode}")

            duplicates = find_duplicate_images(image_files, threshold, hash_mode)

            if not duplicates:
                self.after(0, lambda: messagebox.showinfo("信息", "未找到重复图片"))
                self.update_progress(100, "完成 - 未找到重复图片")
                self.log("未找到重复图片")
                return

            self.duplicate_groups = duplicates
            self.log(f"找到 {len(duplicates)} 组重复图片")

            # 更新UI
            def update_ui():
                for i, group in enumerate(duplicates):
                    self.group_listbox.insert(tk.END, f"组 {i+1}: {len(group)} 张图片")

                # 选择第一组
                if self.group_listbox.size() > 0:
                    self.group_listbox.selection_set(0)
                    self.on_group_select(None)

                # 启用手动调整按钮
                self.manual_adjust_button.config(state=tk.NORMAL)

                messagebox.showinfo("信息", f"找到 {len(duplicates)} 组重复图片")

            self.after(0, update_ui)
            self.update_progress(100, f"完成 - 找到 {len(duplicates)} 组重复图片")

        except Exception as e:
            self.log(f"检测重复图片时出错: {e}")
            self.update_progress(0, "错误")
            self.after(0, lambda: messagebox.showerror("错误", f"检测重复图片时出错: {e}"))

    def on_group_select(self, event):
        """当选择重复图片组时"""
        selection = self.group_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        if index < 0 or index >= len(self.duplicate_groups):
            return

        self.current_group_index = index
        self.display_image_group(self.duplicate_groups[index])

    def display_image_group(self, group):
        """显示图片组"""
        # 清除画布
        self.preview_canvas.delete("all")

        if not group:
            return

        # 计算布局
        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()

        # 确保画布有合理的大小
        if canvas_width < 50 or canvas_height < 50:
            canvas_width = 600
            canvas_height = 400

        # 计算每个缩略图的大小
        num_images = len(group)
        cols = min(3, num_images)  # 最多3列
        rows = (num_images + cols - 1) // cols  # 向上取整

        thumb_width = canvas_width // cols - 20
        thumb_height = canvas_height // rows - 40

        # 限制缩略图大小
        thumb_size = min(thumb_width, thumb_height, 200)

        # 显示图片
        self.image_refs = []  # 保持引用，防止垃圾回收

        for i, img_data in enumerate(group):
            try:
                # 计算位置
                col = i % cols
                row = i // cols

                x = col * (canvas_width // cols) + (canvas_width // cols) // 2
                y = row * (canvas_height // rows) + (canvas_height // rows) // 2

                # 加载并调整图片大小
                img = Image.open(img_data['path'])
                img.thumbnail((thumb_size, thumb_size), Image.LANCZOS)

                # 转换为PhotoImage
                photo = ImageTk.PhotoImage(img)
                self.image_refs.append(photo)  # 保持引用

                # 在画布上显示图片
                img_id = self.preview_canvas.create_image(x, y - 10, image=photo)

                # 添加文件名标签
                filename = os.path.basename(img_data['path'])
                if len(filename) > 20:
                    filename = filename[:17] + "..."

                self.preview_canvas.create_text(x, y + thumb_size // 2 + 10, text=filename, fill="black")

            except Exception as e:
                self.log(f"显示图片时出错: {e}")

    def generate_variations(self):
        """生成变体图片"""
        if not self.input_image:
            messagebox.showerror("错误", "请先选择输入图片")
            return

        if not self.output_folder:
            messagebox.showerror("错误", "请选择输出文件夹")
            return

        if not self.api_keys:
            messagebox.showerror("错误", "请先加载API密钥")
            return

        # 确保输出文件夹存在
        os.makedirs(self.output_folder, exist_ok=True)

        # 准备处理队列
        self.processing_queue = queue.Queue()
        self.stop_processing = False

        # 获取用户设置的参数
        variant_count = int(self.variant_count_var.get())

        # 将选中的图片添加到队列，生成多个变体
        for variant_idx in range(variant_count):
            self.processing_queue.put((self.input_image, variant_idx + 1))

        total_images = self.processing_queue.qsize()
        self.log(f"准备为图片 {os.path.basename(self.input_image)} 生成 {total_images} 张变体图片")

        # 启动处理线程
        threading.Thread(target=self.generate_variations_thread, args=(total_images,), daemon=True).start()

    def generate_variations_thread(self, total_images):
        """生成变体图片的线程"""
        try:
            self.log(f"开始生成变体图片，输出文件夹: {self.output_folder}")
            self.update_progress(0, "正在生成变体图片...")

            # 获取用户设置的参数
            creativity_level = self.creativity_var.get()
            strength = self.strength_var.get()
            google_ads_check = self.google_ads_check_var.get()

            processed = 0
            success = 0
            failed = 0

            while not self.processing_queue.empty() and not self.stop_processing:
                img_path, variant_idx = self.processing_queue.get()

                try:
                    # 生成随机提示词和风格（根据创新程度）
                    prompt = generate_random_prompt(creativity_level)
                    style = generate_random_style()

                    # 如果启用了Google Ads检测，先检查图片文案
                    if google_ads_check:
                        self.log(f"正在检测图片中的金融关键词: {os.path.basename(img_path)}")
                        compliance_result = check_google_ads_compliance(img_path)

                        if compliance_result['has_financial_keywords']:
                            self.log(f"检测到金融关键词: {', '.join(compliance_result['detected_keywords'])}")
                            # 修改提示词，避免生成包含金融关键词的内容
                            financial_avoidance_prompt = "avoid financial terms, investment language, money-related words, guarantee promises, and profit claims. Focus on general lifestyle, design, and aesthetic elements only."
                            prompt = f"{prompt}, {financial_avoidance_prompt}"
                            self.log("已添加金融关键词规避提示")
                        else:
                            self.log("未检测到金融关键词")

                    self.log(f"处理图片: {os.path.basename(img_path)} (变体 {variant_idx})")
                    self.log(f"使用提示词: {prompt}")
                    self.log(f"使用风格: {style}")

                    # 生成变体
                    image_data = self.kontext_api.generate_image(
                        img_path,
                        prompt=prompt,
                        style=style,
                        strength=strength,
                        creativity_level=creativity_level
                    )

                    if image_data:
                        # 保存生成的图片
                        filename = os.path.basename(img_path)
                        name, ext = os.path.splitext(filename)

                        # 使用变体索引和UUID确保文件名唯一
                        unique_id = str(uuid.uuid4())[:8]
                        output_path = os.path.join(self.output_folder, f"{name}_variant_v{variant_idx}_{unique_id}{ext}")

                        with open(output_path, "wb") as f:
                            f.write(image_data)

                        self.log(f"成功生成变体: {os.path.basename(output_path)}")
                        success += 1
                    else:
                        self.log(f"生成变体失败: {os.path.basename(img_path)} (变体 {variant_idx})")
                        failed += 1

                except Exception as e:
                    self.log(f"处理图片时出错 {os.path.basename(img_path)} (变体 {variant_idx}): {e}")
                    failed += 1

                processed += 1
                progress = int(processed / total_images * 100)
                self.update_progress(progress, f"已处理: {processed}/{total_images}")

            if self.stop_processing:
                self.update_progress(0, "已停止处理")
                self.log("用户停止了处理")
            else:
                self.update_progress(100, f"完成 - 成功: {success}, 失败: {failed}")
                self.log(f"变体生成完成 - 成功: {success}, 失败: {failed}")

                self.after(0, lambda: messagebox.showinfo("信息", f"变体生成完成\n成功: {success}\n失败: {failed}"))

        except Exception as e:
            self.log(f"生成变体图片时出错: {e}")
            self.update_progress(0, "错误")
            self.after(0, lambda: messagebox.showerror("错误", f"生成变体图片时出错: {e}"))

    def stop_processing_task(self):
        """停止处理任务"""
        self.stop_processing = True
        self.log("正在停止处理...")
        self.update_progress(0, "正在停止...")

        # 清空队列
        while not self.processing_queue.empty():
            try:
                self.processing_queue.get_nowait()
            except queue.Empty:
                break

    def manual_adjust_similarity(self):
        """手动调整相似度并重新检测"""
        if not hasattr(self, 'cached_image_files') or not self.cached_image_files:
            messagebox.showwarning("警告", "请先进行一次重复检测！")
            return

        # 创建调整窗口
        adjust_window = tk.Toplevel(self)
        adjust_window.title("手动调整相似度")
        adjust_window.geometry("400x300")
        adjust_window.transient(self)
        adjust_window.grab_set()

        # 当前设置显示
        current_frame = ttk.LabelFrame(adjust_window, text="当前设置")
        current_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(current_frame, text=f"当前相似度阈值: {self.threshold_var.get():.2f}").pack(pady=5)
        ttk.Label(current_frame, text=f"当前检测模式: {self.hash_mode_var.get()}").pack(pady=5)
        ttk.Label(current_frame, text=f"当前重复组数: {len(self.duplicate_groups) if hasattr(self, 'duplicate_groups') else 0}").pack(pady=5)

        # 调整控件
        adjust_frame = ttk.LabelFrame(adjust_window, text="调整参数")
        adjust_frame.pack(fill=tk.X, padx=10, pady=5)

        # 新的相似度阈值
        ttk.Label(adjust_frame, text="新的相似度阈值:").pack(pady=2)
        new_threshold_var = tk.DoubleVar(value=self.threshold_var.get())
        threshold_scale = ttk.Scale(adjust_frame, from_=0.1, to=1.0, variable=new_threshold_var, orient=tk.HORIZONTAL)
        threshold_scale.pack(fill=tk.X, padx=10, pady=2)
        threshold_label = ttk.Label(adjust_frame, text=f"{new_threshold_var.get():.2f}")
        threshold_label.pack(pady=2)

        def update_threshold_label(*args):
            threshold_label.config(text=f"{new_threshold_var.get():.2f}")
        new_threshold_var.trace('w', update_threshold_label)

        # 新的检测模式
        ttk.Label(adjust_frame, text="检测模式:").pack(pady=2)
        new_mode_var = tk.StringVar(value=self.hash_mode_var.get())
        mode_combo = ttk.Combobox(adjust_frame, textvariable=new_mode_var, values=["严格", "平衡", "宽松"], state="readonly")
        mode_combo.pack(fill=tk.X, padx=10, pady=2)

        # 预览结果
        preview_frame = ttk.LabelFrame(adjust_window, text="预览")
        preview_frame.pack(fill=tk.X, padx=10, pady=5)

        preview_label = ttk.Label(preview_frame, text="点击'预览'查看调整后的结果")
        preview_label.pack(pady=5)

        def preview_adjustment():
            """预览调整结果"""
            try:
                # 使用新参数检测重复
                new_duplicates = find_duplicate_images(
                    self.cached_image_files,
                    new_threshold_var.get(),
                    new_mode_var.get()
                )
                preview_label.config(text=f"预览结果: {len(new_duplicates)} 个重复组")
            except Exception as e:
                preview_label.config(text=f"预览失败: {str(e)}")

        def apply_adjustment():
            """应用调整"""
            try:
                # 更新参数
                self.threshold_var.set(new_threshold_var.get())
                self.hash_mode_var.set(new_mode_var.get())

                # 重新检测
                new_duplicates = find_duplicate_images(
                    self.cached_image_files,
                    new_threshold_var.get(),
                    new_mode_var.get()
                )

                # 更新结果
                self.duplicate_groups = new_duplicates

                # 更新UI
                self.group_listbox.delete(0, tk.END)
                self.preview_canvas.delete("all")

                if new_duplicates:
                    for i, group in enumerate(new_duplicates):
                        self.group_listbox.insert(tk.END, f"组 {i+1}: {len(group)} 张图片")

                    # 选择第一组
                    if self.group_listbox.size() > 0:
                        self.group_listbox.selection_set(0)
                        self.on_group_select(None)

                    self.log(f"手动调整完成 - 找到 {len(new_duplicates)} 组重复图片")
                    messagebox.showinfo("完成", f"调整完成！找到 {len(new_duplicates)} 组重复图片")
                else:
                    self.log("手动调整完成 - 未找到重复图片")
                    messagebox.showinfo("完成", "调整完成！未找到重复图片")

                adjust_window.destroy()

            except Exception as e:
                messagebox.showerror("错误", f"应用调整时出错: {str(e)}")

        # 按钮
        button_frame = ttk.Frame(adjust_window)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(button_frame, text="预览", command=preview_adjustment).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="应用", command=apply_adjustment).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=adjust_window.destroy).pack(side=tk.RIGHT, padx=5)

    def update_progress(self, value, text):
        """更新进度条和状态文本"""
        def update():
            self.progress_var.set(value)
            self.progress_label.config(text=text)

        if threading.current_thread() is threading.main_thread():
            update()
        else:
            self.after(0, update)

    def on_closing(self):
        """关闭窗口时的处理"""
        self.stop_processing = True
        self.destroy()

def main():
    """主函数"""
    app = ImageDeduplicationApp()
    app.mainloop()

if __name__ == "__main__":
    main()
