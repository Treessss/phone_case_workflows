"""
主脚本
素材图--> 裁剪1240*2067px --> 修改名称SKU --> 使用PhotoshopAPI+Pillow套图 --> 保存JPG文件
批量将图片转为webp格式保存至../file/image/images_webp/not_uploaded -->
"""
from pathlib import Path

from workflows.common import constants
from workflows.utils.image_utils import move_file_to_folder
from workflows.images_processing.resize_images import resize_and_crop_image
from workflows.images_processing.resize_images import convert_files_to_webp
from workflows.images_processing.rename_images import rename_images
from workflows.images_processing.process_images_in_psd import process_psd_and_images


def batch_process_image(channel,material=constants.PLASTIC_PSD_FILE):
    """
    批量处理照片
    :return:
    """

    if channel == "shopify":

        # 批量修改图片尺寸为1240*2067px
        resize_and_crop_image(
            constants.BACKGROUND_IMAGE_UNPROCESSED,
            constants.BACKGROUND_IMAGE_UNPROCESSED
        )
        print("图片尺寸修改完毕")

        # 批量修改图片名称为SKU
        rename_images(constants.BACKGROUND_IMAGE_UNPROCESSED)

        # 批量套图
        generated_files = process_psd_and_images(
            material,
            constants.BACKGROUND_IMAGE_UNPROCESSED,
            constants.IMAGES_JPG_UNPROCESSED,
            channel
        )

        mockup_output_folder = Path(constants.IMAGES_JPG_UNPROCESSED).resolve()
        mockup_files = [
            generated_file for generated_file in generated_files
            if Path(generated_file).resolve().parent == mockup_output_folder
        ]

        # 将本轮新生成的主套图转为webp，避免处理历史残留图片
        convert_files_to_webp(mockup_files, constants.IMAGES_WEBP_NOT_UPLOADED)

        # 将本轮新生成的jpg图片移动到processed
        for generated_file in mockup_files:
            move_file_to_folder(generated_file, constants.IMAGES_JPG_PROCESSED)

    elif channel == "xhs":
        resize_and_crop_image(
            constants.XHS_BACKGROUND_IMAGE_UNPROCESSED,
            constants.XHS_BACKGROUND_IMAGE_UNPROCESSED
        )
        print("图片尺寸修改完毕")

        # 批量修改图片名称为SKU
        rename_images(constants.XHS_BACKGROUND_IMAGE_UNPROCESSED)

        # 批量套图
        process_psd_and_images(
            constants.XHS_PSD_FILE,
            constants.XHS_BACKGROUND_IMAGE_UNPROCESSED,
            constants.XHS_IMAGES_JPG_UNPROCESSED,
            channel
        )
