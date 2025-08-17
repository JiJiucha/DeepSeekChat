import os,json,time,requests
import dschat

'''
此文档用于测试功能
'''
def get_local():
    '''获取用户地理位置'''
    
    response=requests.get('https://ipv6-overseas.itdog.plus/').json()
    return response
def today():
    '''现在的日期时间'''
    import datetime

    now=datetime.datetime.now()

    return f'{now.year}年{now.month}月{now.day}日{now.hour}时{now.minute}分{now.second}秒 星期{["一","二","三","四","五","六","日"][now.weekday()]}'
chat = dschat.DeepSeekChat(
    api_key='sk-xxx',
    system='',
    task_type="通用对话",#,model='deepseek-reasoner'
    functions=[get_local,today]
)


response=chat.send_message('我在哪？')
print(response[0]['content'])
response=chat.send_message('现在的时间')
print(response[0]['content'])