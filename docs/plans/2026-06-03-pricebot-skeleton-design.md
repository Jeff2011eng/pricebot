# PriceBot Task 1 Skeleton Design

## 目标

在 /Users/jeff/Desktop/python/pricebot 下提供可安装运行的 Python 包骨架，包含 Typer CLI 与 FastAPI demo（health + 静态页），并用 pytest 验证可导入。

## 结构

- pyproject.toml 使用 setuptools 构建
- Python 包为 pricebot/
- CLI：pricebot.cli 中导出 Typer app，并通过 project.scripts 暴露 pricebot 命令
- Web：pricebot.web.app 中导出 FastAPI app，提供 /api/health 与 /（返回静态 index.html），并挂载 /static
- 测试：tests/test_imports.py 仅验证可导入
