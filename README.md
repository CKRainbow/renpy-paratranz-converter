[English](README.md) | [简体中文](README_zh-CN.md)

# Ren'Py to Paratranz Converter

A standalone Python script to convert Ren'Py translation files (`.rpy`) to Paratranz compatible JSON files, and merge the translated JSON files back into `.rpy` format.

## Features

- **No Ren'Py Dependency**: Runs as a standalone Python script.
- **Directory Structure Preservation**: Maintains the original directory structure when extracting and merging.
- **Supports Both Formats**: Handles both Dialogue blocks (Type 1) and Strings blocks (Type 2).
- **Context Preservation**: Extracts and restores context comments (e.g., `# game/script.rpy:10`) to help translators and maintain file structure.
- **Round-trip Capability**: Extract to JSON -> Edit JSON -> Merge back to RPY.

## Usage

### 1. Extract RPY to JSON

Extracts translations from a directory containing `.rpy` files and generates corresponding `.json` files in the output directory.

```bash
python rpy_converter.py extract <rpy_dir> <json_dir>
```

**Example:**
```bash
python rpy_converter.py extract ./game/tl/schinese ./json_out
```

### 2. Merge JSON to RPY

Reads translated `.json` files from a directory and generates new `.rpy` files in the output directory. You can optionally specify the `--language_id` (defaults to `schinese`).

```bash
python rpy_converter.py merge <json_dir> <rpy_dir> [--language_id LANGUAGE_ID]
```

**Example:**
```bash
python rpy_converter.py merge ./json_out ./rpy_out --language_id schinese
```

## JSON Format

The generated JSON files are compatible with Paratranz and follow this structure:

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

- `key`: A unique identifier for the translation. For dialogues, it's the label. For strings, it's a combination of context and the original string to ensure uniqueness.
- `original`: The original text to be translated.
- `translation`: The translated text.
- `context`: Internal string used to store the block type (`dialogue` or `string`), the original file/line comment, and the raw text line (for dialogues), separated by `|||`.