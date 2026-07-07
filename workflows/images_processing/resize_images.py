import os
from PIL import Image

def resize_and_crop_image(input_folder, output_folder, target_size=(1240, 2067)):
    """
    调整图片大小至指定尺寸，保持原始宽高比，并进行必要的裁剪以填充目标尺寸。

    参数：
    input_folder (str): 原始图片所在的文件夹路径。
    output_folder (str): 调整大小并裁剪后的图片存放的文件夹路径。
    target_size (tuple): 目标尺寸，默认为 (1240, 2067)。
    """
    os.makedirs(output_folder, exist_ok=True)

    for filename in os.listdir(input_folder):
        if filename.lower().endswith(('png', 'jpg', 'jpeg', 'webp')):
            img_path = os.path.join(input_folder, filename)
            with Image.open(img_path) as img:
                # 计算原始宽高比和目标宽高比
                original_ratio = img.width / img.height
                target_ratio = target_size[0] / target_size[1]

                if original_ratio > target_ratio:
                    # 原图更宽，调整宽度以匹配目标高度，然后裁剪宽度
                    new_height = target_size[1]
                    new_width = int(new_height * original_ratio)
                else:
                    # 原图更高，调整高度以匹配目标宽度，然后裁剪高度
                    new_width = target_size[0]
                    new_height = int(new_width / original_ratio)

                # 调整图像大小
                img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                # 计算裁剪区域
                left = (new_width - target_size[0]) / 2
                top = (new_height - target_size[1]) / 2
                right = (new_width + target_size[0]) / 2
                bottom = (new_height + target_size[1]) / 2

                # 裁剪图像
                img_cropped = img_resized.crop((left, top, right, bottom))

                # 保存处理后的图像
                output_path = os.path.join(output_folder, filename)
                img_cropped.save(output_path)
                print(f"Processed {filename} and saved to {output_path}")


def batch_convert_to_webp(input_folder, output_folder):
    """
    批量将图片转为webp
    :param input_folder: 输入文件夹路径，包含需要转换的图片
    :param output_folder: 输出文件夹路径，保存转换后的webp图片
    :return: None
    """

    # 确保输出文件夹存在
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    # 遍历输入文件夹中的所有文件
    for filename in os.listdir(input_folder):
        # 获取文件路径
        input_path = os.path.join(input_folder, filename)

        # 检查文件是否为图片文件
        if os.path.isfile(input_path) and filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            try:
                # 打开图片
                img = Image.open(input_path)

                # 获取文件名并设置输出路径
                output_path = os.path.join(output_folder, f"{os.path.splitext(filename)[0]}.webp")

                # 保存为webp格式
                img.save(output_path, 'WEBP')
                print(f"成功转换: {filename} 到 {output_path}")

            except Exception as e:
                print(f"转换 {filename} 时出错: {e}")


def convert_files_to_webp(input_paths, output_folder):
    """
    将指定图片文件转为 webp，避免处理输出目录中的历史残留文件。
    """
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    converted_files = []
    for input_path in input_paths:
        filename = os.path.basename(str(input_path))
        if not os.path.isfile(input_path) or not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            continue

        try:
            with Image.open(input_path) as img:
                output_path = os.path.join(output_folder, f"{os.path.splitext(filename)[0]}.webp")
                img.save(output_path, 'WEBP')
                converted_files.append(output_path)
                print(f"成功转换: {filename} 到 {output_path}")
        except Exception as e:
            print(f"转换 {filename} 时出错: {e}")

    return converted_files
