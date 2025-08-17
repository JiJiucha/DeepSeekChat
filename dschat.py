import requests
import inspect
import json
from typing import Any, Callable, List, Dict, Union, get_origin, get_args

# 类型映射
DS_TYPE_MAP = {
    str: "string",
    float: "number",
    int: "integer",
    bool: "boolean",
    dict: "object",
    list: "array",
}

def get_openapi_type(py_type: type) -> str:
    """将Python类型转换为OpenAPI兼容的类型字符串"""
    # 联合类型
    if get_origin(py_type) is Union:
        raise TypeException('Unsupported type:Union types')
    
    # 处理基础类型
    typ=DS_TYPE_MAP.get(py_type,None)
    
    if typ==None:
        raise TypeException(f'Unsupported type:{typ.__class__.__name__}')
    return typ
# 常量使用全大写命名
MODELS = ['deepseek-chat', 'deepseek-reasoner']
API_URL = 'https://api.deepseek.com/chat/completions'

# 任务类型与温度值映射表
TEMPERATURE_MAPPING = {
    "代码生成/数学解题": 0.0,
    "数据抽取/分析": 1.0,
    "通用对话": 1.3,
    "翻译": 1.3,
    "创意类写作/诗歌创作": 1.5
}

class DeepSeekChat:
    """DeepSeek API 聊天客户端"""
    
    def __init__(self, api_key, history=None, model=MODELS[0], system='', 
                 task_type="通用对话", temperature=None,
                 jsonout=False,functions: List[Callable]=None):
        """
        初始化聊天实例
        
        :param api_key: API密钥
        :param history: 历史消息记录
        :param model: 使用的模型
        :param system: 系统提示
        :param task_type: 任务类型，用于自动设置温度值
        :param temperature: 手动设置的温度值（优先级高于task_type）
        """
        if not api_key:
            raise ValueError("API key is required")
        
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        self.model = model
        self.history = history or []
        
        
        # 设置温度值：手动设置优先，否则使用任务类型对应的温度
        if temperature is not None:
            self.temperature = temperature
        else:
            self.temperature = TEMPERATURE_MAPPING.get(
                task_type, 
                TEMPERATURE_MAPPING["通用对话"]  # 默认值
            )
        
        # 添加系统消息（如果不存在）
        if not any(msg['role'] == 'system' for msg in self.history):
            self.history.insert(0,{'role': 'system', 'content': system})
        payload = {
                "model": self.model,
                "messages": self.history,
                "max_tokens": 2048,
                "temperature": self.temperature,
                "stream": False
            }
        if jsonout:
            payload["response_format"]={
                "type":"json_object"
            }
        if functions:
            self.toolsmap={f.__name__:f for f in functions}
            payload['tools']=self._call(functions=functions)
        self.payload=payload
    def send_message(self, content):
        """发送消息并获取回复"""
        try:
            # 添加用户消息
            self.history.append({'role': 'user', 'content': content})
            self.payload['messages']=self.history
            
            # 发送请求并处理响应
            response = requests.post(
                API_URL,
                headers=self.headers,
                json=self.payload,
                timeout=100
            )
            response.raise_for_status()  # 自动处理HTTP错误
            
            json_data = response.json()
            return self.tool_callback(json_data)
            # 验证API响应结构
            if 'choices' not in json_data or not json_data['choices']:
                return None,json_data  # 返回原始数据用于调试
            
            
            
            ai_message = json_data['choices'][0]['message']
            
            tool_calls=ai_message.get('tool_calls')
            
            if tool_calls:
                tool_call=tool_calls[0]
                call_id=tool_call['id']
                function=tool_call['function']
                tool_callback(call_id=call_id,function=function)
            self.history.append(ai_message)
            return ai_message,json_data
        
        except (requests.RequestException, ValueError) as e:
            # 发生错误时回滚用户消息
            if self.history and self.history[-1]['role'] == 'user':
                self.history.pop()
            return None,{
                "error": str(e),
                "code":getattr(response, 'status_code', None) if 'response' in locals() else None,
                "response": getattr(response, 'text', None) if 'response' in locals() else None
            }
    # 重写这个函数，使其可以循环处理tool_call
    def tool_callback(self,json_data):
        """发送消息并获取回复"""
        try:
            if 'choices' not in json_data or not json_data['choices']:
                return None,json_data  # 返回原始数据用于调试
            ai_message = json_data['choices'][0]['message']
            
            tool_calls=ai_message.get('tool_calls')
            self.history.append(ai_message)
            if tool_calls:
                for tool_call in tool_calls:
                    call_id=tool_call['id']
                    function=tool_call['function']
                    fun_return=self.toolsmap[function['name']](**json.loads(function['arguments']))
                    #print(function,fun_return)
                    if isinstance(fun_return,list) or isinstance(fun_return, dict):
                        content=json.dumps(fun_return)
                    if isinstance(fun_return,bool):
                        content='true' if fun_return else 'false'
                    else:
                        content=str(fun_return)
                
                    self.history.append({'role': 'tool', 'tool_call_id': call_id,"content":content})
                self.payload['messages']=self.history
            
                # 发送请求并处理响应
                response = requests.post(
                    API_URL,
                    headers=self.headers,
                    json=self.payload,
                    timeout=100
                )
                response.raise_for_status()  # 自动处理HTTP错误
            
                json_data_ = response.json()
                return self.tool_callback(json_data_)
            else:
                
                return ai_message,json_data
            '''
            
            # 添加消息
            self.history.append({'role': 'tool', 'tool_call_id': call_id,"content":content})
            
            payload = {
                "model": self.model,
                "messages": self.history,
                "max_tokens": 2048,
                "temperature": self.temperature,
                "stream": False
            }
            
            # 发送请求并处理响应
            response = requests.post(
                API_URL,
                headers=self.headers,
                json=payload,
                timeout=100
            )
            response.raise_for_status()  # 自动处理HTTP错误
            
            json_data = response.json()
            
            # 验证API响应结构
            if 'choices' not in json_data or not json_data['choices']:
                return None,json_data  # 返回原始数据用于调试
            
            ai_message = json_data['choices'][0]['message']
            self.history.append(ai_message)
            return ai_message,json_data
        '''
        except (requests.RequestException, ValueError) as e:
            # 发生错误时回滚用户消息
            if self.history and self.history[-1]['role'] == 'user':
                self.history.pop()
            return None,{
                "error": str(e),
                "code":getattr(response, 'status_code', None) if 'response' in locals() else None,
                "response": getattr(response, 'text', None) if 'response' in locals() else None
            }
    
    def _call(self,functions: List[Callable]) -> List[Dict[str, Any]]:
        """将函数列表转换为ds函数调用格式
    
        Args:
            functions: 需要转换的函数列表
        
        Returns:
            符合ds函数调用规范的描述列表
        """
        result = []
    
        for func in functions:
            func_desc = {
                "type": "function",
                "function": {
                    "name": func.__name__,
                    "description": func.__doc__ or "",
                }
            }
        
            sig = inspect.signature(func)
            params = sig.parameters
        
            if not params:
                result.append(func_desc)
                continue
        
            parameters = {
                "type": "object",
                "properties": {},
                "required": [],
            }
        
            for name, param in params.items():
                # 确定参数类型
                py_type = param.annotation
                if py_type is param.empty:
                    raise TypeException(f'Unsupported type:type not given')
            
                # 验证并转换类型
                openapi_type = get_openapi_type(py_type)
                
                # 构建参数描述
                param_desc = {
                    "type": openapi_type,
                    "description": f"Parameter {name} of type {openapi_type}",
                }
            
                # 添加默认值信息
                if param.default is not param.empty:
                    default_repr = repr(param.default)
                    param_desc["description"] += f", default: {default_repr}"
                else:
                    parameters["required"].append(name)
            
                parameters["properties"][name] = param_desc
        
            func_desc["function"]["parameters"] = parameters
            result.append(func_desc)
    
        return result
