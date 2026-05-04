好的，把所有环境配置整合成一份文档，下次重开镜像照着做一遍就通。

---

## 📄 docs/ENV_SETUP.md

```markdown
# AutoDL 环境配置指南（SD Backend）

## 镜像选择

| 配置项 | 选择 |
|--------|------|
| 镜像 | Ubuntu 22.04 + Miniconda |
| Python | 3.10（conda 新建） |
| GPU | RTX 2080 Ti 及以上 |
| 显存 | ≥ 11GB |

---

## 一键环境搭建

以下命令按顺序执行，**不要用 venv，直接用 conda**。

### 1. 创建 Python 3.10 环境

```bash
conda create -n sd python=3.10 -y
conda activate sd
```

### 2. 安装 PyTorch（CUDA 11.8 版本）

> ⚠️ AutoDL 驱动最高支持 CUDA 12.0，用 cu118 最稳，不要用 cu121

```bash
pip install torch==2.4.1+cu118 torchvision==0.19.1+cu118 torchaudio==2.4.1+cu118 \
  --index-url https://download.pytorch.org/whl/cu118
```

### 3. 安装 xformers（版本必须和 torch 匹配）

```bash
pip install xformers==0.0.27.post2+cu118 \
  --index-url https://download.pytorch.org/whl/cu118
```

### 4. 验证 CUDA

```bash
python -c "import torch; print(f'torch={torch.__version__}'); print(f'CUDA={torch.cuda.is_available()}')"
```

预期输出：
```
torch=2.4.1+cu118
CUDA=True
```

### 5. 安装其余依赖（国内镜像加速）

```bash
pip install fastapi uvicorn pydantic pydantic-settings python-dotenv \
  diffusers==0.25.0 transformers==4.36.0 accelerate safetensors pillow \
  -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 6. 配置 HuggingFace 镜像

```bash
# 写入环境变量（每次启动前执行）
export HF_ENDPOINT=https://hf-mirror.com

# 永久写入（可选）
echo 'export HF_ENDPOINT=https://hf-mirror.com' >> ~/.bashrc
```

### 7. 创建 .env

```bash
cat > .env << 'EOF'
SD_DEVICE=cuda
SD_TORCH_DTYPE=float16
SD_USE_XFORMERS=true
SD_ENABLE_VAE_SLICING=true
SD_ENABLE_VAE_TILING=true
SD_API_KEY=
SD_MODEL_PATH=./models/dreamshaper_8.safetensors
SD_HOST=0.0.0.0
SD_PORT=8000
EOF
```

### 8. 下载模型

```bash
mkdir -p models
wget -P models/ https://huggingface.co/Lykon/DreamShaper/resolve/main/DreamShaper_8_pruned.safetensors
```

### 9. 启动

```bash
HF_ENDPOINT=https://hf-mirror.com python run.py
```

成功标志：
```
[Generator] 模型加载完成，耗时 XX 秒
服务就绪，模型已加载 ✅
INFO:     Uvicorn running on http://0.0.0.0:8000
```

---

## 版本锁死清单

| 包 | 版本 | 原因 |
|----|------|------|
| python | 3.10 | 3.13 不兼容大部分 AI 库 |
| torch | 2.4.1+cu118 | 驱动最高支持 CUDA 12.0 |
| torchvision | 0.19.1+cu118 | 匹配 torch 2.4 |
| torchaudio | 2.4.1+cu118 | 匹配 torch 2.4 |
| xformers | 0.0.27.post2+cu118 | 匹配 torch 2.4 |
| diffusers | 0.25.0 | 与 transformers 4.36 兼容 |
| transformers | 4.36.0 | 与 diffusers 0.25 兼容 |

**这些版本是一个经过验证的稳定组合，不要升级任何一项，否则连锁报错。**

---

## 常见报错速查

| 报错 | 原因 | 解决 |
|------|------|------|
| `PyTorch >= 2.4 is required but found 2.3.1` | torch 版本太旧 | 重装 torch 2.4.1 |
| `CUDA initialization: driver too old` | cu121 不兼容 | 降级到 cu118 |
| `CLIPTextModel has no attribute text_model` | transformers 太新 | 降级到 4.36.0 |
| `Cannot assign requested address` | 连不上 HuggingFace | `export HF_ENDPOINT=https://hf-mirror.com` |
| `xformers requires torch==2.3.1` | xformers 和 torch 版本不匹配 | 用 0.0.27.post2+cu118 |

---

## 快速重启清单（重开实例后）

```bash
conda activate sd
export HF_ENDPOINT=https://hf-mirror.com
cd /root/sd-backend
HF_ENDPOINT=https://hf-mirror.com python run.py
```
```

---

这份文档保存到 `docs/ENV_SETUP.md`。下次重开实例，选 Python 3.10 + conda，照着做，10 分钟就能起来。