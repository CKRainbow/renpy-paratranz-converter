import json
import re
import argparse
from pathlib import Path


def extract_string(text):
    """
    Matches a double-quoted string, capturing the content inside.
    Handles escaped quotes \" and escaped backslashes \\
    """
    match = re.search(r'"((?:[^"\\]|\\.)*)"', text)
    if match:
        return match.group(1)
    return None


def parse_rpy(filepath):
    data = []
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i]

        # Check for strings block
        # Example: translate schinese strings:
        if line.lstrip().startswith("translate ") and line.strip().endswith("strings:"):
            i += 1
            while i < len(lines):
                s_line = lines[i]
                s_stripped = s_line.strip()

                if s_line.lstrip().startswith("translate "):
                    i -= 1  # Backtrack
                    break

                # Look for context comment before 'old'
                context = ""
                if s_stripped.startswith("#") and not s_stripped.startswith("# TODO"):
                    context = s_stripped[1:].strip()

                if s_stripped.startswith("old "):
                    original = extract_string(s_stripped)

                    # Look backwards for context if not found immediately before
                    if not context:
                        k = i - 1
                        while k >= 0:
                            prev_line = lines[k].strip()
                            if (
                                prev_line.startswith("old ")
                                or prev_line.startswith("new ")
                                or prev_line.startswith("translate ")
                            ):
                                break
                            if prev_line.startswith("#") and not prev_line.startswith(
                                "# TODO"
                            ):
                                context = prev_line[1:].strip()
                                break
                            k -= 1

                    # Look for new
                    j = i + 1
                    found_new = False
                    while j < len(lines):
                        n_line = lines[j]
                        n_stripped = n_line.strip()
                        if n_stripped.startswith("new "):
                            translation = extract_string(n_stripped)
                            if original is not None:
                                base_ctx = context if context else ""
                                item = {
                                    "key": f"{context}_{original}"
                                    if context
                                    else original,
                                    "original": original,
                                    "translation": translation,
                                    "context": f"type:string|||{base_ctx}",
                                }
                                data.append(item)
                            i = j  # Advance main loop
                            found_new = True
                            break
                        if n_line.lstrip().startswith(
                            "translate "
                        ) or n_stripped.startswith("old "):
                            break
                        j += 1
                    if not found_new:
                        # If we didn't find 'new', just continue from next line
                        pass
                i += 1
            continue

        # Check for dialogue block
        # Example: translate schinese start_a1b2c3d4:
        match = re.match(r"^\s*translate\s+\w+\s+([^:]+):", line)
        if (
            match
            and not line.strip().endswith("strings:")
            and not line.strip().endswith("python:")
        ):
            label = match.group(1)
            original_text = ""
            translation_text = ""
            context = ""
            whole_line = ""

            # Look backwards for context
            k = i - 1
            while k >= 0:
                prev_line = lines[k].strip()
                if prev_line.startswith("translate "):
                    break
                if prev_line.startswith("#") and not prev_line.startswith("# TODO"):
                    context = prev_line[1:].strip()
                    break
                k -= 1

            i += 1
            while i < len(lines):
                d_line = lines[i]
                d_stripped = d_line.strip()

                if d_line.lstrip().startswith("translate "):
                    i -= 1
                    break

                # Heuristic for original: commented line with quotes
                if d_stripped.startswith("#") and '"' in d_stripped:
                    extracted = extract_string(d_stripped)
                    if extracted:
                        original_text = extracted
                        whole_line = d_stripped[1:].strip()

                # Heuristic for translation: non-commented line with quotes
                elif '"' in d_stripped and not d_stripped.startswith("#"):
                    extracted = extract_string(d_stripped)
                    if extracted:
                        translation_text = extracted

                i += 1

            if translation_text:
                item = {
                    "key": label,
                    "original": original_text if original_text else translation_text,
                    "translation": translation_text,
                }
                if context:
                    item["context"] = (
                        "type:dialogue" + "|||" + context + "|||" + whole_line
                    )
                data.append(item)
            continue

        i += 1
    return data


def extract_rpy_to_json(rpy_dir, json_dir):
    """
    Extracts translations from RPY files in rpy_dir to JSON files in json_dir.
    """
    print(f"Extracting from {rpy_dir} to {json_dir}...")

    rpy_dir_path = Path(rpy_dir)
    json_dir_path = Path(json_dir)

    count = 0
    for rpy_path in rpy_dir_path.rglob("*.rpy"):
        rel_path = rpy_path.relative_to(rpy_dir_path)
        json_path = json_dir_path / rel_path.with_suffix(".json")

        try:
            data = parse_rpy(rpy_path)
            if data:
                json_path.parent.mkdir(parents=True, exist_ok=True)
                with open(json_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print(f"Generated {json_path} ({len(data)} items)")
                count += 1
        except Exception as e:
            print(f"Error processing {rpy_path}: {e}")

    print(f"Extraction complete. Processed {count} files.")


def merge_json_to_rpy(json_dir, rpy_dir, language_id):
    """
    Generates RPY files in rpy_dir from JSON files in json_dir.
    """
    print(f"Generating RPY files from {json_dir} to {rpy_dir}...")

    json_dir_path = Path(json_dir)
    rpy_dir_path = Path(rpy_dir)

    count = 0
    for json_path in json_dir_path.rglob("*.json"):
        rel_path = json_path.relative_to(json_dir_path)
        rpy_path = rpy_dir_path / rel_path.with_suffix(".rpy")

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            rpy_path.parent.mkdir(parents=True, exist_ok=True)

            with open(rpy_path, "w", encoding="utf-8") as f:
                # Group by type (dialogue vs strings)
                dialogues = []
                strings = []

                for item in data:
                    ctx = item.get("context", "")
                    if ctx.startswith("type:string"):
                        strings.append(item)
                    elif ctx.startswith("type:dialogue"):
                        dialogues.append(item)
                    else:
                        raise Exception(f"Unknown type: {ctx}")

                # Write dialogues
                for item in dialogues:
                    ctx = item.get("context", "")
                    parts = ctx.split("|||")
                    if len(parts) < 3:
                        raise Exception(f"Invalid context: {ctx}")
                    base_ctx = parts[1]
                    whole_line = parts[2]

                    if base_ctx:
                        f.write(f"# {base_ctx}\n")
                    f.write(f"translate {language_id} {item['key']}:\n\n")

                    translation = whole_line.replace(
                        f'"{item["original"]}"', f'"{item["translation"]}"'
                    )
                    f.write(f"    # {whole_line}\n")
                    f.write(f"    {translation}\n\n")

                # Write strings
                if strings:
                    f.write(f"translate {language_id} strings:\n\n")
                    for item in strings:
                        ctx = item.get("context", "")
                        parts = ctx.split("|||", 1)
                        if len(parts) < 2:
                            raise Exception(f"Invalid context: {ctx}")
                        base_ctx = parts[1]

                        if base_ctx:
                            f.write(f"    # {base_ctx}\n")
                        f.write(f'    old "{item["original"]}"\n')
                        f.write(f'    new "{item["translation"]}"\n\n')

            print(f"Generated {rpy_path}")
            count += 1

        except Exception as e:
            print(f"Error processing {json_path}: {e}")

    print(f"Generation complete. Created {count} files.")


def main():
    parser = argparse.ArgumentParser(description="Ren'Py to Paratranz Converter")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Extract command
    extract_parser = subparsers.add_parser("extract", help="Extract RPY to JSON")
    extract_parser.add_argument("rpy_dir", help="Directory containing RPY files")
    extract_parser.add_argument("json_dir", help="Directory to save JSON files")

    # Merge command
    merge_parser = subparsers.add_parser("merge", help="Merge JSON back to RPY")
    merge_parser.add_argument("json_dir", help="Directory containing JSON files")
    merge_parser.add_argument(
        "rpy_dir", help="Directory containing RPY files to update"
    )
    merge_parser.add_argument(
        "--language_id", help="Language ID to use for translations", default="schinese"
    )

    args = parser.parse_args()

    if args.command == "extract":
        extract_rpy_to_json(args.rpy_dir, args.json_dir)
    elif args.command == "merge":
        merge_json_to_rpy(args.json_dir, args.rpy_dir, args.language_id)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
