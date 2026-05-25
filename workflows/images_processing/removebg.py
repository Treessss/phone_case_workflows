import os
import cv2
import numpy as np
from PIL import Image
from segment_anything import sam_model_registry, SamPredictor

from workflows.common import constants

# 配置
INPUT_DIR = os.getenv("REMOVEBG_INPUT_DIR", constants.BACKGROUND_IMAGE_UNPROCESSED)
OUTPUT_DIR = os.getenv("REMOVEBG_OUTPUT_DIR", constants.BACKGROUND_IMAGE_PROCESSED)
SAM_CHECKPOINT = os.getenv(
    "SAM_CHECKPOINT",
    f"{constants.PREFIX_PATH}/file/pth/sam_vit_h_4b8939.pth",
)
MODEL_TYPE = "vit_h"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# 初始化模型
sam = sam_model_registry[MODEL_TYPE](checkpoint=SAM_CHECKPOINT)
sam.to("cpu")  # mac CPU运行
predictor = SamPredictor(sam)

def process_image(input_path, output_path):
    image = cv2.imread(input_path)
    if image is None:
        print(f"❌ 无法读取图片: {input_path}")
        return

    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    predictor.set_image(image_rgb)

    h, w, _ = image.shape
    input_box = np.array([0, 0, w, h])  # 全图作为前景框

    masks, scores, logits = predictor.predict(box=input_box, multimask_output=False)
    mask = masks[0].astype(np.uint8) * 255

    rgba = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = mask

    # 白底合成
    white_bg = np.ones_like(rgba) * 255
    alpha = rgba[:, :, 3:] / 255.0
    blended = rgba[:, :, :3] * alpha + white_bg[:, :, :3] * (1 - alpha)
    blended = blended.astype(np.uint8)

    Image.fromarray(blended).save(output_path)
    print(f"✅ 保存白底图: {output_path}")

def main():
    files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    for f in files:
        input_path = os.path.join(INPUT_DIR, f)
        output_filename = os.path.splitext(f)[0] + "_white.jpg"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        process_image(input_path, output_path)

    print("🎉 所有图片处理完成！")

if __name__ == "__main__":
    main()
