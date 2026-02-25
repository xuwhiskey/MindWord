"""
技能加载器：解析 SKILL.md 文件，返回技能元数据和指令内容。

SKILL.md 格式:
---
name: 技能名称
emoji: 🌤️
description: 技能描述
requires: [依赖工具列表]
---

Markdown 正文（工具使用指南，指导 AI 生成可执行命令）
"""

from pathlib import Path
from typing import Dict, List, Optional

import yaml


BUILTIN_DIR = Path(__file__).parent / "builtin"


def _parse_skill_md(skill_dir: Path) -> Optional[Dict]:
    """解析单个技能目录下的 SKILL.md，返回技能元数据 + body。"""
    md_path = skill_dir / "SKILL.md"
    if not md_path.is_file():
        return None

    try:
        text = md_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None

    # 解析 YAML frontmatter
    if not text.startswith("---"):
        return None

    parts = text.split("---", 2)
    if len(parts) < 3:
        return None

    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return None

    body = parts[2].strip()
    skill_id = skill_dir.name

    return {
        "id": skill_id,
        "name": meta.get("name", skill_id),
        "emoji": meta.get("emoji", ""),
        "description": meta.get("description", ""),
        "requires": meta.get("requires", []),
        "body": body,
    }


def list_available_skills() -> List[Dict]:
    """扫描 builtin/ 目录，返回所有技能的元数据（不含 body）。"""
    skills: List[Dict] = []
    if not BUILTIN_DIR.is_dir():
        return skills

    for child in sorted(BUILTIN_DIR.iterdir()):
        if not child.is_dir():
            continue
        parsed = _parse_skill_md(child)
        if parsed:
            skills.append({
                "id": parsed["id"],
                "name": parsed["name"],
                "emoji": parsed["emoji"],
                "description": parsed["description"],
                "requires": parsed["requires"],
            })
    return skills


def load_skills_instructions(enabled_ids: List[str]) -> str:
    """根据启用的技能 ID 列表，拼合所有技能的工具使用指南。"""
    if not enabled_ids:
        return ""

    if not BUILTIN_DIR.is_dir():
        return ""

    sections: List[str] = []
    for skill_id in enabled_ids:
        skill_dir = BUILTIN_DIR / skill_id
        parsed = _parse_skill_md(skill_dir)
        if parsed and parsed["body"]:
            header = f"## {parsed['emoji']} {parsed['name']}"
            sections.append(f"{header}\n\n{parsed['body']}")

    if not sections:
        return ""

    return "\n\n---\n\n".join(sections)


def get_all_skills_summary(enabled_ids: Optional[List[str]] = None) -> str:
    """返回技能概要（ID + 名称 + 描述 + 示例），用于 agent 模式规划。

    Args:
        enabled_ids: 如果提供且非空，仅返回指定 ID 的技能；否则返回全部。
    """
    if not BUILTIN_DIR.is_dir():
        return ""

    items: List[str] = []
    for child in sorted(BUILTIN_DIR.iterdir()):
        if not child.is_dir():
            continue
        # 过滤：如果指定了 enabled_ids，仅包含在列表中的技能
        if enabled_ids and child.name not in enabled_ids:
            continue
        parsed = _parse_skill_md(child)
        if not parsed:
            continue

        # 提取示例行（以 "- 用户" 开头的行）
        examples = []
        for line in parsed["body"].split("\n"):
            stripped = line.strip()
            if stripped.startswith("- 用户"):
                examples.append(stripped)
                if len(examples) >= 2:
                    break

        entry = f"- **{parsed['id']}** ({parsed['emoji']} {parsed['name']}): {parsed['description']}"
        if examples:
            entry += "\n" + "\n".join(f"  {e}" for e in examples)
        items.append(entry)

    return "\n".join(items)


def get_all_skill_ids() -> List[str]:
    """返回所有可用技能的 ID 列表。"""
    if not BUILTIN_DIR.is_dir():
        return []
    ids = []
    for child in sorted(BUILTIN_DIR.iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            ids.append(child.name)
    return ids
