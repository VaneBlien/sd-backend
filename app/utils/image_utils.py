"""
图片处理工具
PIL Image ↔ base64 编码互转
"""

import base64
import io
from PIL import Image


def pil_to_base64(image: Image.Image, format: str = "PNG") -> str:
    """
    将 PIL Image 编码为纯 base64 字符串

    注意：返回的是纯 base64 数据，不含 "data:image/png;base64," 前缀。
    这是 WordPress 插件 class-api-proxy.php 中 parse_response() 所期望的格式。

    Args:
        image: PIL Image 对象
        format: 图片格式，默认 PNG

    Returns:
        str: base64 编码字符串
    """
    buffer = io.BytesIO()
    image.save(buffer, format=format)
    img_bytes = buffer.getvalue()
    return base64.b64encode(img_bytes).decode("utf-8")


def base64_to_pil(data: str) -> Image.Image:
    """
    将 base64 字符串解码为 PIL Image

    兼容两种格式：
    - 纯 base64: "iVBORw0KGgo..."
    - 带前缀: "data:image/png;base64,iVBORw0KGgo..."

    Args:
        data: base64 编码的图片数据

    Returns:
        Image: PIL Image 对象
    """
    # 去掉可能的 data:image/xxx;base64 前缀
    if "," in data:
        data = data.split(",")[1]

    img_bytes = base64.b64decode(data)
    buffer = io.BytesIO(img_bytes)
    return Image.open(buffer)


def validate_dimensions(width: int, height: int) -> tuple[int, int]:
    """
    校验并调整尺寸

    - 限制在 256 ~ 2048 范围内
    - 向下对齐到 8 的倍数

    Args:
        width: 原始宽度
        height: 原始高度

    Returns:
        tuple: (调整后的宽度, 调整后的高度)
    """
    width = max(256, min(2048, width))
    height = max(256, min(2048, height))
    width = (width // 8) * 8
    height = (height // 8) * 8
    return width, height