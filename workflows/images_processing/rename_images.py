import os
import random
import re

from workflows.common import constants


def generate_random_sku(length=12):
    """生成一个由数字组成的 SKU，默认长度为12"""
    sku = ''.join(random.choices('123456789', k=length))
    return sku


def is_sku_exists(folder_path, sku):
    """检查给定的 SKU 是否已经存在于文件夹中"""
    for filename in os.listdir(folder_path):
        if filename.startswith(sku):
            return True
    return False


def rename_images(folder_path):
    """遍历文件夹中的所有图片并重命名为随机 SKU，确保没有重复"""
    for filename in os.listdir(folder_path):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):

            # 如果图片名称已经是12位SKU数字，则不需要修改图片名称
            if re.match(r'^\d{12}$', os.path.splitext(filename)[0]):
                continue

            image_path = os.path.join(folder_path, filename)

            # 生成一个随机 SKU
            while True:
                random_sku = generate_random_sku()

                # 检查是否有重复 SKU
                if (
                        not is_sku_exists(constants.BACKGROUND_IMAGE_PROCESSED, random_sku)
                        and not is_sku_exists(constants.BACKGROUND_IMAGE_UNPROCESSED, random_sku)
                ):
                    break

            # 获取图片的扩展名
            file_extension = os.path.splitext(filename)[1]

            # 创建新的文件名（随机 SKU + 扩展名）
            new_filename = f"{random_sku}{file_extension}"
            new_image_path = os.path.join(folder_path, new_filename)

            # 重命名图片文件
            os.rename(image_path, new_image_path)
            print(f"图片 {filename} 已重命名为 {new_filename}")
