from workflows.images_processing.process_images import batch_process_image
from workflows.images_processing.resize_images import batch_convert_to_webp
from workflows.seo_content_generation.openai_generation import process_images_in_folder
from workflows.shopify_api.csv_to_shopify import make_import_template, make_import_template_casioz
from workflows.shopify_api.upload_file import upload_file, upload_file_concurrent
from workflows.common import constants
from workflows.images_processing.rename_images import rename_images
from workflows.script.general import general_product_name




def main():

    # 处理照片
    # batch_process_image("shopify",constants.SILVER_PSD_FILE)
    batch_process_image("shopify")
    # # batch_convert_to_webp(constants.IMAGES_JPG_UNPROCESSED, constants.IMAGES_WEBP_NOT_UPLOADED)
    #
    # # rename_images(constants.BACKGROUND_IMAGE_UNPROCESSED)
    # #
    # # 生成product_name文件
    # process_images_in_folder("shopify",constants.SILVER)
    process_images_in_folder("shopify")
    # # # # # # # # #
    # # # # # 将图片上传至shopify（并发上传）
    try:
        # 使用并发上传，最大并发数为5（可根据API限制调整）
        upload_file_concurrent(max_workers=5)
    except Exception as e:
        print(f"并发上传失败，错误信息: {e}")
        print("尝试使用串行上传作为备选方案...")
        try:
            upload_file()
        except Exception as e2:
            print(f"串行上传也失败，错误信息: {e2}")
            print("请检查网络连接和API配置")
    # # #
    general_product_name()
    # # # #
    # # # # #
    # # # # # # 生成导入模版
    make_import_template()
    # make_import_template(constants.SILVER)
    # make_import_template_casioz()

    # 生成评论模版






if __name__ == '__main__':

    # 处理照片
    main()
