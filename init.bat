@echo off
chcp 65001 >nul
echo ============================================
echo   SD Backend - 项目初始化
echo ============================================
echo.

REM 创建目录结构
echo [创建目录结构...]
mkdir app 2>nul
mkdir app\models 2>nul
mkdir app\services 2>nul
mkdir app\utils 2>nul
mkdir models 2>nul
mkdir outputs 2>nul
mkdir docs 2>nul

REM ========== Python 包 __init__.py ==========
echo [创建 Python 包文件...]
type nul > app\__init__.py
type nul > app\models\__init__.py
type nul > app\services\__init__.py
type nul > app\utils\__init__.py

REM ========== 核心代码文件 ==========
echo [创建核心代码文件...]
type nul > app\config.py
type nul > app\main.py
type nul > app\models\schemas.py
type nul > app\services\generator.py
type nul > app\utils\image_utils.py
type nul > run.py

REM ========== 配置文件 ==========
echo [创建配置文件...]
type nul > requirements.txt
type nul > .env.example
type nul > .gitignore

REM ========== 文档文件 ==========
echo [创建文档文件...]
type nul > docs\README.md
type nul > docs\DEPLOY.md
type nul > docs\API.md
type nul > docs\ARCHITECTURE.md

REM ========== 完成 ==========
echo.
echo ✓ 后端项目骨架已创建完成！
echo.
echo 目录结构:
tree /F /A
echo.
echo 文件已创建在 F:\python\sd-backend\
echo 接下来逐文件填充代码即可。
echo.
pause