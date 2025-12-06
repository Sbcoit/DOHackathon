# Product Images

This directory contains product images organized by product type.

## Folder Structure

- `iphone/` - Images for iPhone products
- `macbook/` - Images for MacBook products  
- `airpods/` - Images for AirPods products

## Usage

When adding images:
1. Place the image file in the appropriate product folder
2. Name the file descriptively (e.g., `iphone-15-pro-max-256gb.jpg`)
3. Update the `image_url` in `backend/api/mini_ebay.py` to reference the image

Example image URL format:
- `/static/images/products/iphone/iphone-15-pro-max-256gb.jpg`
- `/static/images/products/macbook/macbook-pro-14-m3.jpg`
- `/static/images/products/airpods/airpods-pro-2nd-gen.jpg`

## Supported Image Formats

- JPEG (.jpg, .jpeg)
- PNG (.png)
- WebP (.webp)

