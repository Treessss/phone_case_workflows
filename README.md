# Phone Case Workflows

> An automated production pipeline for phone case commerce teams: from raw artwork to PSD-template mockups, AI-written SEO copy, Shopify-ready CSVs, and uploaded product media.

Phone Case Workflows turns a pile of design assets into a structured product launch workflow. It standardizes image sizing, SKU naming, PhotoshopAPI-based PSD template rendering, WebP conversion, SEO metadata generation, Shopify file uploads, and bulk import sheet creation for phone case catalogs.

The project is designed for operators who need to move fast across creative production, merchandising, and ecommerce operations without manually repeating the same image and spreadsheet work every time a new collection drops.

## Highlights

- **End-to-end catalog flow**: raw material image -> normalized SKU image -> PSD template mockup -> WebP asset -> SEO copy -> Shopify CSV.
- **PhotoshopAPI rendering**: replaces smart object layers in PSD/PSB templates from Python, without JSX, AppleScript, or launching Adobe Photoshop.
- **AI SEO generation**: uses an OpenAI-compatible vision API to generate product names, descriptions, handles, meta titles, and meta descriptions.
- **Shopify upload support**: uploads product images via Shopify Admin GraphQL staged uploads.
- **Variant matrix generation**: expands a product into supported device models, case types, prices, compare-at prices, SKU naming, image mapping, and Google Shopping category fields.
- **Batch utilities**: resizing, renaming, WebP conversion, watermarking, duplicate URL cleanup, image variation generation, and background-removal helpers.
- **Secret-safe configuration**: production credentials are read from environment variables rather than committed to source control.

## Repository Structure

```text
.
├── main.py
├── requirements.txt
├── workflows
│   ├── common
│   │   └── constants.py
│   ├── config
│   │   └── setting.py
│   ├── images_processing
│   │   ├── process_images.py
│   │   ├── process_images_in_psd.py
│   │   ├── removebg.py
│   │   ├── rename_images.py
│   │   └── resize_images.py
│   ├── script
│   │   ├── add_watermark.py
│   │   ├── general.py
│   │   ├── image_deduplication_tool.py
│   │   ├── kontext.py
│   │   └── runninghub.py
│   ├── seo_content_generation
│   │   └── openai_generation.py
│   ├── shopify_api
│   │   ├── csv_to_shopify.py
│   │   └── upload_file.py
│   └── utils
│       └── image_utils.py
└── workflows/file
    └── product
```

Large local assets are intentionally excluded from Git:

- `workflows/file/image/`
- `workflows/file/psd/`
- `workflows/file/pth/`
- generated CSV/XLSX exports under `workflows/file/product/`
- Python caches, virtual environments, IDE files, and macOS metadata

## How The Pipeline Works

```mermaid
flowchart LR
    A["Raw artwork"] --> B["Resize and crop"]
    B --> C["Generate SKU filename"]
    C --> D["Replace PSD smart object with PhotoshopAPI"]
    D --> E["Render JPG mockups in Python"]
    E --> F["Convert to WebP"]
    D --> G["Send hero image to AI SEO generation"]
    G --> H["Append product_name CSV"]
    F --> I["Upload media to Shopify"]
    H --> J["Generate Shopify import CSV"]
    I --> J
```

## Requirements

- Python 3.10+
- PhotoshopAPI for PSD/PSB parsing and smart object replacement
- Pillow for flattened JPG/PNG mockup export
- Shopify Admin API credentials for uploading files
- OpenAI-compatible API credentials for SEO generation
- Optional: Segment Anything checkpoint for `removebg.py`
- Optional: RunningHub/Kontext credentials for image generation utilities

Install Python dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Create a local `.env` from the example file:

```bash
cp .env.example .env
```

Then fill the values you need:

```bash
OPENAI_API_KEY=your_openai_compatible_key
OPENAI_BASE_URL=https://api.chatanywhere.tech/v1

SHOPIFY_SHOP_URL=https://your-shop.myshopify.com
SHOPIFY_ACCESS_TOKEN=your_shopify_admin_token
SHOPIFY_IMAGE_URL_PREFIX=https://cdn.shopify.com/s/files/your-store/files/

RUNNINGHUB_API_KEY=optional_runninghub_key

PHOTOSHOPAPI_SMART_OBJECT_LAYER=插画#
PHOTOSHOPAPI_OUTPUT_FORMAT=jpg
PHOTOSHOPAPI_JPEG_QUALITY=95
```

The code reads configuration through environment variables in `workflows/config/setting.py`. Keep `.env` local and never commit real credentials.

`PHOTOSHOPAPI_SMART_OBJECT_LAYER` should match the PSD smart object layer that receives the artwork. The bundled templates use `插画#`. `PHOTOSHOPAPI_OUTPUT_FORMAT` supports `jpg`, `jpeg`, and `png`.

If your working asset directory is not the repository's `workflows/` directory, set:

```bash
PHONE_CASE_WORKFLOWS_PATH=/absolute/path/to/workflows
```

## Asset Layout

The default workflow expects local files in these folders:

```text
workflows/file/image/background_material_picture/unprocessed
workflows/file/image/background_material_picture/processed
workflows/file/image/images_jpg/unprocessed
workflows/file/image/images_jpg/processed
workflows/file/image/images_webp/not_uploaded
workflows/file/image/images_webp/uploaded
workflows/file/image/images_waiting_for_seo/shopify
workflows/file/psd/caseease/plastic
workflows/file/psd/caseease/silver
workflows/file/product
```

These folders can contain private or heavy production assets, so they are ignored by Git.

## PSD Template Compatibility

The renderer is built around PhotoshopAPI smart object replacement plus Pillow compositing. It supports the template features used by the current plastic and silver mockups:

- smart object artwork replacement for the `插画#` layer
- document-positioned layer masks
- normal and multiply blending
- basic text layers used in feature callout templates
- logo smart objects without cropping
- silver templates that contain same-mask white fill layers generated from unsupported Photoshop layer effects

Some Photoshop-only effects are not fully reproducible outside Photoshop. Templates that use Puppet Warp, Perspective Warp, or filter-based smart object warps can be read by PhotoshopAPI but may fail during smart object replacement. When that happens, the pipeline logs the template name and skips it instead of stopping the entire batch.

## Running The Main Workflow

After configuring credentials and placing assets in the expected folders:

```bash
python main.py
```

The default flow in `main.py` performs:

1. image resize/crop and SKU renaming
2. PhotoshopAPI template rendering
3. WebP conversion
4. AI SEO generation
5. Shopify media upload
6. duplicate product URL cleanup
7. Shopify import CSV generation

You can also call individual modules when you only need one stage:

```bash
python -m workflows.images_processing.resize_images
python -m workflows.script.add_watermark --help
python -m workflows.shopify_api.csv_to_shopify
```

## Shopify CSV Generation

`workflows/shopify_api/csv_to_shopify.py` builds import-ready rows with:

- product title, handle, body HTML, SEO title, and SEO description
- device model variants
- case type variants
- inventory and fulfillment defaults
- variant pricing and compare-at pricing
- image positions and CDN URLs
- Google Shopping product category metadata

The supported devices, case types, prices, and material prompts live in `workflows/common/constants.py`.

## Security Notes

This repository is prepared to be public-safe:

- API keys and Shopify tokens are loaded from environment variables.
- `.env` is ignored by Git.
- generated assets, PSDs, model weights, CSV exports, and image folders are ignored.
- local absolute paths have been replaced with defaults or environment-variable overrides.

If a real credential was ever stored in a previous local Git object, rotate that credential before publishing. Git history can retain deleted secrets.

## Development Checks

Run a basic syntax check:

```bash
find workflows -type f -name "*.py" -print0 | xargs -0 python3 -m py_compile
```

Run a quick secret scan before publishing:

```bash
rg -n "(api[_-]?key|secret|token|password|shpat_|sk-|AIza)" .
```

## Roadmap

- Add CLI entry points for each workflow stage.
- Add structured logging and dry-run mode for Shopify uploads.
- Add test fixtures for CSV generation.
- Add template manifests for PSD/material combinations.
- Add GitHub Actions checks for linting and secret scanning.
