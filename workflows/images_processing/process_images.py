"""
主脚本
素材图--> 裁剪1240*2067px --> 修改名称SKU --> 调用ps脚本套图 --> 将图片保存到../file/image/images_jpg/
批量将图片转为webp格式保存至../file/image/images_webp/not_uploaded -->
"""
from workflows.common import constants
from workflows.utils.image_utils import move_files_to_folder
from workflows.images_processing.resize_images import resize_and_crop_image
from workflows.images_processing.resize_images import batch_convert_to_webp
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
        process_psd_and_images(
            material,
            constants.BACKGROUND_IMAGE_UNPROCESSED,
            constants.IMAGES_JPG_UNPROCESSED,
            channel
        )

        # 批量将图片转为webp
        batch_convert_to_webp(constants.IMAGES_JPG_UNPROCESSED,constants.IMAGES_WEBP_NOT_UPLOADED)

        # 批量将jpg图片移动到processed
        move_files_to_folder(constants.IMAGES_JPG_UNPROCESSED,constants.IMAGES_JPG_PROCESSED)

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
