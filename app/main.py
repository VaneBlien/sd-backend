"""
FastAPI 应用入口
提供 SD 图片生成 API
"""

import time
import torch
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.models.schemas import (
    GenerateRequest,
    GenerateResponse,
    HealthResponse,
)
from app.services.generator import StableDiffusionGenerator

# ========== 全局状态 ==========

generator: StableDiffusionGenerator | None = None

# 内存限流：记录请求时间戳
_request_timestamps: list[float] = []


# ========== 辅助函数 ==========

def check_rate_limit() -> bool:
    """检查是否超过每分钟请求限制"""
    if settings.rate_limit_per_minute <= 0:
        return True  # 0 表示不限流

    now = time.time()
    # 清理过期记录（1 分钟前）
    cutoff = now - 60
    while _request_timestamps and _request_timestamps[0] < cutoff:
        _request_timestamps.pop(0)

    if len(_request_timestamps) >= settings.rate_limit_per_minute:
        return False

    _request_timestamps.append(now)
    return True


def verify_api_key(request: Request) -> None:
    """验证 API Key"""
    if not settings.api_key:
        return  # 未配置则不验证

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "code": "AUTH_FAILED",
                    "message": "缺少 Authorization 请求头",
                },
            },
        )

    token = auth_header[7:]
    if token != settings.api_key:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "code": "AUTH_FAILED",
                    "message": "API Key 无效",
                },
            },
        )


# ========== 应用生命周期 ==========

@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时加载模型，关闭时释放"""
    global generator

    print("=" * 50)
    print("SD Backend 启动中...")
    print(f"设备: {settings.device}")
    print(f"模型路径: {settings.model_path}")
    print("=" * 50)

    generator = StableDiffusionGenerator()
    try:
        generator.load_model()
        print("服务就绪，模型已加载 ✅")
    except Exception as e:
        print(f"模型加载失败: {e}")
        print("服务将以无模型模式运行，生成接口不可用")

    yield

    if generator:
        generator.unload_model()
        print("服务已关闭")


# ========== 创建应用 ==========

app = FastAPI(
    title="SD Image Generation API",
    description="Stable Diffusion 图片生成服务 — 对接 WordPress 插件 sd-wordpress-plugin",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS：允许所有来源（生产环境应限制为 WordPress 域名）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== 全局异常处理 ==========

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP 异常 → 统一 JSON 格式"""
    return JSONResponse(status_code=exc.status_code, content=exc.detail)


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """未知异常 → 500"""
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": str(exc),
            },
        },
    )


# ========== API 端点 ==========

@app.get("/")
async def root():
    """服务信息"""
    return {
        "service": "SD Image Generation API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    return HealthResponse(
        status="ok",
        model_loaded=generator.model_loaded if generator else False,
        device=settings.device,
    )


@app.post("/api/v1/generate", response_model=GenerateResponse)
async def generate_image(request_data: GenerateRequest, request: Request):
    """
    生成图片

    接收提示词和参数，返回 base64 编码的 PNG 图片。
    与 WordPress 插件 sd-wordpress-plugin 的 FastAPI 模式对齐。
    """
    global generator

    # 鉴权
    verify_api_key(request)

    # 限流
    if not check_rate_limit():
        raise HTTPException(
            status_code=429,
            detail={
                "success": False,
                "error": {
                    "code": "RATE_LIMITED",
                    "message": f"请求太频繁，每分钟最多 {settings.rate_limit_per_minute} 次",
                },
            },
        )

    # 检查模型
    if generator is None or not generator.model_loaded:
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "error": {
                    "code": "MODEL_NOT_LOADED",
                    "message": "模型尚未加载",
                },
            },
        )

    # 生成
    try:
        result = generator.generate(request_data)
        return GenerateResponse(**result)

    except torch.cuda.OutOfMemoryError:
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "CUDA_OUT_OF_MEMORY",
                    "message": "显存不足，请降低分辨率或步数后重试",
                },
            },
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "GENERATION_FAILED",
                    "message": str(e),
                },
            },
        )