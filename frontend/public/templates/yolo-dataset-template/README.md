YOLO Dataset Template

Use this template for dataset uploads in Model Factory.

Required structure:

- `data.yaml` or `data.yml`
- `images/train/`
- `images/val/`
- `labels/train/`
- `labels/val/`

How to use:

1. Put training images into `images/train/`
2. Put validation images into `images/val/`
3. Put YOLO `.txt` label files into `labels/train/` and `labels/val/`
4. Keep image file names and label file names aligned
5. Update class names in `classes.txt`
6. Update `names` in `data.yaml`
7. Zip the dataset root folder contents and upload the zip file

YOLO label format:

Each label file contains one object per line:

`class_id x_center y_center width height`

Example:

`0 0.5125 0.4333 0.2250 0.3000`

Notes:

- Coordinates must be normalized to `0~1`
- `class_id` starts from `0`
- Supported image types in the current backend include `.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp`
- The current platform upload flow expects a single compressed archive
