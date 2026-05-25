import openai
import json
import os
import pandas as pd
import concurrent.futures

from workflows.utils.image_utils import get_base64_encoded_image
from workflows.utils.image_utils import extract_sku_from_filename
from workflows.config import setting
from workflows.common import constants

# 设置 OpenAI API Key
client = openai.OpenAI(
    api_key=setting.require_env(setting.OPENAI_API_KEY, "OPENAI_API_KEY"),
    base_url=setting.OPENAI_BASE_URL,
)


def generate_seo_content(image_path, channel, material):
    """调用 OpenAI API 生成 SEO 相关内容，并确保输出 JSON 格式"""
    base64_image = get_base64_encoded_image(image_path)

    if not base64_image:
        return {"error": "图片加载失败"}
    ai_prompt = constants.PLASTIC_AI_PROMPT

    if material == constants.SILVER:
        ai_prompt = constants.SILVER_AI_PROMPT

    print(material)

    print(ai_prompt)

    if channel == "shopify":
        ai_messages = [
            {"role": "system", "content": "你是一位擅长 SEO 的文案专家。"},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": ai_prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
                    },
                ],
            }
        ]
    else:
        ai_messages = [
            {"role": "system", "content": "你是一位擅长小红书产品上架的文案专家。"},
            {
                "role": "user",
                "content": [
                    {"type": "text",
                     "text": f"请根据提供的产品图片生成SEO优化后的产品标题，目标区域是中国，输出以json格式输出，要输出product_name,"
                             f"内容要根据图片进行编写，产品标题要有关键词优化，字数不能超过30个字"},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
                    },
                ],
            }
        ]

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=ai_messages,
    )

    if response and response.choices:
        output_text = response.choices[0].message.content

        try:
            # 确保返回的数据是 JSON 格式
            seo_data = json.loads(output_text)
            print(seo_data)
            return seo_data
        except json.JSONDecodeError:
            return {"error": "生成的内容不是有效的 JSON"}

    return {"error": "未能生成内容"}




def process_images_in_folder(channel, material=constants.PLASTIC):
    """并发处理文件夹中的所有图片，并将 SEO 数据保存到 CSV 文件"""
    seo_results = []

    if channel == "shopify":
        waiting_seo_image_path = constants.SHOPIFY_IMAGES_WAITING_FOR_SEO
        output_product_seo = constants.PRODUCT_NAME
    else:
        waiting_seo_image_path = constants.XHS_IMAGES_WAITING_FOR_SEO
        output_product_seo = constants.XHS_PRODUCT_NAME

    def process_image(filename):
        if not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            return None

        image_path = os.path.join(waiting_seo_image_path, filename)
        print(f"处理图片: {filename}")

        try:
            seo_data = generate_seo_content(image_path, channel, material)
            if "error" not in seo_data:
                sku = extract_sku_from_filename(filename)
                seo_data["sku"] = sku
                os.remove(image_path)
                print(f"图片{filename}已删除")
                return seo_data
            else:
                print(f"处理 {filename} 时出错: {seo_data['error']}")
        except Exception as e:
            print(f"处理 {filename} 时出现异常: {e}")

        return None

    # ===== 并发处理所有图片 =====
    filenames = [
        f for f in os.listdir(waiting_seo_image_path)
        if f.lower().endswith(('.png', '.jpg', '.jpeg'))
    ]

    if not filenames:
        print("没有找到待处理的图片。")
        return

    max_workers = min(8, len(filenames))  # 控制并发数以防 API 限流

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(process_image, filename) for filename in filenames]

        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result:
                seo_results.append(result)

    # ===== 写入 CSV =====
    if seo_results:
        file_exists = os.path.isfile(output_product_seo)
        mode = 'a' if file_exists else 'w'
        header = not file_exists

        df = pd.DataFrame(seo_results)
        with open(output_product_seo, mode=mode, newline='', encoding='utf-8') as f:
            df.to_csv(f, header=header, index=False)

        print(f"SEO 内容已{'追加到' if file_exists else '保存到'} {output_product_seo}")
    else:
        print("没有处理到有效的图片。")
