import requests
import json


# 将JSON字符串解析为Python字典


def get_ip_info(ip, key):
    url = f"https://restapi.amap.com/v3/ip?ip={ip}&output=json&key={key}"
    response = requests.get(url)
    data = json.loads(response.text)
    if response.status_code == 200:
        return data['adcode']

    else:
        return None


def getweather(ip):
    user_key = "1e4849971f425a03bdcf9f13391d2a12"
    city = get_ip_info(ip, user_key)
    url = f"https://restapi.amap.com/v3/weather/weatherInfo?city={city}&key={user_key}"
    response = requests.get(url)
    data = json.loads(response.text)
    lives = data['lives']
    if lives:
        city = lives[0]['city'] if lives else None
        weather = lives[0]['weather'] if lives else None
        temperature = lives[0]['temperature_float'] if lives else None
        out = {
            'msg': True,
            'city': city,
            'weather': weather,
            'temperature': temperature
        }
    else:
        out = {
            'msg': False
        }
    return out
