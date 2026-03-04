"""
Other workflow node runtime helpers.

主要实现「其他」类工作流节点的后端执行逻辑：
- MCP 调用节点（mcp-node）
- 文档内容提取节点（document-extract-node）——使用 langchain 做内容加载与切分
- 自定义工具节点（tool-node / tool-lib-node）

说明：
- 和 `business_logic_service.py` 一样，这里只实现“如何解析节点配置、如何组织入参 / 出参”。
- 真正的工作流引擎可以在 ChatService 或独立 runtime 中按需调用这些函数，并将结果写回统一的 context。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Callable, Optional, Tuple, Union


# ====================== 通用工具 ======================


def _path_to_key(path: List[str]) -> str:
    """将 NodeCascader 路径数组转换为统一的 context key."""
    return ".".join(path) if isinstance(path, list) else str(path)


def _get_from_context(context: Dict[str, Any], path: List[str]) -> Any:
    """根据 NodeCascader 路径，从 context 中安全地读取值."""
    key = _path_to_key(path)
    return context.get(key)


def _resolve_references_in_params(params: Any, context: Dict[str, Any]) -> Any:
    """
    在参数结构中递归解析 NodeCascader 引用：
    - 若某个值是形如 ['node-id', 'field'] 的字符串数组，且 context 中存在对应 key，则替换为实际值；
    - 其余结构保持不变。
    """

    if isinstance(params, list):
        # 1) 纯字符串数组且能在 context 中找到 -> 视为 NodeCascader 路径
        if params and all(isinstance(x, str) for x in params):
            key = _path_to_key(params)
            if key in context:
                return context[key]
        # 2) 否则递归处理每一项
        return [_resolve_references_in_params(v, context) for v in params]

    if isinstance(params, dict):
        return {k: _resolve_references_in_params(v, context) for k, v in params.items()}

    return params


# ====================== MCP 调用节点（mcp-node） ======================

@dataclass
class McpNodeConfig:
    """解析后的 MCP 节点配置."""

    servers_config: Dict[str, Any]  # 从 mcp_servers JSON 解析出的 server 列表
    server_name: str                # 选中的 server 名称（前端 mcp_server）
    tool_name: str                  # 选中的 tool 名称（前端 mcp_tool）
    tool_args: Dict[str, Any]       # 解析引用后的参数字典
    is_result: bool                 # 是否作为最终结果返回


def parse_mcp_node_config(node_data: Dict[str, Any], context: Dict[str, Any]) -> McpNodeConfig:
    """
    从 mcp-node 的 node_data 中解析出可直接用于调用 MCP 工具的配置。

    前端 node_data 关键字段（见 src/workflow/nodes/mcp-node/index.vue）：
    - mcp_servers: 文本框中维护的 JSON 字符串，形如：
        {
          "math": {
            "url": "your_server",
            "transport": "sse"
          }
        }
    - mcp_tools:   通过 applicationApi.getMcpTools(...) 拉取到的工具列表（仅前端使用）
    - mcp_tool:    当前选中的 tool 名称
    - mcp_server:  当前选中的 server 名称
    - tool_params: 动态表单收集的参数：
        - 如果 args_schema 是嵌套结构：{ "parent": { "child": ... } }
          则 tool_params 形如 { "parent": { "child": value } }
        - 否则：tool_params 形如 { "param": value }
      其中 value 可能是：
        - 直接值（custom 模式）
        - NodeCascader 路径数组（referencing 模式），需要到 context 里解析。
    """
    import json

    raw_servers = node_data.get("mcp_servers") or ""
    try:
        servers_config = json.loads(raw_servers) if raw_servers else {}
    except Exception:
        servers_config = {}

    server_name = node_data.get("mcp_server") or ""
    tool_name = node_data.get("mcp_tool") or ""
    is_result = bool(node_data.get("is_result", True))

    raw_params = node_data.get("tool_params") or {}
    tool_args = _resolve_references_in_params(raw_params, context)

    return McpNodeConfig(
        servers_config=servers_config,
        server_name=server_name,
        tool_name=tool_name,
        tool_args=tool_args,
        is_result=is_result,
    )


def run_mcp_node(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    executor: Callable[[Dict[str, Any], str, str, Dict[str, Any]], Any],
) -> Tuple[Any, McpNodeConfig]:
    """
    执行 MCP 调用节点：
    - 先用 parse_mcp_node_config 解析配置并解析所有引用
    - 再调用外部传入的 executor(server_config, server_name, tool_name, tool_args) 来真正执行 MCP 工具

    executor 由上层注入，例如：

        def executor(servers, server_name, tool_name, args):
            server_cfg = servers.get(server_name, {})
            # 在这里使用你已有的 MCP 客户端 / SDK 调用远程工具
            ...

    返回：(result, config)
    - result: executor 的返回值（可以是任意类型）
    - config: 解析后的 McpNodeConfig，便于上层调试 / 记录
    """
    config = parse_mcp_node_config(node_data, context)
    result = executor(config.servers_config, config.server_name, config.tool_name, config.tool_args)
    return result, config


# ====================== 文档内容提取节点（document-extract-node） ======================

@dataclass
class DocumentExtractResult:
    """文档内容提取的结果."""

    content: str            # 合并后的全文内容
    chunks: List[str]       # 切分后的段落列表


def run_document_extract_node(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    base_dir: Optional[str] = None,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> DocumentExtractResult:
    """
    执行文档内容提取节点（document-extract-node），使用 langchain 读取并切分文档。

    前端 node_data 结构（见 src/workflow/nodes/document-extract-node/index.vue）：
    {
        "document_list": ["start-node", "document"]
    }

    约定：
    - context 中，对应 key（例如 "start-node.document"）的值可以是：
        - 单个文件路径字符串
        - 多个文件路径组成的列表
    - 这里使用 langchain 的 UnstructuredFileLoader 进行加载，
      若未安装 langchain 或加载失败，会尽量降级并返回空结果。
    """
    doc_path_ref: List[str] = node_data.get("document_list") or []
    doc_value = _get_from_context(context, doc_path_ref)

    # 如果值已经是纯文本内容（由上游预提取），直接使用，无需再加载文件
    if isinstance(doc_value, str) and doc_value.strip():
        # 判断是否为文件路径（包含扩展名且路径存在）还是已提取的文本
        from pathlib import Path as _P
        is_likely_path = (
            "\n" not in doc_value[:200]
            and len(doc_value) < 500
            and any(doc_value.rstrip().endswith(ext) for ext in ('.txt', '.pdf', '.docx', '.xlsx', '.csv', '.md', '.html'))
        )
        if not is_likely_path:
            # 已经是提取后的文本内容，直接切分
            try:
                try:
                    from langchain_text_splitter import RecursiveCharacterTextSplitter
                except Exception:
                    from langchain.text_splitter import RecursiveCharacterTextSplitter  # type: ignore
                splitter = RecursiveCharacterTextSplitter(
                    chunk_size=chunk_size, chunk_overlap=chunk_overlap, length_function=len,
                )
                chunks = splitter.split_text(doc_value)
            except Exception:
                chunks = [doc_value]
            return DocumentExtractResult(content=doc_value, chunks=chunks)

    # 归一化为路径列表
    if isinstance(doc_value, str):
        paths = [doc_value]
    elif isinstance(doc_value, list):
        # 允许嵌套结构，比如 [{"path": "..."}]
        tmp: List[str] = []
        for item in doc_value:
            if isinstance(item, str):
                tmp.append(item)
            elif isinstance(item, dict) and "path" in item:
                tmp.append(str(item["path"]))
        paths = tmp
    else:
        paths = []

    if not paths:
        return DocumentExtractResult(content="", chunks=[])

    texts: List[str] = []

    try:
        from pathlib import Path

        # 使用 langchain 的通用 Loader
        try:
            from langchain_community.document_loaders import UnstructuredFileLoader
        except Exception:
            try:
                # 旧版本 langchain
                from langchain.document_loaders import UnstructuredFileLoader  # type: ignore
            except Exception:
                UnstructuredFileLoader = None  # type: ignore

        for p in paths:
            full_path = Path(base_dir, p).as_posix() if base_dir and not Path(p).is_absolute() else p
            if UnstructuredFileLoader is None:
                # Fallback：直接尝试读文本文件
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        texts.append(f.read())
                except Exception:
                    continue
            else:
                try:
                    loader = UnstructuredFileLoader(full_path)
                    docs = loader.load()
                    for d in docs:
                        if getattr(d, "page_content", None):
                            texts.append(d.page_content)
                except Exception as e:
                    print(f"⚠️ [DocumentExtractNode] 加载文档失败: {full_path}, error={e}")
                    continue

        full_text = "\n\n".join(texts)
        if not full_text:
            return DocumentExtractResult(content="", chunks=[])

        # 使用 langchain 的文本切分器
        try:
            try:
                from langchain_text_splitter import RecursiveCharacterTextSplitter  # >=0.1.0
            except Exception:
                from langchain.text_splitter import RecursiveCharacterTextSplitter  # type: ignore

            splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                length_function=len,
            )
            chunks = splitter.split_text(full_text)
        except Exception as e:
            print(f"⚠️ [DocumentExtractNode] 文本切分失败: {e}")
            chunks = [full_text]

        return DocumentExtractResult(content=full_text, chunks=chunks)
    except Exception as e:
        print(f"⚠️ [DocumentExtractNode] 文档内容提取失败: {e}")
        return DocumentExtractResult(content="", chunks=[])


# ====================== 自定义工具节点（tool / tool-lib） ======================

@dataclass
class ToolNodeConfig:
    """自定义工具节点配置."""

    tool_lib_id: Optional[str]
    tool_name: str
    args: Dict[str, Any]
    is_result: bool


def parse_tool_node_config(node_data: Dict[str, Any], context: Dict[str, Any]) -> ToolNodeConfig:
    """
    解析自定义工具节点（tool-node / tool-lib-node）的配置。

    支持两种格式：
    1) 前端拖入的工具库节点：tool_lib_id, input_field_list
    2) 旧格式：tool_name, tool_params
    """
    tool_lib_id = node_data.get("tool_lib_id") or ""
    input_field_list = node_data.get("input_field_list") or []

    if tool_lib_id:
        # 工具库节点：从 input_field_list 构建 args
        args = {}
        for item in input_field_list:
            name = item.get("name")
            if not name:
                continue
            val = item.get("value")
            if isinstance(val, list) and len(val) > 0 and all(isinstance(x, str) for x in val):
                # NodeCascader 引用路径
                key = _path_to_key(val)
                args[name] = context.get(key)
            else:
                args[name] = val
        tool_name = tool_lib_id
    else:
        tool_name = node_data.get("tool_name") or ""
        raw_params = node_data.get("tool_params") or {}
        args = _resolve_references_in_params(raw_params, context)

    is_result = bool(node_data.get("is_result", True))
    return ToolNodeConfig(tool_lib_id=tool_lib_id or None, tool_name=tool_name, args=args, is_result=is_result)


async def run_tool_node(
    node_data: Dict[str, Any],
    context: Dict[str, Any],
    tools: Dict[str, Callable[..., Any]],
) -> Tuple[Any, ToolNodeConfig]:
    """
    执行自定义工具节点。支持同步与异步工具：
    - tools 的值可以是同步 callable 或 async callable
    - 工具库节点以 tool_lib_id 为 key
    """
    config = parse_tool_node_config(node_data, context)
    key = config.tool_lib_id or config.tool_name
    func = tools.get(key)
    if not func:
        print(f"❌ [WORKFLOW][Tool] 工具执行器未找到: {key}. available_keys={list(tools.keys())}")
        raise ValueError(f"工具节点未找到对应的执行器: {key}")

    args = config.args if isinstance(config.args, dict) else {}
    import asyncio
    try:
        # 打印调用入参，便于排查上下文差异
        try:
            print(f"🔍 [WORKFLOW][Tool] 调用工具 {key}，入参: {args}")
        except Exception:
            # 防止打印失败中断执行
            pass

        if asyncio.iscoroutinefunction(func):
            result = await func(**args)
        else:
            result = func(**args)

        try:
            print(f"✅ [WORKFLOW][Tool] 工具 {key} 返回: {result}")
        except Exception:
            pass
        return result, config
    except Exception as e:
        # 捕获并打印工具执行异常，保留原始异常向上抛出
        try:
            print(f"❌ [WORKFLOW][Tool] 工具 {key} 执行异常: {e}")
        except Exception:
            pass
        raise


__all__ = [
    # MCP
    "McpNodeConfig",
    "parse_mcp_node_config",
    "run_mcp_node",
    # Document extract
    "DocumentExtractResult",
    "run_document_extract_node",
    # Custom tool
    "ToolNodeConfig",
    "parse_tool_node_config",
    "run_tool_node",
]

