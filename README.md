# DeepSeekChat API 客户端文档

## 概述
`DeepSeekChat` 是一个用于与 DeepSeek API 交互的 Python 客户端类，支持聊天对话、函数调用等功能。它简化了 API 调用过程，提供了历史对话管理、温度控制等高级功能。

## 文件结构
```python
dschat.py
├── 常量定义
│   ├── DS_TYPE_MAP
│   ├── MODELS
│   ├── API_URL
│   └── TEMPERATURE_MAPPING
│
├── 函数
│   └── get_openapi_type(py_type)
│
└── DeepSeekChat 类
    ├── __init__(api_key, history, model, system, task_type, temperature, jsonout, functions)
    ├── send_message(content)
    ├── tool_callback(json_data)
    └── _call(functions)
```

## 常量定义

### `DS_TYPE_MAP`
Python 类型到 OpenAPI 类型的映射：
```python
DS_TYPE_MAP = {
    str: "string",
    float: "number",
    int: "integer",
    bool: "boolean",
    dict: "object",
    list: "array",
}
```

### `MODELS`
支持的模型列表：
```python
MODELS = ['deepseek-chat', 'deepseek-reasoner']
```

### `API_URL`
DeepSeek API 端点：
```python
API_URL = 'https://api.deepseek.com/chat/completions'
```

### `TEMPERATURE_MAPPING`
任务类型与温度值的映射：
```python
TEMPERATURE_MAPPING = {
    "代码生成/数学解题": 0.0,
    "数据抽取/分析": 1.0,
    "通用对话": 1.3,
    "翻译": 1.3,
    "创意类写作/诗歌创作": 1.5
}
```

---

## 函数说明

### `get_openapi_type(py_type)`
将 Python 类型转换为 OpenAPI 兼容的类型字符串

**参数**:
- `py_type` (type): Python 类型

**返回值**:
- `str`: OpenAPI 类型字符串

**异常**:
- `TypeException`: 当遇到不支持的联合类型(Union)或未映射的类型时抛出

**示例**:
```python
get_openapi_type(str)  # 返回 "string"
get_openapi_type(int)  # 返回 "integer"
```

---

## DeepSeekChat 类

### `__init__(api_key, history=None, model=MODELS[0], system='', task_type="通用对话", temperature=None, jsonout=False, functions=None)`
初始化聊天实例

**参数**:
| 参数名 | 类型 | 默认值 | 描述 |
|--------|------|--------|------|
| `api_key` | str | - | **必需** API 密钥 |
| `history` | List[Dict] | `None` | 历史消息记录 |
| `model` | str | `MODELS[0]` | 使用的模型名称 |
| `system` | str | `''` | 系统提示消息 |
| `task_type` | str | `"通用对话"` | 任务类型，用于自动设置温度值 |
| `temperature` | float | `None` | 手动设置的温度值（优先级高于 task_type） |
| `jsonout` | bool | `False` | 是否要求 API 返回 JSON 格式响应 |
| `functions` | List[Callable] | `None` | 可调用的函数列表，用于函数调用 |

**初始化过程**:
1. 验证 API 密钥
2. 设置请求头
3. 确定温度值（手动设置优先，否则使用任务类型映射）
4. 添加系统消息（如果历史中没有）
5. 构建初始请求负载(payload)
6. 处理函数调用配置（如果提供了 functions）

**异常**:
- `ValueError`: 当缺少 API 密钥时抛出

---

### `send_message(content)`
发送消息并获取回复

**参数**:
- `content` (str): 要发送的消息内容

**返回值**:
- 成功时: `(ai_message, json_data)` 元组
  - `ai_message`: AI 回复的消息字典
  - `json_data`: 完整的 API 响应 JSON
- 失败时: `(None, error_dict)` 元组
  - `error_dict`: 包含错误信息的字典

**处理流程**:
1. 添加用户消息到历史记录
2. 发送 API 请求
3. 调用 `tool_callback` 处理响应
4. 返回处理结果

**异常处理**:
- 发生错误时回滚最后一条用户消息
- 返回包含错误信息的字典

---

### `tool_callback(json_data)`
处理 API 响应，处理函数调用（递归）

**参数**:
- `json_data` (dict): API 响应 JSON

**返回值**:
- 与 `send_message` 相同的返回值格式

**处理流程**:
1. 检查响应中是否包含函数调用(`tool_calls`)
2. 如果没有函数调用，直接返回 AI 消息
3. 如果有函数调用：
   - 遍历每个函数调用
   - 执行对应的函数
   - 将函数结果添加到历史记录
   - 重新发送请求获取后续响应
   - 递归调用自身处理新响应

**注意**: 这是一个内部方法，但用户需要了解其功能

---

### `_call(functions)`
将 Python 函数列表转换为 DeepSeek 函数调用格式

**参数**:
- `functions` (List[Callable]): 函数列表

**返回值**:
- List[Dict]: DeepSeek 函数调用格式的描述列表

**处理流程**:
1. 遍历每个函数
2. 提取函数签名和文档字符串
3. 构建参数描述：
   - 类型映射
   - 默认值处理
   - 必需参数标记
4. 返回符合 DeepSeek API 要求的函数描述

---

## 使用示例

### 基本使用
```python
from dschat import DeepSeekChat

api_key = "your_api_key_here"
chat = DeepSeekChat(api_key, system="你是一个有用的助手")

response, data = chat.send_message("你好，介绍一下你自己")
print(response['content'])
```

### 使用函数调用
```python
from dschat import DeepSeekChat

# 定义函数
def get_weather(city: str) -> str:
    """获取指定城市的天气信息"""
    # 实际实现会调用天气API
    return f"{city}的天气是晴朗的，25℃"

api_key = "your_api_key_here"
chat = DeepSeekChat(api_key, functions=[get_weather])

response, data = chat.send_message("北京今天天气如何？")
print(response['content'])  # 输出: 北京的天气是晴朗的，25℃
```

### 设置任务类型和温度
```python
chat = DeepSeekChat(
    api_key,
    task_type="代码生成/数学解题",
    system="你是一个编程助手"
)

response, _ = chat.send_message("用Python实现快速排序")
```

### 获取JSON格式响应
```python
chat = DeepSeekChat(api_key, jsonout=True)
response, _ = chat.send_message("返回一个包含姓名、年龄和邮箱的JSON对象")
print(response['content'])  # 输出: {"name": "...", "age": ..., "email": "..."}
```

---

## 注意事项
1. **函数调用要求**：
   - 函数必须有类型注解
   - 推荐添加文档字符串（作为函数描述）
   - 不支持联合类型(Union)

2. **错误处理**：
   - API 错误会返回包含错误信息的字典
   - 类型错误会抛出 `TypeException`

3. **递归调用**：
   - 当使用函数调用时，可能会发生多次API调用（递归处理）
   - 注意API调用次数和成本

4. **温度控制**：
   - 建议使用任务类型自动设置温度
   - 需要精确控制时可手动设置 temperature 参数

5. **历史管理**：
   - 历史记录会自动维护
   - 错误时会回滚最后一条用户消息

---

## 异常说明

| 异常类型 | 触发条件 | 处理建议 |
|----------|----------|----------|
| `ValueError` | 缺少 API 密钥 | 提供有效的 API 密钥 |
| `TypeException` | 不支持的函数参数类型 | 检查函数参数类型注解 |
| `requests.RequestException` | 网络请求问题 | 检查网络连接和API端点 |
| `ValueError` (来自 requests) | HTTP 错误响应 | 检查API响应状态码和错误信息 |