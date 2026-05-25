#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片去重工具启动脚本
简化版启动器，自动检查依赖并启动GUI
"""

import sys
import os
import subprocess
import importlib.util

def check_and_install_dependencies():
    """检查并安装必要的依赖包"""
    required_packages = {
        'tkinter': 'tkinter',
        'PIL': 'Pillow',
        'pandas': 'pandas',
        'requests': 'requests',
        'imagehash': 'ImageHash',
        'cv2': 'opencv-python',
        'numpy': 'numpy'
    }

    missing_packages = []

    for package, pip_name in required_packages.items():
        try:
            if package == 'tkinter':
                import tkinter
            elif package == 'PIL':
                from PIL import Image
            elif package == 'cv2':
                import cv2
            else:
                importlib.import_module(package)
            print(f"✓ {package} 已安装")
        except ImportError:
            print(f"✗ {package} 未安装")
            missing_packages.append(pip_name)

    if missing_packages:
        print(f"\n需要安装以下包: {', '.join(missing_packages)}")
        response = input("是否自动安装？(y/n): ")
        if response.lower() == 'y':
            for package in missing_packages:
                print(f"正在安装 {package}...")
                try:
                    subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
                    print(f"✓ {package} 安装成功")
                except subprocess.CalledProcessError:
                    print(f"✗ {package} 安装失败")
                    return False
        else:
            print("请手动安装缺失的依赖包后再运行")
            return False

    return True

def main():
    """主函数"""
    print("图片去重工具 - Kontext AI增强版")
    print("=" * 40)

    # 检查依赖
    print("检查依赖包...")
    if not check_and_install_dependencies():
        print("依赖检查失败，程序退出")
        input("按回车键退出...")
        return

    print("\n依赖检查完成，启动GUI...")

    try:
        # 导入并启动主程序
        from image_deduplication_tool import main as start_gui
        start_gui()
    except ImportError as e:
        print(f"导入主程序失败: {e}")
        print("请确保 image_deduplication_tool.py 文件在同一目录下")
        input("按回车键退出...")
    except Exception as e:
        print(f"启动程序时发生错误: {e}")
        input("按回车键退出...")

if __name__ == "__main__":
    main()
