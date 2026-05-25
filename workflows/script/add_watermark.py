#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量图片水印添加工具
支持为文件夹中的所有图片添加半透明水印
"""

import os
import sys
from PIL import Image, ImageDraw, ImageFont
import argparse
from pathlib import Path

def add_watermark(image_path, watermark_text, output_path=None, opacity=0.8, position='bottom-right', font_size=36, effect_3d=True, tile_mode=False, tile_spacing=100):
    """
    为单张图片添加3D立体凸起效果水印

    Args:
        image_path (str): 原图片路径
        watermark_text (str): 水印文字
        output_path (str): 输出路径，如果为None则覆盖原图
        opacity (float): 水印透明度 (0.0-1.0)
        position (str): 水印位置 ('top-left', 'top-right', 'bottom-left', 'bottom-right', 'center')，平铺模式下此参数无效
        font_size (int): 字体大小
        effect_3d (bool): 是否启用3D立体效果
        tile_mode (bool): 是否启用平铺模式
        tile_spacing (int): 平铺间距（像素）

    Returns:
        bool: 是否成功添加水印
    """
    try:
        # 打开原图
        with Image.open(image_path) as img:
            # 转换为RGBA模式以支持透明度
            if img.mode != 'RGBA':
                img = img.convert('RGBA')

            # 创建透明图层用于绘制水印
            watermark_layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(watermark_layer)

            # 尝试加载字体（优先支持中文）
            try:
                # macOS系统字体路径（优先中文字体）
                font_paths = [
                    # 中文字体
                    '/System/Library/Fonts/PingFang.ttc',  # 苹方字体
                    '/System/Library/Fonts/STHeiti Light.ttc',  # 华文黑体
                    '/System/Library/Fonts/STHeiti Medium.ttc',
                    '/System/Library/Fonts/Hiragino Sans GB.ttc',  # 冬青黑体
                    '/Library/Fonts/Microsoft YaHei.ttf',  # 微软雅黑
                    '/Library/Fonts/SimHei.ttf',  # 黑体
                    '/Library/Fonts/SimSun.ttf',  # 宋体
                    # 英文字体（备选）
                    '/System/Library/Fonts/Arial.ttf',
                    '/System/Library/Fonts/Helvetica.ttc',
                    '/Library/Fonts/Arial.ttf'
                ]
                font = None
                for font_path in font_paths:
                    if os.path.exists(font_path):
                        try:
                            font = ImageFont.truetype(font_path, font_size)
                            # 测试字体是否支持中文
                            test_draw = ImageDraw.Draw(Image.new('RGBA', (100, 100)))
                            test_draw.textbbox((0, 0), '测试中文', font=font)
                            break
                        except:
                            continue

                if font is None:
                    font = ImageFont.load_default()
            except:
                font = ImageFont.load_default()

            # 获取文字尺寸
            bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            # 计算透明度值 (0-255)
            alpha = int(255 * opacity)

            def draw_single_watermark(x, y):
                """绘制单个水印"""
                if effect_3d:
                    # 3D立体效果实现
                    shadow_offset = max(2, font_size // 18)  # 阴影偏移量

                    # 1. 绘制深色阴影（右下方）
                    shadow_alpha = int(alpha * 0.6)
                    draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                             font=font, fill=(0, 0, 0, shadow_alpha))

                    # 2. 绘制中间阴影（增加深度）
                    mid_shadow_alpha = int(alpha * 0.4)
                    draw.text((x + shadow_offset//2, y + shadow_offset//2), watermark_text,
                             font=font, fill=(50, 50, 50, mid_shadow_alpha))

                    # 3. 绘制主体文字（白色/浅色）
                    draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, alpha))

                    # 4. 绘制高光（左上方，营造凸起效果）
                    highlight_offset = max(1, shadow_offset // 2)
                    highlight_alpha = int(alpha * 0.8)
                    draw.text((x - highlight_offset, y - highlight_offset), watermark_text,
                             font=font, fill=(255, 255, 255, highlight_alpha))
                else:
                    # 普通平面水印
                    draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, alpha))

            if tile_mode:
                # 平铺模式：在整个图片上重复绘制水印
                # 计算平铺的行列数
                cols = (img.width // (text_width + tile_spacing)) + 2
                rows = (img.height // (text_height + tile_spacing)) + 2

                # 计算起始偏移，让水印居中分布
                start_x = -text_width // 2
                start_y = -text_height // 2

                for row in range(rows):
                    for col in range(cols):
                        x = start_x + col * (text_width + tile_spacing)
                        y = start_y + row * (text_height + tile_spacing)

                        # 添加交错效果，让奇数行偏移一半间距
                        if row % 2 == 1:
                            x += (text_width + tile_spacing) // 2

                        # 只绘制在图片范围内的水印
                        if x + text_width > 0 and x < img.width and y + text_height > 0 and y < img.height:
                            draw_single_watermark(x, y)
            else:
                # 单个水印模式
                margin = 20
                if position == 'top-left':
                    x, y = margin, margin
                elif position == 'top-right':
                    x, y = img.width - text_width - margin, margin
                elif position == 'bottom-left':
                    x, y = margin, img.height - text_height - margin
                elif position == 'bottom-right':
                    x, y = img.width - text_width - margin, img.height - text_height - margin
                elif position == 'center':
                    x, y = (img.width - text_width) // 2, (img.height - text_height) // 2
                else:
                    x, y = img.width - text_width - margin, img.height - text_height - margin

                draw_single_watermark(x, y)

            # 合并图层
            watermarked = Image.alpha_composite(img, watermark_layer)

            # 如果原图不是RGBA模式，转换回原模式
            if Image.open(image_path).mode != 'RGBA':
                watermarked = watermarked.convert('RGB')

            # 保存图片
            if output_path is None:
                output_path = image_path

            watermarked.save(output_path, quality=95)
            return True

    except Exception as e:
        print(f"处理图片 {image_path} 时出错: {str(e)}")
        return False

def batch_add_watermark(input_folder, watermark_text, output_folder=None, opacity=0.8, position='bottom-right', font_size=36, effect_3d=True, tile_mode=False, tile_spacing=100):
    """
    批量为文件夹中的图片添加3D立体水印

    Args:
        input_folder (str): 输入文件夹路径
        watermark_text (str): 水印文字
        output_folder (str): 输出文件夹路径，如果为None则覆盖原图
        opacity (float): 水印透明度
        position (str): 水印位置，平铺模式下此参数无效
        font_size (int): 字体大小
        effect_3d (bool): 是否启用3D立体效果
        tile_mode (bool): 是否启用平铺模式
        tile_spacing (int): 平铺间距（像素）

    Returns:
        tuple: (成功数量, 总数量)
    """
    if not os.path.exists(input_folder):
        print(f"错误：输入文件夹不存在 - {input_folder}")
        return 0, 0

    # 支持的图片格式
    supported_formats = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}

    # 获取所有图片文件
    image_files = []
    for file in os.listdir(input_folder):
        if Path(file).suffix.lower() in supported_formats:
            image_files.append(file)

    if not image_files:
        print(f"在文件夹 {input_folder} 中没有找到支持的图片文件")
        return 0, 0

    # 创建输出文件夹
    if output_folder and not os.path.exists(output_folder):
        os.makedirs(output_folder, exist_ok=True)

    success_count = 0
    total_count = len(image_files)

    print(f"开始处理 {total_count} 张图片...")

    for i, filename in enumerate(image_files, 1):
        input_path = os.path.join(input_folder, filename)

        if output_folder:
            output_path = os.path.join(output_folder, filename)
        else:
            output_path = None  # 覆盖原图

        print(f"[{i}/{total_count}] 处理: {filename}")

        if add_watermark(input_path, watermark_text, output_path, opacity, position, font_size, effect_3d, tile_mode, tile_spacing):
            success_count += 1
            print(f"  ✅ 成功")
        else:
            print(f"  ❌ 失败")

    return success_count, total_count

def main():
    """
    主函数：命令行交互
    """
    parser = argparse.ArgumentParser(description='批量图片水印添加工具')
    parser.add_argument('input_folder', help='输入图片文件夹路径')
    parser.add_argument('watermark_text', help='水印文字')
    parser.add_argument('-o', '--output', help='输出文件夹路径（可选，不指定则覆盖原图）')
    parser.add_argument('--opacity', type=float, default=0.8, help='水印透明度 (0.0-1.0，默认0.8)')
    parser.add_argument('--position', choices=['top-left', 'top-right', 'bottom-left', 'bottom-right', 'center'],
                       default='bottom-right', help='水印位置（默认右下角）')
    parser.add_argument('--font-size', type=int, default=36, help='字体大小（默认36）')
    parser.add_argument('--no-3d', action='store_true', help='禁用3D立体效果（默认启用）')
    parser.add_argument('--tile', action='store_true', help='启用平铺模式（默认禁用）')
    parser.add_argument('--tile-spacing', type=int, default=100, help='平铺间距（像素，默认100）')

    # 如果没有命令行参数，使用交互模式
    if len(sys.argv) == 1:
        print("=== 批量图片水印添加工具 ===")

        # 获取输入文件夹
        input_folder = input("请输入图片文件夹路径: ").strip()
        if not input_folder:
            print("错误：必须指定输入文件夹")
            return

        # 获取水印文字
        watermark_text = input("请输入水印文字: ").strip()
        if not watermark_text:
            print("错误：必须指定水印文字")
            return

        # 获取输出文件夹（可选）
        output_folder = input("请输入输出文件夹路径（留空则覆盖原图）: ").strip()
        if not output_folder:
            output_folder = None

        # 获取透明度
        try:
            opacity_input = input("请输入水印透明度 (0.0-1.0，默认0.8): ").strip()
            opacity = float(opacity_input) if opacity_input else 0.8
            if not 0.0 <= opacity <= 1.0:
                print("透明度超出范围，使用默认值0.8")
                opacity = 0.8
        except ValueError:
            print("透明度格式错误，使用默认值0.8")
            opacity = 0.8

        # 获取位置
        print("水印位置选项:")
        print("1. 左上角 (top-left)")
        print("2. 右上角 (top-right)")
        print("3. 左下角 (bottom-left)")
        print("4. 右下角 (bottom-right) [默认]")
        print("5. 居中 (center)")

        position_map = {
            '1': 'top-left',
            '2': 'top-right',
            '3': 'bottom-left',
            '4': 'bottom-right',
            '5': 'center'
        }

        position_choice = input("请选择水印位置 (1-5，默认4): ").strip()
        position = position_map.get(position_choice, 'bottom-right')

        # 获取字体大小
        try:
            font_size_input = input("请输入字体大小（默认36）: ").strip()
            font_size = int(font_size_input) if font_size_input else 36
            if font_size <= 0:
                print("字体大小无效，使用默认值36")
                font_size = 36
        except ValueError:
            print("字体大小格式错误，使用默认值36")
            font_size = 36

        # 获取3D效果选项
        effect_3d_input = input("是否启用3D立体凸起效果？(Y/n，默认Y): ").strip().lower()
        effect_3d = effect_3d_input != 'n'

        # 获取平铺模式选项
        tile_mode_input = input("是否启用平铺模式？(y/N，默认N): ").strip().lower()
        tile_mode = tile_mode_input == 'y'

        # 获取平铺间距（仅在平铺模式下询问）
        tile_spacing = 100
        if tile_mode:
            try:
                tile_spacing_input = input("请输入平铺间距（像素，默认100）: ").strip()
                tile_spacing = int(tile_spacing_input) if tile_spacing_input else 100
                if tile_spacing <= 0:
                    print("平铺间距无效，使用默认值100")
                    tile_spacing = 100
            except ValueError:
                print("平铺间距格式错误，使用默认值100")
                tile_spacing = 100

        # 执行批量处理
        success_count, total_count = batch_add_watermark(
            input_folder, watermark_text, output_folder, opacity, position, font_size, effect_3d, tile_mode, tile_spacing
        )

        print(f"\n处理完成！成功: {success_count}/{total_count}")

    else:
        # 命令行模式
        args = parser.parse_args()
        effect_3d = not args.no_3d  # 默认启用3D效果，除非指定--no-3d
        tile_mode = args.tile  # 平铺模式
        tile_spacing = args.tile_spacing  # 平铺间距

        success_count, total_count = batch_add_watermark(
            args.input_folder, args.watermark_text, args.output,
            args.opacity, args.position, args.font_size, effect_3d, tile_mode, tile_spacing
        )

        print(f"\n处理完成！成功: {success_count}/{total_count}")

if __name__ == "__main__":
    main()
