#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用脚本工具
包含各种数据处理和文件操作的实用函数
"""

import pandas as pd
import os
from collections import Counter
import re

from workflows.common import constants


def fix_duplicate_product_urls(csv_file_path: str, output_file_path: str = None) -> None:
    """
    修复CSV文件中重复的product_url，为重复的URL添加数字后缀使其唯一

    Args:
        csv_file_path (str): 输入CSV文件路径
        output_file_path (str): 输出CSV文件路径，如果为None则覆盖原文件
    """
    # 读取CSV文件
    try:
        df = pd.read_csv(csv_file_path)
        print(f"成功读取CSV文件: {csv_file_path}")
        print(f"总行数: {len(df)}")
    except Exception as e:
        print(f"读取CSV文件失败: {e}")
        return

    # 检查是否存在product_url列
    if 'product_url' not in df.columns:
        print("错误: CSV文件中没有找到'product_url'列")
        return

    # 统计重复的product_url
    url_counts = Counter(df['product_url'])
    duplicates = {url: count for url, count in url_counts.items() if count > 1}

    print(f"发现 {len(duplicates)} 个重复的product_url:")
    for url, count in duplicates.items():
        print(f"  - {url}: {count} 次")

    if not duplicates:
        print("没有发现重复的product_url，无需处理")
        return

    # 创建新的product_url列
    new_urls = []
    url_counters = {}

    for url in df['product_url']:
        if url in duplicates:
            # 如果是重复的URL，添加计数器
            if url not in url_counters:
                url_counters[url] = 0

            if url_counters[url] == 0:
                # 第一次出现，保持原样
                new_urls.append(url)
            else:
                # 后续出现，添加数字后缀
                new_url = f"{url}-{url_counters[url]}"
                new_urls.append(new_url)

            url_counters[url] += 1
        else:
            # 非重复URL，保持原样
            new_urls.append(url)

    # 更新DataFrame
    df['product_url'] = new_urls

    # 验证是否还有重复
    final_url_counts = Counter(df['product_url'])
    final_duplicates = {url: count for url, count in final_url_counts.items() if count > 1}

    if final_duplicates:
        print(f"警告: 处理后仍有重复的URL: {final_duplicates}")
    else:
        print("✅ 所有product_url现在都是唯一的")

    # 保存文件
    if output_file_path is None:
        output_file_path = csv_file_path

    try:
        df.to_csv(output_file_path, index=False)
        print(f"✅ 文件已保存到: {output_file_path}")
    except Exception as e:
        print(f"保存文件失败: {e}")


def analyze_csv_duplicates(csv_file_path: str, column_name: str = 'product_url') -> None:
    """
    分析CSV文件中指定列的重复情况

    Args:
        csv_file_path (str): CSV文件路径
        column_name (str): 要分析的列名
    """
    try:
        df = pd.read_csv(csv_file_path)
        print(f"文件: {csv_file_path}")
        print(f"总行数: {len(df)}")

        if column_name not in df.columns:
            print(f"错误: 列'{column_name}'不存在")
            print(f"可用列: {list(df.columns)}")
            return

        # 统计重复
        value_counts = Counter(df[column_name])
        duplicates = {value: count for value, count in value_counts.items() if count > 1}

        print(f"\n列'{column_name}'分析结果:")
        print(f"唯一值数量: {len(value_counts)}")
        print(f"重复值数量: {len(duplicates)}")

        if duplicates:
            print("\n重复的值:")
            for value, count in sorted(duplicates.items(), key=lambda x: x[1], reverse=True):
                print(f"  - {value}: {count} 次")
        else:
            print("✅ 没有重复值")

    except Exception as e:
        print(f"分析文件失败: {e}")

def general_product_name():
    # 配置文件路径
    csv_file_path = constants.PRODUCT_NAME

    print("=== CSV文件重复URL处理工具 ===")
    print("\n1. 分析重复情况...")
    analyze_csv_duplicates(csv_file_path, 'product_url')

    print("\n2. 修复重复的product_url...")
    # 创建备份文件名
    backup_file = csv_file_path.replace('.csv', '_backup.csv')

    # 先创建备份
    try:
        import shutil
        shutil.copy2(csv_file_path, backup_file)
        print(f"✅ 已创建备份文件: {backup_file}")
    except Exception as e:
        print(f"创建备份失败: {e}")

    # 修复重复URL
    fix_duplicate_product_urls(csv_file_path)

    print("\n3. 验证修复结果...")
    analyze_csv_duplicates(csv_file_path, 'product_url')

    print("\n处理完成！")


if __name__ == "__main__":
    general_product_name()
