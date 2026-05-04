"""
Stable Diffusion 推理服务
封装 diffusers 管道：加载模型 → 执行推理 → 返回结果
"""

import time
import torch
from PIL import Image
from diffusers import StableDiffusionPipeline

from app.config import settings
from app.models.schemas import GenerateRequest
from app.utils import image_utils


class StableDiffusionGenerator:
    """Stable Diffusion 图片生成器"""

    def __init__(self):
        self.pipe: StableDiffusionPipeline | None = None
        self.current_model: str = ""
        self.model_loaded: bool = False

    # ========== 模型管理 ==========

    def load_model(self) -> None:
        """加载模型到显存/内存"""
        print(f"[Generator] 加载模型: {settings.model_path}")

        start_time = time.time()

        # 确定精度
        if settings.device == "cpu":
            dtype = torch.float32
            print("[Generator] CPU 模式，使用 float32")
        elif settings.torch_dtype == "float16":
            dtype = torch.float16
        else:
            dtype = torch.float32

        # 加载管道
        self.pipe = StableDiffusionPipeline.from_single_file(
            settings.model_path,
            torch_dtype=dtype,
            use_safetensors=settings.use_safetensors,
        )

        # 移动到目标设备
        self.pipe = self.pipe.to(settings.device)

        # GPU 专属优化
        if settings.device == "cuda":
            if settings.use_xformers:
                try:
                    self.pipe.enable_xformers_memory_efficient_attention()
                    print("[Generator] xformers 已启用")
                except Exception as e:
                    print(f"[Generator] xformers 启用失败: {e}")

            if settings.enable_vae_slicing:
                self.pipe.enable_vae_slicing()
                print("[Generator] VAE 切片已启用")

            if settings.enable_vae_tiling:
                self.pipe.enable_vae_tiling()
                print("[Generator] VAE 分块已启用")

        self.model_loaded = True
        self.current_model = settings.model_path

        elapsed = time.time() - start_time
        print(f"[Generator] 模型加载完成，耗时 {elapsed:.1f} 秒")

    def unload_model(self) -> None:
        """释放模型，清空显存"""
        if self.pipe is not None:
            del self.pipe
            self.pipe = None
            self.model_loaded = False

            if settings.device == "cuda":
                torch.cuda.empty_cache()

            print("[Generator] 模型已卸载")

    # ========== 推理 ==========

    def generate(self, request: GenerateRequest) -> dict:
        """
        执行图片生成

        Args:
            request: 已验证的生成请求

        Returns:
            dict: {
                "image": {"format", "data", "width", "height"},
                "metadata": {"seed", "model", "generation_time", "parameters"}
            }

        Raises:
            RuntimeError: 模型未加载
            torch.cuda.OutOfMemoryError: 显存不足
        """
        if not self.model_loaded or self.pipe is None:
            raise RuntimeError("模型尚未加载，请先调用 load_model()")

        # 处理种子
        seed = request.seed
        if seed == -1:
            seed = torch.seed()
        generator = torch.Generator(device=settings.device).manual_seed(seed)

        # 对齐尺寸
        width = (request.width // 8) * 8
        height = (request.height // 8) * 8

        print(
            f"[Generator] 开始生成: "
            f"'{request.prompt[:60]}...' "
            f"{width}x{height} "
            f"steps={request.num_inference_steps}"
        )

        start_time = time.time()

        # 执行推理
        with torch.inference_mode():
            result = self.pipe(
                prompt=request.prompt,
                negative_prompt=request.negative_prompt or None,
                width=width,
                height=height,
                num_inference_steps=request.num_inference_steps,
                guidance_scale=request.guidance_scale,
                generator=generator,
            )

        generation_time = time.time() - start_time

        # 提取生成的图片
        image: Image.Image = result.images[0]

        # 编码为 base64
        base64_data = image_utils.pil_to_base64(image)

        print(
            f"[Generator] 生成完成: "
            f"{generation_time:.1f}秒, "
            f"种子={seed}, "
            f"base64长度={len(base64_data)}"
        )

        # 组装返回结果
        return {
            "image": {
                "format": "png",
                "data": base64_data,
                "width": width,
                "height": height,
            },
            "metadata": {
                "seed": seed,
                "model": settings.model_path,
                "generation_time": round(generation_time, 2),
                "parameters": {
                    "prompt": request.prompt,
                    "negative_prompt": request.negative_prompt,
                    "width": width,
                    "height": height,
                    "steps": request.num_inference_steps,
                    "guidance_scale": request.guidance_scale,
                },
            },
        }