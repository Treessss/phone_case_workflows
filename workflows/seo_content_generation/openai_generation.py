import openai
import csv
import json
import os
import re
import threading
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

SHOPIFY_REQUIRED_FIELDS = (
    "product_name",
    "product_description",
    "product_url",
    "product_meta_title",
    "product_meta_description",
)
SHOPIFY_OUTPUT_COLUMNS = (*SHOPIFY_REQUIRED_FIELDS, "sku")
XHS_REQUIRED_FIELDS = ("product_name",)
XHS_OUTPUT_COLUMNS = (*XHS_REQUIRED_FIELDS, "sku")
PRODUCT_URL_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_GENERATION_ATTEMPTS = int(os.getenv("SEO_GENERATION_MAX_ATTEMPTS", "3"))


def get_output_columns(channel):
    if channel == "shopify":
        return SHOPIFY_OUTPUT_COLUMNS
    return XHS_OUTPUT_COLUMNS


def get_required_fields(channel):
    if channel == "shopify":
        return SHOPIFY_REQUIRED_FIELDS
    return XHS_REQUIRED_FIELDS


def build_schema_instruction(channel, validation_errors=None):
    if channel == "shopify":
        instruction = (
            "严格输出一个 JSON object，只允许包含这些键："
            "product_name, product_description, product_url, "
            "product_meta_title, product_meta_description。\n"
            "所有字段必须是非空字符串，不要输出 sku，不要输出额外字段。\n"
            "product_url 只能是小写英文、数字和连字符组成的 URL slug，不能包含斜杠、空格或重复后缀。\n"
            "product_description 必须是 HTML 字符串，包含 <h3>、<blockquote> 和 <p> 段落结构。\n"
            "不要输出 Markdown、代码块、解释文字或数组。"
        )
    else:
        instruction = (
            "严格输出一个 JSON object，只允许包含 product_name。\n"
            "product_name 必须是非空字符串，不能超过 30 个中文字符，不要输出 sku 或额外字段。"
        )

    if validation_errors:
        errors = "\n".join(f"- {error}" for error in validation_errors)
        instruction += f"\n\n上一次输出未通过本地审核，请根据这些问题重新生成：\n{errors}"

    return instruction


def build_ai_messages(channel, ai_prompt, base64_image, validation_errors=None):
    schema_instruction = build_schema_instruction(channel, validation_errors)
    if channel == "shopify":
        system_content = "你是一位擅长 SEO 的文案专家。只输出符合要求的 JSON。"
        user_text = f"{ai_prompt}\n\n{schema_instruction}"
    else:
        system_content = "你是一位擅长小红书产品上架的文案专家。只输出符合要求的 JSON。"
        user_text = (
            "请根据提供的产品图片生成 SEO 优化后的产品标题，目标区域是中国。"
            "内容要根据图片进行编写，产品标题要有关键词优化。\n\n"
            f"{schema_instruction}"
        )

    return [
        {"role": "system", "content": system_content},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": user_text},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
                },
            ],
        },
    ]


def normalize_text_value(value):
    if value is None or isinstance(value, (dict, list, tuple, set)):
        return ""
    return str(value).strip()


def validate_seo_data(seo_data, channel, material=constants.PLASTIC):
    """Return normalized data and validation errors for generated SEO content."""
    if not isinstance(seo_data, dict):
        return {}, ["AI 输出必须是 JSON object"]

    required_fields = get_required_fields(channel)
    normalized = {}
    errors = []

    for field in required_fields:
        value = normalize_text_value(seo_data.get(field))
        if not value:
            errors.append(f"{field} 为空或不是字符串")
        normalized[field] = value

    unexpected_fields = sorted(
        str(field) for field in seo_data.keys() if field not in required_fields
    )
    if unexpected_fields:
        errors.append(f"AI 输出包含额外字段: {unexpected_fields}")

    if channel == "shopify":
        product_url = normalized.get("product_url", "")
        product_description = normalized.get("product_description", "")
        product_name = normalized.get("product_name", "")

        if product_url and not PRODUCT_URL_PATTERN.fullmatch(product_url):
            errors.append("product_url 必须是小写 slug，只能包含 a-z、0-9 和连字符")

        description_lower = product_description.lower()
        required_html_fragments = ("<h3", "<blockquote", "<p>", "</blockquote>")
        missing_html = [
            fragment for fragment in required_html_fragments
            if fragment not in description_lower
        ]
        if missing_html:
            errors.append(
                "product_description HTML 结构不完整，缺少 "
                + ", ".join(missing_html)
            )

        if "```" in product_description:
            errors.append("product_description 不能包含 Markdown 代码块")

        if material == constants.SILVER and product_name:
            if "holographic chrome" not in product_name.lower():
                errors.append("银色材质 product_name 必须包含 Holographic Chrome")
    else:
        product_name = normalized.get("product_name", "")
        if len(product_name) > 30:
            errors.append("product_name 超过 30 个字符")

    return normalized, errors


def load_existing_product_urls(csv_path):
    if not os.path.isfile(csv_path) or os.path.getsize(csv_path) == 0:
        return set()

    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        if "product_url" not in (reader.fieldnames or []):
            return set()
        return {
            normalize_text_value(row.get("product_url"))
            for row in reader
            if normalize_text_value(row.get("product_url"))
        }


def append_seo_results(output_path, seo_results, output_columns):
    file_exists = os.path.isfile(output_path) and os.path.getsize(output_path) > 0

    if file_exists:
        with open(output_path, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            existing_header = next(reader, None)
        if existing_header != list(output_columns):
            raise ValueError(
                f"{output_path} 表头不符合规范，期望 {list(output_columns)}，"
                f"实际 {existing_header}"
            )

    with open(output_path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(
            f,
            fieldnames=output_columns,
            extrasaction="ignore",
        )
        if not file_exists:
            writer.writeheader()

        for row in seo_results:
            output_row = {
                column: normalize_text_value(row.get(column))
                for column in output_columns
            }
            missing_columns = [
                column for column, value in output_row.items()
                if not value
            ]
            if missing_columns:
                raise ValueError(f"SEO 结果缺少必填字段: {missing_columns}")
            writer.writerow(output_row)


def generate_seo_content(
    image_path,
    channel,
    material,
    existing_product_urls=None,
    reserved_product_urls=None,
    product_url_lock=None,
):
    """调用 OpenAI API 生成 SEO 相关内容，并确保输出 JSON 格式"""
    base64_image = get_base64_encoded_image(image_path)

    if not base64_image:
        return {"error": "图片加载失败"}
    ai_prompt = constants.PLASTIC_AI_PROMPT

    if material == constants.SILVER:
        ai_prompt = constants.SILVER_AI_PROMPT

    print(material)

    print(ai_prompt)

    validation_errors = None
    existing_product_urls = existing_product_urls or set()
    reserved_product_urls = reserved_product_urls or set()
    product_url_lock = product_url_lock or threading.Lock()

    for attempt in range(1, MAX_GENERATION_ATTEMPTS + 1):
        ai_messages = build_ai_messages(channel, ai_prompt, base64_image, validation_errors)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=ai_messages,
        )

        if not response or not response.choices:
            validation_errors = ["AI 未返回有效 choices"]
            continue

        output_text = response.choices[0].message.content

        try:
            seo_data = json.loads(output_text)
        except json.JSONDecodeError:
            validation_errors = ["生成的内容不是有效 JSON"]
            print(f"第 {attempt} 次生成未通过审核: {validation_errors}")
            continue

        print(seo_data)
        normalized_data, validation_errors = validate_seo_data(
            seo_data,
            channel,
            material,
        )

        if channel == "shopify" and not validation_errors:
            product_url = normalized_data["product_url"]
            with product_url_lock:
                if product_url in existing_product_urls or product_url in reserved_product_urls:
                    validation_errors = [f"product_url 重复: {product_url}"]
                else:
                    reserved_product_urls.add(product_url)

        if not validation_errors:
            return normalized_data

        print(f"第 {attempt} 次生成未通过审核: {validation_errors}")

    return {
        "error": "AI 生成内容未通过规范审核: " + "; ".join(validation_errors or [])
    }


def process_images_in_folder(channel, material=constants.PLASTIC):
    """并发处理文件夹中的所有图片，并将 SEO 数据保存到 CSV 文件"""
    seo_results = []

    if channel == "shopify":
        waiting_seo_image_path = constants.SHOPIFY_IMAGES_WAITING_FOR_SEO
        output_product_seo = constants.PRODUCT_NAME
    else:
        waiting_seo_image_path = constants.XHS_IMAGES_WAITING_FOR_SEO
        output_product_seo = constants.XHS_PRODUCT_NAME

    output_columns = get_output_columns(channel)
    existing_product_urls = load_existing_product_urls(output_product_seo)
    reserved_product_urls = set()
    product_url_lock = threading.Lock()

    def process_image(filename):
        if not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            return None

        image_path = os.path.join(waiting_seo_image_path, filename)
        print(f"处理图片: {filename}")

        try:
            seo_data = generate_seo_content(
                image_path,
                channel,
                material,
                existing_product_urls=existing_product_urls,
                reserved_product_urls=reserved_product_urls,
                product_url_lock=product_url_lock,
            )
            if "error" not in seo_data:
                sku = normalize_text_value(extract_sku_from_filename(filename))
                if not sku:
                    print(f"处理 {filename} 时出错: 无法从文件名提取 SKU")
                    return None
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
        append_seo_results(output_product_seo, seo_results, output_columns)

        print(f"SEO 内容已写入 {output_product_seo}")
    else:
        print("没有处理到有效的图片。")
