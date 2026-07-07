import os
from pathlib import Path

import photoshopapi as psapi
from PIL import Image, ImageChops, ImageDraw, ImageFont

from workflows.common import constants


IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff")
PSD_EXTENSIONS = (".psd", ".psb")
SUPPORTED_OUTPUT_FORMATS = {"jpg", "jpeg", "png"}
SUPPORTED_BLEND_MODES = {"normal", "multiply"}
FONT_PATHS = {
    "impact": (
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "/Library/Fonts/Impact.ttf",
    ),
    "arial": (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ),
    "arial bold": (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
    ),
}


def normalize_output_format(output_format):
    output_format = output_format.lower().lstrip(".")
    if output_format not in SUPPORTED_OUTPUT_FORMATS:
        raise ValueError(
            f"PHOTOSHOPAPI_OUTPUT_FORMAT 只支持 jpg、jpeg、png，当前是 {output_format}"
        )
    return output_format


def get_flat_layers(layered_file):
    return getattr(layered_file, "flat_layers", None) or getattr(
        layered_file,
        "layers_flat",
        [],
    )


def find_smart_object_layer(layered_file, marker):
    marker = marker.strip()
    if not marker:
        raise ValueError("PHOTOSHOPAPI_SMART_OBJECT_LAYER 不能为空")

    marker_matches = []
    for layer in get_flat_layers(layered_file):
        layer_name = str(getattr(layer, "name", ""))
        if marker in layer_name:
            marker_matches.append(layer_name)
            if hasattr(layer, "replace"):
                return layer

    if marker_matches:
        raise TypeError(
            f"找到图层 {marker_matches}，但它不是 PhotoshopAPI 可替换的 SmartObjectLayer"
        )

    layer_names = [str(getattr(layer, "name", "")) for layer in get_flat_layers(layered_file)]
    raise ValueError(f"没有找到名称包含 {marker!r} 的智能对象图层，当前图层: {layer_names}")


def channel_to_l_image(channel):
    image = Image.fromarray(channel)
    if image.mode == "L":
        return image
    if image.mode in {"I", "I;16", "I;16B", "I;16L"}:
        extrema = image.getextrema()
        max_value = extrema[1] or 1
        return image.point(lambda value: value * 255 / max_value).convert("L")
    return image.convert("L")


def resize_to_match(image, size):
    if image.size == size:
        return image
    return image.resize(size, Image.Resampling.BILINEAR)


def rgba_from_channel_data(data):
    if not all(channel in data for channel in (0, 1, 2)):
        return None

    red = channel_to_l_image(data[0])
    green = resize_to_match(channel_to_l_image(data[1]), red.size)
    blue = resize_to_match(channel_to_l_image(data[2]), red.size)
    rgb = Image.merge("RGB", (red, green, blue))

    alpha = Image.new("L", rgb.size, 255)
    if -1 in data:
        alpha = resize_to_match(channel_to_l_image(data[-1]), rgb.size)

    rgba = rgb.convert("RGBA")
    rgba.putalpha(alpha)
    return rgba


def apply_layer_opacity(image, layer):
    opacity = max(0.0, min(1.0, float(getattr(layer, "opacity", 1.0))))
    if opacity >= 1.0:
        return image

    image = image.copy()
    alpha = image.getchannel("A").point(lambda value: int(value * opacity))
    image.putalpha(alpha)
    return image


def is_near_white_image(image, threshold=250):
    extrema = image.convert("RGB").getextrema()
    return all(channel_min >= threshold and channel_max >= threshold for channel_min, channel_max in extrema)


def get_font_name(layer):
    try:
        font_index = layer.style_run_font(0)
    except (AttributeError, TypeError, RuntimeError):
        font_index = None

    if font_index is not None:
        for method_name in ("font_postscript_name", "font_name"):
            try:
                font_name = getattr(layer, method_name)(font_index)
            except (AttributeError, TypeError, RuntimeError):
                continue
            if font_name:
                return str(font_name)

    try:
        return str(layer.primary_font_name)
    except (AttributeError, RuntimeError):
        return "Arial"


def find_font_path(font_name):
    font_key = font_name.lower().replace("-", " ")
    for known_font, paths in FONT_PATHS.items():
        if known_font in font_key:
            for path in paths:
                if Path(path).exists():
                    return path

    for path in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(path).exists():
            return path

    return None


def get_text_font_size(layer):
    for getter in (
        lambda: layer.style_run_font_size(0),
        lambda: layer.style_normal_font_size,
    ):
        try:
            font_size = getter()
            if callable(font_size):
                font_size = font_size()
        except (AttributeError, TypeError, RuntimeError):
            continue
        if font_size:
            return max(1, int(round(float(font_size) * float(getattr(layer, "scale_y", 1.0)))))

    return max(1, int(round(float(getattr(layer, "height", 24)))))


def load_text_font(layer, target_size):
    font_path = find_font_path(get_font_name(layer))
    if font_path is None:
        return ImageFont.load_default()

    return ImageFont.truetype(font_path, target_size)


def get_text_color(layer):
    color = None
    for getter in (
        lambda: layer.style_run_fill_color(0),
        lambda: layer.style_normal_fill_color,
    ):
        try:
            color = getter()
            if callable(color):
                color = color()
        except (AttributeError, TypeError, RuntimeError):
            continue
        if color:
            break

    if not color:
        return (0, 0, 0, 255)

    values = [float(value) for value in color]
    if len(values) >= 4:
        alpha = int(round(max(0.0, min(1.0, values[0])) * 255))
        rgb = tuple(int(round(max(0.0, min(1.0, value)) * 255)) for value in values[1:4])
        return (*rgb, alpha)
    if len(values) >= 3:
        rgb = tuple(int(round(max(0.0, min(1.0, value)) * 255)) for value in values[:3])
        return (*rgb, 255)

    value = int(round(max(0.0, min(1.0, values[0])) * 255))
    return (value, value, value, 255)


def fit_font_to_box(layer, text, box_size):
    target_width, target_height = box_size
    font_size = get_text_font_size(layer)
    font = load_text_font(layer, font_size)

    scratch = Image.new("L", (1, 1))
    draw = ImageDraw.Draw(scratch)
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = max(1, bbox[2] - bbox[0])
    text_height = max(1, bbox[3] - bbox[1])

    if text_width <= target_width and text_height <= target_height:
        return font, bbox

    scale = min(target_width / text_width, target_height / text_height)
    font_size = max(1, int(font_size * scale))
    font = load_text_font(layer, font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    return font, bbox


def get_text_layer_render(layer):
    text = str(getattr(layer, "text", "") or "")
    if not text:
        return None

    width = max(1, int(round(float(getattr(layer, "width", 1)))))
    height = max(1, int(round(float(getattr(layer, "height", 1)))))
    font, bbox = fit_font_to_box(layer, text, (width, height))
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = (width - text_width) / 2 - bbox[0]
    y = (height - text_height) / 2 - bbox[1]
    draw.text((x, y), text, font=font, fill=get_text_color(layer))

    try:
        rotation = float(layer.rotation_angle)
    except (AttributeError, RuntimeError):
        rotation = 0.0
    if rotation:
        image = image.rotate(-rotation, expand=True, resample=Image.Resampling.BICUBIC)
        width, height = image.size

    center_x = float(getattr(layer, "center_x", width / 2))
    center_y = float(getattr(layer, "center_y", height / 2))
    bounds = (center_x - width / 2, center_y - height / 2, width, height)
    return apply_layer_opacity(image, layer), bounds


def get_axis_aligned_smart_object_bounds(layer):
    if not hasattr(layer, "warp"):
        return None

    try:
        points = layer.warp.affine_transform
    except RuntimeError:
        return None

    if len(points) != 4:
        return None

    xs = []
    ys = []
    for point in points:
        x, y = get_center_position(point)
        if x < 0 or y < 0:
            return None
        xs.append(x)
        ys.append(y)
    left = min(xs)
    top = min(ys)
    right = max(xs)
    bottom = max(ys)

    if right <= left or bottom <= top:
        return None

    return left, top, right - left, bottom - top


def get_layer_render(layer):
    if type(layer).__name__.startswith("TextLayer"):
        return get_text_layer_render(layer)

    if not hasattr(layer, "get_image_data"):
        return None

    bounds = get_axis_aligned_smart_object_bounds(layer)
    if bounds is not None and hasattr(layer, "get_original_image_data"):
        try:
            image = rgba_from_channel_data(layer.get_original_image_data())
            if image is not None:
                return apply_layer_opacity(image, layer), bounds
        except RuntimeError:
            pass

    try:
        data = layer.get_image_data()
    except AttributeError:
        return None

    image = rgba_from_channel_data(data)
    if image is None:
        return None

    return apply_layer_opacity(image, layer), None


def get_center_position(position):
    if hasattr(position, "x") and hasattr(position, "y"):
        return float(position.x), float(position.y)

    try:
        return float(position[0]), float(position[1])
    except (TypeError, IndexError, ValueError):
        return -1.0, -1.0


def crop_to_canvas(image, x0, y0, canvas_size):
    canvas_width, canvas_height = canvas_size
    x1 = x0 + image.width
    y1 = y0 + image.height

    crop_left = max(0, -x0)
    crop_top = max(0, -y0)
    crop_right = image.width - max(0, x1 - canvas_width)
    crop_bottom = image.height - max(0, y1 - canvas_height)

    if crop_left >= crop_right or crop_top >= crop_bottom:
        return None, None

    return image.crop((crop_left, crop_top, crop_right, crop_bottom)), (
        max(0, x0),
        max(0, y0),
    )


def build_document_mask(layer, canvas_size):
    if bool(getattr(layer, "mask_disabled", False)):
        return None

    mask_width = int(layer.mask_width())
    mask_height = int(layer.mask_height())
    if mask_width <= 0 or mask_height <= 0:
        return None

    mask_image = channel_to_l_image(layer.mask)
    mask_image = resize_to_match(mask_image, (mask_width, mask_height))

    center_x, center_y = get_center_position(layer.mask_position)
    if center_x < 0 or center_y < 0:
        return None

    x0 = int(round(center_x - mask_width / 2))
    y0 = int(round(center_y - mask_height / 2))
    default_color = int(getattr(layer, "mask_default_color", 255))
    document_mask = Image.new("L", canvas_size, default_color)
    mask_crop, paste_position = crop_to_canvas(mask_image, x0, y0, canvas_size)
    if mask_crop is not None:
        document_mask.paste(mask_crop, paste_position)

    return document_mask


def apply_layer_mask(layer_canvas, layer):
    document_mask = build_document_mask(layer, layer_canvas.size)
    if document_mask is None:
        return layer_canvas

    masked_layer = layer_canvas.copy()
    alpha = ImageChops.multiply(masked_layer.getchannel("A"), document_mask)
    masked_layer.putalpha(alpha)
    return masked_layer


def get_mask_signature(layer):
    try:
        mask_width = int(layer.mask_width())
        mask_height = int(layer.mask_height())
    except (AttributeError, TypeError, RuntimeError):
        return None

    if mask_width <= 0 or mask_height <= 0:
        return None

    center_x, center_y = get_center_position(layer.mask_position)
    if center_x < 0 or center_y < 0:
        return None

    return (
        mask_width,
        mask_height,
        round(center_x, 3),
        round(center_y, 3),
        int(getattr(layer, "mask_default_color", 255)),
    )


def should_skip_same_mask_white_cover(layer, layer_image, layer_index, target_layer, target_index, target_mask):
    if target_layer is None or target_mask is None:
        return False
    if layer is target_layer or layer_index >= target_index:
        return False
    if hasattr(layer, "replace"):
        return False
    if get_blend_mode_name(layer) != "normal":
        return False
    if float(getattr(layer, "opacity", 1.0)) < 0.99:
        return False
    if get_mask_signature(layer) != target_mask:
        return False

    return is_near_white_image(layer_image)


def paste_layer_on_canvas(layer_image, layer, canvas_size, bounds=None):
    if bounds is not None:
        x0 = int(round(bounds[0]))
        y0 = int(round(bounds[1]))
        width = max(1, int(round(bounds[2])))
        height = max(1, int(round(bounds[3])))
        layer_image = layer_image.resize((width, height), Image.Resampling.LANCZOS)
    else:
        layer_width, layer_height = layer_image.size
        center_x = float(getattr(layer, "center_x", layer_width / 2))
        center_y = float(getattr(layer, "center_y", layer_height / 2))
        x0 = int(round(center_x - layer_width / 2))
        y0 = int(round(center_y - layer_height / 2))

    layer_crop, paste_position = crop_to_canvas(layer_image, x0, y0, canvas_size)
    if layer_crop is None:
        return None

    layer_canvas = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    layer_canvas.alpha_composite(layer_crop, paste_position)
    return apply_layer_mask(layer_canvas, layer)


def get_blend_mode_name(layer):
    blend_mode = str(getattr(layer, "blend_mode", "normal"))
    return blend_mode.split(".")[-1].lower()


def alpha_composite_multiply(base, overlay):
    multiplied_rgb = ImageChops.multiply(base.convert("RGB"), overlay.convert("RGB"))
    multiplied = multiplied_rgb.convert("RGBA")
    multiplied.putalpha(overlay.getchannel("A"))
    return Image.alpha_composite(base, multiplied)


def flatten_layered_file(layered_file, target_smart_object_layer=None):
    canvas_size = (int(layered_file.width), int(layered_file.height))
    canvas = Image.new("RGBA", canvas_size, (255, 255, 255, 0))
    warnings = []
    flat_layers = get_flat_layers(layered_file)
    target_index = -1
    target_mask = None
    if target_smart_object_layer is not None:
        try:
            target_index = flat_layers.index(target_smart_object_layer)
            target_mask = get_mask_signature(target_smart_object_layer)
        except ValueError:
            target_index = -1

    for layer_index in range(len(flat_layers) - 1, -1, -1):
        layer = flat_layers[layer_index]
        if not bool(getattr(layer, "is_visible", True)):
            continue

        layer_render = get_layer_render(layer)
        if layer_render is None:
            warnings.append(
                f"图层 {getattr(layer, 'name', '')} ({type(layer).__name__}) 没有可合成像素，已跳过"
            )
            continue

        layer_image, bounds = layer_render
        if should_skip_same_mask_white_cover(
            layer,
            layer_image,
            layer_index,
            target_smart_object_layer,
            target_index,
            target_mask,
        ):
            warnings.append(
                f"图层 {getattr(layer, 'name', '')} 是同蒙版纯白覆盖层，已跳过以避免盖住插画"
            )
            continue

        layer_canvas = paste_layer_on_canvas(layer_image, layer, canvas_size, bounds)
        if layer_canvas is None:
            continue

        blend_mode = get_blend_mode_name(layer)
        if blend_mode == "normal":
            canvas = Image.alpha_composite(canvas, layer_canvas)
        elif blend_mode == "multiply":
            canvas = alpha_composite_multiply(canvas, layer_canvas)
        else:
            warnings.append(
                f"图层 {getattr(layer, 'name', '')} 的混合模式 {blend_mode} 暂按 normal 合成"
            )
            canvas = Image.alpha_composite(canvas, layer_canvas)

    background = Image.new("RGB", canvas_size, "white")
    background.paste(canvas.convert("RGB"), mask=canvas.getchannel("A"))
    return background, warnings


def save_flattened_image(layered_file, output_path, target_smart_object_layer=None):
    image, warnings = flatten_layered_file(layered_file, target_smart_object_layer)
    output_format = output_path.suffix.lower().lstrip(".")

    if output_format in {"jpg", "jpeg"}:
        image.save(
            output_path,
            "JPEG",
            quality=constants.PHOTOSHOPAPI_JPEG_QUALITY,
            optimize=True,
        )
    else:
        image.save(output_path, "PNG", optimize=True)

    for warning in sorted(set(warnings)):
        print(f"PhotoshopAPI/Pillow 合成提示: {warning}")


def render_template_with_photoshopapi(psd_file, image_file, output_folder):
    psd_path = Path(psd_file).resolve()
    image_path = Path(image_file).resolve()
    output_dir = Path(output_folder)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_format = normalize_output_format(constants.PHOTOSHOPAPI_OUTPUT_FORMAT)
    output_path = output_dir / f"{image_path.stem}_{psd_path.stem}.{output_format}"

    layered_file = psapi.LayeredFile.read(psd_path)
    smart_object_layer = find_smart_object_layer(
        layered_file,
        constants.PHOTOSHOPAPI_SMART_OBJECT_LAYER,
    )
    smart_object_layer.replace(str(image_path), link_externally=False)

    save_flattened_image(layered_file, output_path, smart_object_layer)
    return output_path


def is_primary_template(psd_filename, material):
    lower_name = psd_filename.lower()
    return lower_name in {f"{material.lower()}_1.psd", "1.psd"}


def process_psd_and_images(psd_folder, back_picture_folder, output_folder, channel):
    """
    遍历 PSD 文件夹和图片文件夹，使用 PhotoshopAPI 替换智能对象，再用 Pillow 保存位图。
    """
    material = os.path.basename(psd_folder)
    generated_files = []

    for psd_filename in sorted(os.listdir(psd_folder)):
        if not psd_filename.lower().endswith(PSD_EXTENSIONS):
            continue

        psd_path = os.path.join(psd_folder, psd_filename)

        for image_filename in sorted(os.listdir(back_picture_folder)):
            if not image_filename.lower().endswith(IMAGE_EXTENSIONS):
                continue

            image_path = os.path.join(back_picture_folder, image_filename)
            try:
                output_path = render_template_with_photoshopapi(
                    psd_path,
                    image_path,
                    output_folder,
                )
            except RuntimeError as e:
                print(f"跳过模板 {psd_filename}: PhotoshopAPI 无法替换智能对象，错误信息: {e}")
                continue

            generated_files.append(output_path)
            print(f"文件保存路径为 {output_path}")

            if not is_primary_template(psd_filename, material):
                continue

            if channel == "shopify":
                seo_output_folder = constants.SHOPIFY_IMAGES_WAITING_FOR_SEO
            elif channel == "xhs":
                seo_output_folder = constants.XHS_IMAGES_WAITING_FOR_SEO
            else:
                continue

            try:
                seo_output_path = render_template_with_photoshopapi(
                    psd_path,
                    image_path,
                    seo_output_folder,
                )
            except RuntimeError as e:
                print(f"跳过 SEO 图片 {psd_filename}: PhotoshopAPI 无法替换智能对象，错误信息: {e}")
                continue

            generated_files.append(seo_output_path)
            print(f"SEO 待生成图片保存路径为 {seo_output_path}")

    return generated_files
