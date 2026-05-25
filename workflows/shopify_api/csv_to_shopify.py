import pandas as pd
import re
import os

from datetime import datetime

from workflows.common import constants


def get_sku_list_from_directory(directory_path):
    """
    从指定目录中获取所有图片文件的名称，提取其中的纯数字部分，作为 SKU 列表。

    参数：
    directory_path (str): 目标目录的路径。

    返回：
    list: 包含所有提取的 SKU 的列表。
    """
    sku_list = []
    # 遍历指定目录下的所有文件
    for filename in os.listdir(directory_path):
        # 分离文件名和扩展名
        name, ext = os.path.splitext(filename)
        # 检查文件是否为图片类型（根据需要添加其他扩展名）
        if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp']:
            # 使用正则表达式提取文件名中的纯数字部分
            match = re.match(r'^\d+$', name)
            if match:
                sku_list.append(match.group())
    return sku_list


def make_import_template(material=constants.PLASTIC):
    image_url_prefix = constants.setting.require_env(
        constants.IMAGE_URL_PREFIX,
        "SHOPIFY_IMAGE_URL_PREFIX",
    )
    # 读取包含表头的 CSV 文件
    product_name_csv = pd.read_csv(constants.PRODUCT_NAME)

    # 将 'sku' 列转换为字符串类型
    product_name_csv['sku'] = product_name_csv['sku'].astype(str)

    # 使用列名创建字典
    product_dict_new = dict(zip(product_name_csv['sku'], product_name_csv['product_name']))
    product_handle_dict = dict(zip(product_name_csv['sku'], product_name_csv['product_url']))
    product_html_body_dict = dict(
        zip(product_name_csv['sku'], product_name_csv['product_description']))
    product_seo_title_dict = dict(
        zip(product_name_csv['sku'], product_name_csv['product_meta_title']))
    product_seo_description_dict = dict(
        zip(product_name_csv['sku'], product_name_csv['product_meta_description']))

    # 读取已存在的 CSV 文件
    csv_data = pd.read_csv(constants.PRODUCT_TEMPLATE)

    # 获取SKU_LIST

    sku_list = get_sku_list_from_directory(constants.BACKGROUND_IMAGE_UNPROCESSED)


    i = 1
    for sku in sku_list:
        print(sku)
        product_name = product_dict_new.get(sku, "")
        if not product_name:
            print(f"{sku}找不到 ，跳过")
            continue  # 如果找不到对应的产品名称，跳过

        x = 1
        for color, phone_models in constants.COLOR_SUPPORT_PHONE_MODELS[material].items():

            for phone_model in phone_models:

                new_row = {
                    "Handle": product_handle_dict.get(sku, ""),
                    "Body (HTML)": product_html_body_dict.get(sku, ""),
                    "SEO Title": product_seo_title_dict.get(sku, ""),
                    "SEO Description": product_seo_description_dict.get(sku, ""),
                    "Option1 Value": phone_model,
                    "Option2 Value": color,
                    "Variant SKU": re.sub(r'[-\s]', '_', f"{sku}_{material}_{phone_model}_{color}"),
                    "Variant Grams": 100,
                    "Variant Inventory Tracker": "shopify",
                    "Variant Inventory Qty": 100,
                    "Variant Inventory Policy": "deny",
                    "Variant Fulfillment Service": "manual",
                    "Variant Price": constants.COLOR_PRICES[color]-2,
                    "Variant Compare At Price": constants.COLOR_PRICES[color],
                    "Variant Requires Shipping": "TRUE",
                    "Variant Taxable": "TRUE",
                    "Variant Image": image_url_prefix + f"{sku}_{material}_1.webp",
                    "Variant Weight Unit": "g",
                    "Cost per item": 6,
                    "Google Shopping / Custom Product": "TRUE",
                    "Product Category": "Electronics > Communications > Telephony > Mobile & Smart Phone Accessories > Mobile Phone Cases",
                }

                if x == 1:
                    new_row.update({
                        "Title": product_name,
                        "Vendor": "Caseease",
                        "Published": "TRUE",
                        "Option1 Name": "Device",
                        "Option2 Name": "Case type",
                        "Included / United States": "TRUE",
                        "Included / International": "TRUE",
                        "Status": "active",
                    })

                # 生成图片信息
                if x < 6:
                    if x == 2:
                        new_row.update({
                            "Image Src": image_url_prefix + f"{sku}_{material}_5.webp",
                            "Image Position": 2,
                        })
                    elif x > 2:
                        new_row.update({
                            "Image Src": image_url_prefix + f"{sku}_{material}_"
                                                                      f"{x-1}.webp",
                            "Image Position": x,
                        })
                    else:
                        new_row.update({
                            "Image Src": image_url_prefix + f"{sku}_{material}_{x}.webp",
                            "Image Position": x,
                        })

                if x == 6 and material == constants.PLASTIC:
                    new_row.update({
                        "Image Src": image_url_prefix + f"caseease_new_product_5.webp",
                        "Image Position": x,
                    })

                x += 1

                # 添加数据到 CSV
                new_row_df = pd.DataFrame([new_row])
                csv_data = pd.concat([csv_data, new_row_df], ignore_index=True)
        i += 1

    # 保存 CSV
    current_date = datetime.now().strftime('%Y_%m_%d')

    product_template_path = constants.PRODUCT_FILE + f"/product_template_{current_date}.csv"

    csv_data.to_csv(product_template_path, index=False, encoding='utf-8-sig')

    print("All data has been successfully written to the CSV file.")


def make_import_template_casioz():
    image_url_prefix = constants.setting.require_env(
        constants.IMAGE_URL_PREFIX,
        "SHOPIFY_IMAGE_URL_PREFIX",
    )
    # 读取包含表头的 CSV 文件
    product_name_csv = pd.read_csv(constants.CASIOZ_PRODUCT_NAME)

    # 将 'sku' 列转换为字符串类型
    product_name_csv['sku'] = product_name_csv['sku'].astype(str)

    # 使用列名创建字典
    product_dict_new = dict(zip(product_name_csv['sku'], product_name_csv['product_name']))
    product_handle_dict = dict(zip(product_name_csv['sku'], product_name_csv['product_url']))
    product_html_body_dict = dict(
        zip(product_name_csv['sku'], product_name_csv['product_description']))
    product_seo_title_dict = dict(
        zip(product_name_csv['sku'], product_name_csv['product_meta_title']))
    product_seo_description_dict = dict(
        zip(product_name_csv['sku'], product_name_csv['product_meta_description']))

    # 读取已存在的 CSV 文件
    csv_data = pd.read_csv(constants.PRODUCT_TEMPLATE)

    # 获取SKU_LIST

    sku_list = get_sku_list_from_directory(constants.BACKGROUND_IMAGE_UNPROCESSED)

    for sku in sku_list:
        print(sku)
        product_name = product_dict_new.get(sku, "")
        if not product_name:
            print(f"{sku}找不到 ，跳过")
            continue  # 如果找不到对应的产品名称，跳过

        for i in range(1, 5):
            image_name = image_url_prefix + f"{sku}_enhanced.webp"
            if i == 1:
                image_name = image_url_prefix + f"{sku}_white.webp"
                new_row = {
                    "Title": product_name,
                    "Vendor": "Casioz",
                    "Published": "TRUE",
                    "Included / United States": "TRUE",
                    "Included / International": "TRUE",
                    "Status": "active",
                    "Handle": product_handle_dict.get(sku, ""),
                    "Body (HTML)": product_html_body_dict.get(sku, ""),
                    "SEO Title": product_seo_title_dict.get(sku, ""),
                    "SEO Description": product_seo_description_dict.get(sku, ""),
                    "Variant SKU": sku,
                    "Variant Grams": 100,
                    "Variant Inventory Tracker": "shopify",
                    "Variant Inventory Qty": 100,
                    "Variant Inventory Policy": "deny",
                    "Variant Fulfillment Service": "manual",
                    "Variant Price": 15.9,
                    "Variant Compare At Price": 21.9,
                    "Variant Requires Shipping": "TRUE",
                    "Variant Taxable": "TRUE",
                    "Variant Image": image_url_prefix + f"{sku}_white.webp",
                    "Variant Weight Unit": "g",
                    "Cost per item": 6,
                    "Google Shopping / Custom Product": "TRUE",
                    "Product Category": "Toys & Games > Toys > Dolls, Playsets & Toy Figures > Dolls",
                    "Type": "clothes",
                    "Tags": "1,2,3,916218616839",
                    "Image Src": image_name,
                    "Image Position": i,
                }
            if i == 2:
                image_name = image_url_prefix + f"{sku}_ce.webp"
                new_row = {
                    "Handle": product_handle_dict.get(sku, ""),
                    "Image Src": image_name,
                    "Image Position": i,
                }
            if i == 3:
                image_name = image_url_prefix + f"{sku}_chang.webp"
                new_row = {
                    "Handle": product_handle_dict.get(sku, ""),
                    "Image Src": image_name,
                    "Image Position": i,
                }
            if i == 4:
                image_name = image_url_prefix + f"{sku}.webp"
                new_row = {
                    "Handle": product_handle_dict.get(sku, ""),
                    "Image Src": image_name,
                    "Image Position": i,
                }


            # new_row = {
            #     "Title": product_name,
            #     "Vendor": "Casioz",
            #     "Published": "TRUE",
            #     "Included / United States": "TRUE",
            #     "Included / International": "TRUE",
            #     "Status": "active",
            #     "Handle": product_handle_dict.get(sku, ""),
            #     "Body (HTML)": product_html_body_dict.get(sku, ""),
            #     "SEO Title": product_seo_title_dict.get(sku, ""),
            #     "SEO Description": product_seo_description_dict.get(sku, ""),
            #     "Variant SKU": sku,
            #     "Variant Grams": 100,
            #     "Variant Inventory Tracker": "shopify",
            #     "Variant Inventory Qty": 100,
            #     "Variant Inventory Policy": "deny",
            #     "Variant Fulfillment Service": "manual",
            #     "Variant Price": 15.9,
            #     "Variant Compare At Price": 21.9,
            #     "Variant Requires Shipping": "TRUE",
            #     "Variant Taxable": "TRUE",
            #     "Variant Image": constants.IMAGE_URL_PREFIX + f"{sku}_kontext.webp",
            #     "Variant Weight Unit": "g",
            #     "Cost per item": 6,
            #     "Google Shopping / Custom Product": "TRUE",
            #     "Product Category": "Toys & Games > Toys > Dolls, Playsets & Toy Figures > Dolls",
            #     "Type": "clothes",
            #     "Tags": "1,2,3,913250513518",
            #     "Image Src": image_name,
            #     "Image Position": i,
            # }



            # 添加数据到 CSV
            new_row_df = pd.DataFrame([new_row])
            csv_data = pd.concat([csv_data, new_row_df], ignore_index=True)

        # 保存 CSV
        current_date = datetime.now().strftime('%Y_%m_%d')

        product_template_path = constants.PRODUCT_FILE + f"/product_template_{current_date}.csv"

        csv_data.to_csv(product_template_path, index=False, encoding='utf-8-sig')

        print("All data has been successfully written to the CSV file.")
