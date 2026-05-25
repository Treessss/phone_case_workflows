import os
import shutil
import base64


def get_base64_encoded_image(image_path):
    """将本地图片转换为 Base64"""
    try:
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    except Exception as e:
        print(f"图片加载失败: {e}")
        return None


def extract_sku_from_filename(filename):
    """从文件名中提取 SKU（下划线前部分）"""
    return filename.split('_')[0]

def move_file_to_folder(file_path, output_folder):
    """
    Moves a file to another folder.

    :param file_path: The path to the file to be moved.
    :param output_folder: The destination folder where the file should be moved.
    :return: The path to the moved file.
    """
    # Ensure the output folder exists; if not, create it
    os.makedirs(output_folder, exist_ok=True)

    # Construct the full path for the destination file
    destination_path = os.path.join(str(output_folder), os.path.basename(str(file_path)))

    # Move the file to the destination folder
    shutil.move(file_path, destination_path)

    return destination_path

def move_files_to_folder(input_folder, output_folder):
    """
    将一个文件夹中的所有文件移动到另一个文件夹
    :param input_folder: 输入文件夹路径
    :param output_folder: 输出文件夹路径
    :return: None
    """

    # 确保输入文件夹存在
    if not os.path.exists(input_folder):
        print(f"输入文件夹 {input_folder} 不存在!")
        return

    # 确保输出文件夹存在，如果不存在则创建
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    # 遍历输入文件夹中的所有文件
    for filename in os.listdir(input_folder):
        input_path = os.path.join(input_folder, filename)

        # 只处理文件，忽略子文件夹
        if os.path.isfile(input_path):
            try:
                output_path = os.path.join(output_folder, filename)

                # 移动文件
                shutil.move(input_path, output_path)
                print(f"文件 {filename} 已成功移动到 {output_folder}")

            except Exception as e:
                print(f"移动文件 {filename} 时出错: {e}")
