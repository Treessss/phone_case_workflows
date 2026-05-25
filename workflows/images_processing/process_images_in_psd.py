import os
import subprocess
import shlex

from  workflows.common import constants

# 使用 subprocess 调用 Photoshop 来运行 JSX 脚本
def run_jsx_script(psd_file, image_file, output_file, psd_name,jsx_script):
    """
    使用 subprocess 调用 Photoshop 来运行 JSX 脚本
    :param psd_file:  psd文件目录
    :param image_file:
    :param output_file:
    :param psd_name:
    :param jsx_script:
    :return:
    """
    # 确保路径包含空格或特殊字符时能正确处理
    psd_file_quoted = shlex.quote(os.path.abspath(psd_file))  # 使用绝对路径
    image_file_quoted = shlex.quote(os.path.abspath(image_file))
    output_file_quoted = shlex.quote(os.path.abspath(output_file))
    psd_name_quoted = shlex.quote(psd_name)
    jsx_script_quoted = shlex.quote(jsx_script)

    # AppleScript 调用 Photoshop 的命令
    command = f'osascript -e \'tell application "Adobe Photoshop 2025" to do javascript file "{jsx_script_quoted}" with arguments {{"{psd_file_quoted}", "{image_file_quoted}", "{output_file_quoted}", "{psd_name_quoted}"}}\''

    # 打印命令以调试
    # print(f"Running command: {command}")

    # 执行命令
    subprocess.run(command, check=True,shell=True)


def process_psd_and_images(psd_folder,back_picture_folder,output_folder,channel):
    """
    遍历 PSD 文件夹和图片文件夹，替换智能对象并保存文件
    :param channel:
    :param psd_folder:  PSD文件所在文件夹
    :param back_picture_folder:  未处理背景素材所在文件夹
    :param output_folder:  套图完成保存图片文件夹
    :return:
    """

    material = os.path.basename(psd_folder)


    for psd_filename in os.listdir(psd_folder):
        if psd_filename.lower().endswith(".psd"):
            psd_path = os.path.join(psd_folder, psd_filename)

            for image_filename in os.listdir(back_picture_folder):
                if image_filename.lower().endswith(('png', 'jpg', 'jpeg')):
                    image_path = os.path.join(back_picture_folder, image_filename)

                    # 如果 psd 文件名是 "1"，则保存至指定文件夹

                    run_jsx_script(psd_path, image_path, output_folder, psd_filename,constants.JSX_SCRIPT)
                    print(f"文件保存路径为{output_folder}")
                    if psd_filename == f"{material}_1.psd":
                        if channel == "shopify":
                            run_jsx_script(psd_path, image_path, constants.SHOPIFY_IMAGES_WAITING_FOR_SEO, psd_filename,constants.JSX_SCRIPT)
                        elif channel == "xhs":
                            run_jsx_script(psd_path, image_path, constants.XHS_IMAGES_WAITING_FOR_SEO, psd_filename,constants.JSX_SCRIPT)
