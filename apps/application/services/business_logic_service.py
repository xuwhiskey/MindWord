"""
业务逻辑工作流节点执行工具

目前前端已经有以下几个“业务逻辑类”节点：
- 判断器（condition-node）
- 指定回复（reply-node）
- 变量赋值（variable-assign-node）
- 表单收集（form-node）

本文件提供一组纯函数，专门负责**解析这些节点配置并在运行时执行它们的逻辑**。
真正的工作流执行器可以在 ChatService 或单独的 workflow runtime 中按需调用这些函数。

统一约定：
- work_flow: 完整的工作流配置 dict（包含 nodes / edges）
- context:   运行时上下文字典，用 “节点名.字段名” 作为 key，例如：
    {
        "start-node.question": "原始用户问题",
        "search-knowledge-node.data": [...],
        "form-node.form_data": {...}
    }
- 节点引用字段（NodeCascader）在前端是一个数组，例如 ["start-node", "question"]，
  这里统一转换为 "start-node.question" 去 context 中取值。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


# ====================== 通用工具 ======================


def _path_to_key(path: List[str]) -> str:
    """将 NodeCascader 的路径数组转换为统一的 context key."""
    return ".".join(path) if isinstance(path, list) else str(path)


def _get_from_context(context: Dict[str, Any], path: List[str]) -> Any:
    """根据 NodeCascader 路径，从 context 中安全地读取值."""
    key = _path_to_key(path)
    return context.get(key)


def _set_to_context(context: Dict[str, Any], path: List[str], value: Any) -> None:
    """根据 NodeCascader 路径，将值写入 context."""
    key = _path_to_key(path)
    context[key] = value


# ====================== 判断器（condition-node） ======================

@dataclass
class ConditionResult:
    """判断器执行结果."""

    matched: bool
    branch_type: str  # "IF" / "ELSE IF n" / "ELSE"
    branch_index: int


def _compare_value(left: Any, op: str, right: Any) -> bool:
    """根据前端 compareList 定义的运算符，执行比较逻辑."""
    # 归一化为字符串进行部分比较
    if op in {"contain", "not_contain"}:
        ls = "" if left is None else str(left)
        rs = "" if right is None else str(right)
        if op == "contain":
            return rs in ls
        return rs not in ls

    # 判空 / 布尔
    if op == "is_null":
        return left is None or left == "" or left == []
    if op == "is_not_null":
        return not (left is None or left == "" or left == [])
    if op == "is_true":
        return bool(left) is True
    if op == "is_not_true":
        return bool(left) is False

    # 尝试转为数字进行比较
    def to_number(v: Any) -> Optional[float]:
        try:
            return float(v)
        except Exception:
            return None

    if op in {"eq", "ge", "gt", "le", "lt"}:
        ln = to_number(left)
        rn = to_number(right)
        if ln is None or rn is None:
            return False
        if op == "eq":
            return ln == rn
        if op == "ge":
            return ln >= rn
        if op == "gt":
            return ln > rn
        if op == "le":
            return ln <= rn
        if op == "lt":
            return ln < rn

    # 长度比较
    if op.startswith("len_"):
        lv = 0 if left is None else len(str(left))
        rn = to_number(right)
        if rn is None:
            return False
        if op == "len_eq":
            return lv == rn
        if op == "len_ge":
            return lv >= rn
        if op == "len_gt":
            return lv > rn
        if op == "len_le":
            return lv <= rn
        if op == "len_lt":
            return lv < rn

    # 未识别的运算符，默认不匹配
    return False


def run_condition_node(node_data: Dict[str, Any], context: Dict[str, Any]) -> ConditionResult:
    """
    执行判断器节点（condition-node）的逻辑，返回命中的分支信息。

    前端结构（简化）：
    node_data = {
        "branch": [
            {   # IF 分支
                "conditions": [
                    {
                        "field": ["start-node", "question"],
                        "compare": "contain",
                        "value": "报错",
                    },
                    ...
                ],
                "type": "IF",
                "condition": "and" / "or",
                "id": "...",
            },
            {   # ELSE 分支
                "conditions": [],
                "type": "ELSE",
                ...
            },
        ]
    }
    """
    branch_list: List[Dict[str, Any]] = node_data.get("branch") or []
    if not branch_list:
        return ConditionResult(matched=False, branch_type="", branch_index=-1)

    # 先处理 IF / ELSE IF 分支
    for idx, branch in enumerate(branch_list):
        b_type = branch.get("type", "")
        conditions: List[Dict[str, Any]] = branch.get("conditions") or []
        if not conditions:
            continue

        logic = branch.get("condition", "and").lower()  # "and" / "or"
        results: List[bool] = []
        for cond in conditions:
            field_path = cond.get("field") or []
            compare_op = cond.get("compare") or ""
            value = cond.get("value")

            left = _get_from_context(context, field_path)
            res = _compare_value(left, compare_op, value)
            results.append(res)

        if not results:
            continue

        branch_match = all(results) if logic == "and" else any(results)
        if branch_match:
            return ConditionResult(matched=True, branch_type=b_type, branch_index=idx)

    # 若没有任何有条件的分支命中，则尝试 ELSE 分支
    for idx, branch in enumerate(branch_list):
        if branch.get("type") == "ELSE":
            return ConditionResult(matched=True, branch_type="ELSE", branch_index=idx)

    # 没有 ELSE 或者结构异常
    return ConditionResult(matched=False, branch_type="", branch_index=-1)


# ====================== 指定回复（reply-node） ======================

@dataclass
class ReplyResult:
    """指定回复节点的执行结果."""

    content: str
    is_result: bool


def _substitute_template(content: str, context: Dict[str, Any]) -> str:
    """
    替换模板变量 {{key}} 为 context 中对应的值。
    支持格式：{{start-node.question}}、{{global.time}} 等。
    """
    import re

    def replacer(match: Any) -> str:
        key = match.group(1).strip()
        val = context.get(key)
        if val is not None:
            return str(val)
        return match.group(0)  # 未找到则保留原始占位符

    return re.sub(r'\{\{(.+?)\}\}', replacer, content)


def run_reply_node(node_data: Dict[str, Any], context: Dict[str, Any]) -> ReplyResult:
    """
    执行指定回复节点（reply-node）的逻辑。

    node_data 结构（简化）：
    {
        "reply_type": "content" / "referencing",
        "content": "...",            # 当 reply_type = content 时使用
        "fields": ["search-knowledge-node", "data"],  # 当 reply_type = referencing 时使用
        "is_result": true,
    }
    """
    reply_type = node_data.get("reply_type", "content")
    is_result = bool(node_data.get("is_result", True))

    if reply_type == "referencing":
        path = node_data.get("fields") or []
        val = _get_from_context(context, path)
        # 尝试字符串化
        if val is None:
            content = ""
        elif isinstance(val, str):
            content = val
        else:
            # 对象/列表等，转为 JSON 风格字符串
            try:
                import json

                content = json.dumps(val, ensure_ascii=False, indent=2)
            except Exception:
                content = str(val)
    else:
        content = node_data.get("content") or ""

    # 替换模板变量 {{key}}
    if content:
        content = _substitute_template(content, context)

    return ReplyResult(content=content, is_result=is_result)


# ====================== 变量赋值（variable-assign-node） ======================

def run_variable_assign_node(node_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行变量赋值节点（variable-assign-node），将结果写回 context。

    node_data 结构（简化）：
    {
        "variable_list": [
            {
                "fields": ["start-node", "question"],  # 目标变量路径
                "source": "custom" / "referencing",
                "type": "string" / "num" / "json",
                "value": "xxx",             # 当 source=custom 时使用
                "reference": ["node", "field"],  # 当 source=referencing 时使用
                "name": "变量显示名" (可选),
            },
            ...
        ]
    }

    返回更新后的 context（原地修改也会生效）。
    """
    var_list: List[Dict[str, Any]] = node_data.get("variable_list") or []

    for item in var_list:
        target_path = item.get("fields") or []
        source = item.get("source", "custom")
        v_type = item.get("type", "string")

        if source == "referencing":
            ref_path = item.get("reference") or []
            raw_val = _get_from_context(context, ref_path)
        else:
            raw_val = item.get("value")

        # 按类型做基本转换
        if v_type == "num":
            try:
                value = float(raw_val)
            except Exception:
                value = 0
        elif v_type == "json":
            if isinstance(raw_val, (dict, list)):
                value = raw_val
            else:
                try:
                    import json

                    value = json.loads(raw_val) if raw_val else {}
                except Exception:
                    value = {}
        else:
            value = "" if raw_val is None else str(raw_val)

        _set_to_context(context, target_path, value)

    return context


# ====================== 表单收集（form-node） ======================

@dataclass
class FormNodeResult:
    """
    表单收集节点执行结果：
    - form_data: 按字段名聚合后的结构化数据
    - formatted_text: 根据 form_content_format 渲染出的文本
    """

    form_data: Dict[str, Any]
    formatted_text: str


def run_form_node(node_data: Dict[str, Any], context: Dict[str, Any]) -> FormNodeResult:
    """
    执行表单收集节点（form-node）。

    前端 node_data 结构（简化）：
    {
        "form_field_list": [
            {
                "field": "username",
                "label": "用户名",
                "input_type": "...",
                "default_value": "...",
                ...
            },
            ...
        ],
        "form_content_format": "表单如下：\\n{{form}}\\n谢谢。"
    }

    设计约定：
    - 运行时 context 中，实际用户填写的表单值可以先按照
      "form-node.field" 或 "form-node.form_data.username" 的方式存入；
      这里我们只负责根据 node_data 的定义聚合到一个 dict，再用模板渲染。
    - 模板里支持两个占位：
        - {{form}}   : 整个 form_data 的 JSON 字符串
        - {{field}}  : 每个具体字段（例如 {{username}}）
    """
    form_fields: List[Dict[str, Any]] = node_data.get("form_field_list") or []
    fmt: str = node_data.get("form_content_format") or "{{form}}"

    form_data: Dict[str, Any] = {}

    # 1. 先从 context 中尝试读取每个字段的实际值；若没有，就落回 default_value
    for f in form_fields:
        field_name = f.get("field")
        if not field_name:
            continue

        # 约定：context key 采用 "<当前节点id>.<field>" 或 "form-node.form_data.<field>"
        # 这里只提供一个通用的回退逻辑：先找任何以 ".<field>" 结尾的 key
        value = None
        suffix = f".{field_name}"
        for k, v in context.items():
            if isinstance(k, str) and k.endswith(suffix):
                value = v
                break

        if value is None:
            value = f.get("default_value")

        form_data[field_name] = value

    # 2. 根据模板渲染
    try:
        import json

        form_json = json.dumps(form_data, ensure_ascii=False, indent=2)
    except Exception:
        form_json = str(form_data)

    formatted = fmt.replace("{{form}}", form_json)

    # 支持 {{field}} 形式的简单替换
    for name, val in form_data.items():
        placeholder = "{{" + name + "}}"
        formatted = formatted.replace(placeholder, "" if val is None else str(val))

    return FormNodeResult(form_data=form_data, formatted_text=formatted)


__all__ = [
    # condition-node
    "ConditionResult",
    "run_condition_node",
    # reply-node
    "ReplyResult",
    "run_reply_node",
    # variable-assign-node
    "run_variable_assign_node",
    # form-node
    "FormNodeResult",
    "run_form_node",
]

