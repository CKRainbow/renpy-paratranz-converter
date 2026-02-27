[English](README.md) | [简体中文](README_zh-CN.md)

# Ren'Py to Paratranz Converter

一个独立的 Python 脚本，用于将 Ren'Py 翻译文件 (`.rpy`) 转换为兼容 Paratranz 的 JSON 文件，并将翻译后的 JSON 文件合并回 `.rpy` 格式。

## 功能特点

- **无 Ren'Py 依赖**：作为独立的 Python 脚本运行。
- **保留目录结构**：在提取和合并时保持原始目录结构不变。
- **支持两种格式**：同时处理对话块 (Type 1) 和字符串块 (Type 2)。
- **保留上下文**：提取并恢复上下文注释（例如 `# game/script.rpy:10`），帮助翻译人员并维护文件结构。
- **双向转换**：提取为 JSON -> 编辑 JSON -> 合并回 RPY。

## 使用方法

### 1. 提取 RPY 为 JSON

从包含 `.rpy` 文件的目录中提取翻译，并在输出目录中生成相应的 `.json` 文件。

```bash
python rpy_converter.py extract <rpy_dir> <json_dir>
```

**示例：**
```bash
python rpy_converter.py extract ./game/tl/schinese ./json_out
```

### 2. 将 JSON 合并为 RPY

从目录中读取翻译好的 `.json` 文件，并在输出目录中生成新的 `.rpy` 文件。您可以选择指定 `--language_id`（默认值为 `schinese`）。

```bash
python rpy_converter.py merge <json_dir> <rpy_dir> [--language_id LANGUAGE_ID]
```

**示例：**
```bash
python rpy_converter.py merge ./json_out ./rpy_out --language_id schinese
```

## JSON 格式

生成的 JSON 文件与 Paratranz 兼容，并遵循以下结构：

```json
[
  {
    "key": "start_a1b2c3d4",
    "original": "Hello, world.",
    "translation": "你好，世界。",
    "context": "type:dialogue|||game/script.rpy:10|||e \"Hello, world.\""
  },
  {
    "key": "game/script.rpy:20_New Game",
    "original": "New Game",
    "translation": "新游戏",
    "context": "type:string|||game/script.rpy:20"
  }
]
```

- `key`：翻译的唯一标识符。对于对话，它是标签（label）。对于字符串，它是上下文和原始字符串的组合，以确保其唯一性。
- `original`：要翻译的原始文本。
- `translation`：翻译后的文本。
- `context`：内部使用的字符串，用于存储块类型（`dialogue` 或 `string`）、原始文件/行号注释以及原始文本行（用于对话），使用 `|||` 作为分隔符。