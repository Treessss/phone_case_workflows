import os
from pathlib import Path

from workflows.config import setting


# 图片路径
PREFIX_PATH = os.getenv(
    "PHONE_CASE_WORKFLOWS_PATH",
    str(Path(__file__).resolve().parents[1]),
)
PLASTIC_PSD_FILE = f"{PREFIX_PATH}/file/psd/caseease/plastic"
SILVER_PSD_FILE = f"{PREFIX_PATH}/file/psd/caseease/silver"
XHS_PSD_FILE = f"{PREFIX_PATH}/file/psd/xhs"
PRODUCT_FILE = f"{PREFIX_PATH}/file/product"
FILE_PATH = f"{PREFIX_PATH}/file"
PRODUCT_TEMPLATE = f"{PREFIX_PATH}/file/product/product_template.csv"
PRODUCT_NAME = f"{PREFIX_PATH}/file/product/product_name.csv"
CASIOZ_PRODUCT_NAME = f"{PREFIX_PATH}/file/product/casioz_product_name.csv"
XHS_PRODUCT_NAME = f"{PREFIX_PATH}/file/product/xhs_product_name.csv"

# 材质
SILVER = "silver"
PLASTIC = "plastic"

product_name = "Holographic Chrome Phone Case - Rainbow Mirror Finish & Metallic "
html_code = f"<h3 style=\"text-align:center;\">About the Minimalist Green Onion Phone Case</h3><blockquote><p>Celebrate the beauty of nature with the Minimalist Green Onion Phone Case. Featuring a detailed illustration of fresh green onions, this unique design brings a touch of freshness and simplicity to your everyday life.</p><p>The white background enhances the vibrant green and white tones of the onion, creating a visually appealing and modern aesthetic. Made with durable and lightweight materials, this phone case offers excellent protection while showcasing your unique taste.</p><p>Perfect for those who appreciate natural beauty, minimalistic design, and a healthy lifestyle. Carry a piece of nature wherever you go!</p></blockquote>"
SILVER_AI_PROMPT = f"请根据提供的产品图片生成SEO优化后的产品信息，目标区域是美国，输出以json格式输出，URL不能有重复的，要输出product_name,product_description,product_url,product_meta_title,product_meta_description ,product_description按照这样的格式输出{html_code},只是格式要按照这个代码格式,内容要根据图片进行编写,product_name参考这样输出{product_name},product_name要有关键词Holographic Chrome，url只需要生成最后的后缀，不需要斜杠，产品标题要有关键词优化。，产品描述要有制作工艺 Craftsmanship: Made with Electrosilvering Technology for a durable chrome-like surface.  Design: Prismatic color-shifting effect with scratch-resistant metallic edges.  "
PLASTIC_AI_PROMPT = f"请根据提供的产品图片生成SEO优化后的产品信息，目标区域是美国，输出以json格式输出，URL不能有重复的，要输出product_name,product_description,product_url,product_meta_title,product_meta_description ,product_description按照这样的格式输出{html_code},只是格式要按照这个代码格式,内容要根据图片进行编写，url只需要生成最后的后缀，不需要斜杠，产品标题要有关键词优化"
CASIOZ_AI_PROMPT = (
    f"请根据提供的产品图片生成SEO优化后的产品信息，产品都是labubu的娃衣，目标区域是美国，输出以json格式输出，并且是英文，URL"
    f"不能有重复的，要输出product_name,"
    f"product_description,product_url,product_meta_title,product_meta_description ,product_description按照这样的格式输出{html_code},只是格式要按照这个代码格式,内容要根据图片进行编写，url只需要生成最后的后缀，不需要斜杠，产品标题要有关键词优化")

BACKGROUND_IMAGE_UNPROCESSED = f"{PREFIX_PATH}/file/image/background_material_picture/unprocessed"
BACKGROUND_IMAGE_PROCESSED = f"{PREFIX_PATH}/file/image/background_material_picture/processed"
XHS_BACKGROUND_IMAGE_UNPROCESSED = f"{PREFIX_PATH}/file/image/background_material_picture/xhs_unprocessed"
XHS_BACKGROUND_IMAGE_PROCESSED = f"{PREFIX_PATH}/file/image/background_material_picture/xhs_processed"

IMAGES_JPG_UNPROCESSED = f"{PREFIX_PATH}/file/image/images_jpg/unprocessed"
IMAGES_JPG_PROCESSED = f"{PREFIX_PATH}/file/image/images_jpg/processed"
XHS_IMAGES_JPG_UNPROCESSED = f"{PREFIX_PATH}/file/image/images_jpg/xhs_unprocessed"
XHS_IMAGES_JPG_PROCESSED = f"{PREFIX_PATH}/file/image/images_jpg/xhs_processed"

IMAGES_WEBP_NOT_UPLOADED = f"{PREFIX_PATH}/file/image/images_webp/not_uploaded"
IMAGES_WEBP_UPLOAD = f"{PREFIX_PATH}/file/image/images_webp/uploaded"

SHOPIFY_IMAGES_WAITING_FOR_SEO = f"{PREFIX_PATH}/file/image/images_waiting_for_seo/shopify"
XHS_IMAGES_WAITING_FOR_SEO = f"{PREFIX_PATH}/file/image/images_waiting_for_seo/xhs"

PHOTOSHOPAPI_SMART_OBJECT_LAYER = os.getenv("PHOTOSHOPAPI_SMART_OBJECT_LAYER", "插画#")
PHOTOSHOPAPI_OUTPUT_FORMAT = os.getenv("PHOTOSHOPAPI_OUTPUT_FORMAT", "jpg")
PHOTOSHOPAPI_JPEG_QUALITY = int(os.getenv("PHOTOSHOPAPI_JPEG_QUALITY", "95"))

# shopify
SHOP_URL = setting.SHOPIFY_SHOP_URL
ACCESS_TOKEN = setting.SHOPIFY_ACCESS_TOKEN
IMAGE_URL_PREFIX = setting.SHOPIFY_IMAGE_URL_PREFIX.rstrip("/") + "/" if setting.SHOPIFY_IMAGE_URL_PREFIX else ""


# 适用手机型号
SUPPORT_PHONE_MODELS = [
    "iPhone 16 Pro Max", "iPhone 16 pro", "iPhone 16 plus", "iPhone 16",
    "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
    "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14 Plus", "iPhone 14",
    "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13", "iPhone 13 mini",
    "iPhone 12 Pro Max", "iPhone 12 Pro", "iPhone 12", "iPhone 12 mini",
    "iPhone 11 Pro Max", "iPhone 11 Pro", "iPhone 11"
]

COLOR_SUPPORT_PHONE_MODELS = {
    "plastic": {
        "Matte Dual-Layer Shockproof": [
            "iPhone 17 Pro Max", "iPhone 17 pro", "iPhone 17 air", "iPhone 17",
            "iPhone 16 Pro Max", "iPhone 16 pro", "iPhone 16 plus", "iPhone 16",
            "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
            "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14 Plus", "iPhone 14",
            "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13",
            "iPhone 12 Pro Max", "iPhone 12",
            "iPhone 11 Pro Max", "iPhone 11 Pro", "iPhone 11"
        ],
        "Glossy Dual-Layer Shockproof": [
            "iPhone 17 Pro Max", "iPhone 17 pro", "iPhone 17 air", "iPhone 17",
            "iPhone 16 Pro Max", "iPhone 16 pro", "iPhone 16 plus", "iPhone 16e", "iPhone 16",
            "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
            "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14 Plus", "iPhone 14",
            "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13", "iPhone 13 mini",
            "iPhone 12 Pro Max", "iPhone 12",
            "iPhone 11 Pro Max", "iPhone 11 Pro", "iPhone 11"
        ],
        "Glossy MagSafe Shockproof": [
            "iPhone 17 Pro Max", "iPhone 17 pro", "iPhone 17 air", "iPhone 17",
            "iPhone 16 Pro Max", "iPhone 16 pro", "iPhone 16 plus", "iPhone 16e", "iPhone 16",
            "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
            "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14",
            "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13",
            "iPhone 12 Pro Max", "iPhone 12 Pro", "iPhone 12",
            "iPhone 11"
        ],
        "Matte MagSafe Shockproof": [
            "iPhone 17 Pro Max", "iPhone 17 pro", "iPhone 17 air", "iPhone 17",
            "iPhone 16 Pro Max", "iPhone 16 pro", "iPhone 16 plus", "iPhone 16",
            "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
            "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14",
            "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13",
            "iPhone 12 Pro Max", "iPhone 12 Pro", "iPhone 12",
            "iPhone 11"
        ]
    },
    "silver": {
        "Holographic Chrome": [
            "iPhone 17 Pro Max", "iPhone 17 pro", "iPhone 17",
            "iPhone 16 Pro Max", "iPhone 16 pro", "iPhone 16 plus", "iPhone 16", "iPhone 16e",
            "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
            "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14",
            "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13"
        ],
        "Holographic Chrome - Magsafe": [
            "iPhone 17 Pro Max", "iPhone 17 pro", "iPhone 17",
            "iPhone 16 Pro Max", "iPhone 16 pro", "iPhone 16 plus", "iPhone 16", "iPhone 16e",
            "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
            "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14",
            "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13"
        ]
    }
}

# 颜色与价格映射
COLOR_PRICES = {
    "Matte Dual-Layer Shockproof": 27.99,
    "Glossy Dual-Layer Shockproof": 27.99,
    "Glossy MagSafe Shockproof": 29.99,
    "Matte MagSafe Shockproof": 29.99,
    "Holographic Chrome": 31.99,
    "Holographic Chrome - Magsafe": 34.99,
}
