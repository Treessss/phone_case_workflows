import os

from workflows.common import constants


# 文件夹路径
sku_folder = os.getenv("SKU_IMAGE_FOLDER", constants.BACKGROUND_IMAGE_UNPROCESSED)
white_folder = os.getenv("WHITE_IMAGE_FOLDER", constants.BACKGROUND_IMAGE_PROCESSED)

# 获取并排序文件名
sku_files = sorted([f for f in os.listdir(sku_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
white_files = sorted([f for f in os.listdir(white_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])

# 检查数量是否相等
if len(sku_files) != len(white_files):
    raise ValueError("两个文件夹中的图片数量不一致！")

# 批量重命名
for sku_file, white_file in zip(sku_files, white_files):
    sku_name = os.path.splitext(sku_file)[0]
    white_ext = os.path.splitext(white_file)[1]  # 保留原扩展名，如 .png
    new_white_name = f"{sku_name}_white{white_ext}"

    src = os.path.join(white_folder, white_file)
    dst = os.path.join(white_folder, new_white_name)

    os.rename(src, dst)
    print(f"✅ Renamed: {white_file} → {new_white_name}")
