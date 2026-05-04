"""
配置管理
使用 pydantic-settings 读取环境变量和 .env 文件
所有模块通过 from app.config import settings 获取配置
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    全局配置类
    
    每个配置项都可以通过环境变量覆盖，前缀为 SD_
    例如: SD_API_KEY=xxx 会覆盖 api_key
    """

    # ========== API 安全 ==========
    api_key: str = ""
    # 如果设置了，客户端必须在请求头中携带
    # Authorization: Bearer <api_key>

    # ========== 模型配置 ==========
    model_path: str = "./models/dreamshaper_8.safetensors"
    # 模型文件路径，支持 .safetensors 格式

    model_type: str = "sd_1.5"
    # 模型类型: sd_1.5 | sd_xl | sdxl_turbo
    # 目前仅支持 sd_1.5，后续可扩展

    # ========== 推理默认值 ==========
    default_width: int = 512
    default_height: int = 512
    default_steps: int = 20
    default_guidance_scale: float = 7.0

    max_width: int = 2048
    max_height: int = 2048
    max_steps: int = 100

    # ========== 性能配置 ==========
    device: str = "cuda"
    # 运行设备: cuda | cpu
    # 本地测试可改为 cpu，生产环境用 cuda

    torch_dtype: str = "float16"
    # 推理精度: float16 | float32
    # float16 显存占用减半，生成质量几乎无差别

    use_xformers: bool = True
    # 是否启用 xformers 内存优化
    # CPU 模式下自动关闭

    use_safetensors: bool = True
    # 是否使用 safetensors 格式加载模型
    # safetensors 比 ckpt 更安全（不含可执行代码）

    enable_vae_slicing: bool = True
    # VAE 切片，降低显存占用
    # 批次处理多张图时效果明显

    enable_vae_tiling: bool = True
    # VAE 分块，大图生成时降低显存

    # ========== 限流 ==========
    rate_limit_per_minute: int = 10
    # 每分钟最多请求次数
    # 设为 0 表示不限流

    # ========== 服务 ==========
    host: str = "0.0.0.0"
    # 监听地址，0.0.0.0 表示接受所有来源

    port: int = 8000
    # 监听端口

    class Config:
        """
        Pydantic 配置
        """
        env_file = ".env"
        # 自动读取项目根目录的 .env 文件

        env_prefix = "SD_"
        # 环境变量前缀
        # 例如: SD_DEVICE=cpu 会覆盖 device 字段


# 全局单例，其他模块直接导入使用
settings = Settings()