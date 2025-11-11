import datetime

import redis
from fastapi import APIRouter, Request, Header

from tools.emailSend import send_QQ_email_plain, send_email_back, send_email_forgetpassword
from tools.mydbpool import pool as mypool, DatabaseContextManager
from tools.password import encrypt_password
from tools.rabbitmq_tool import sent_message
from tools.tokens import generate_token, generate_uuid, verify_token, generate_verification_code
from tools.weather import getweather
from .conference_model import hostInfo, hostlogin, Room, reviseRoom, code, modifyRoom, checkUser, user, meetInfo, \
    ReviewMeet, inviteUserInfo, inviteOutUserInfo, ConferenceUsers, modifyPassword, resetPassword, forgetPassword
from fastapi import Depends, HTTPException, status

# from fastapi.security import OAuth2PasswordBearer

# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/manager/login")
router = APIRouter()
# 400 账号已注册
# 401 token已过期等问题
# 402 注册失败
# 403 网络连接错误
# 404 请输入完整用户信息
# 405 账号或者密码错误或者您尚未注册
# 406 会议不存在或者该会议还未要求参会人员
# 407 验证码已过期
# 408 会议室已存在
# 409 暂无数据
# 410 会议时间已过期
# 411 该用户已经邀请
# 412 该用户在该时间段已经预约会议
# 413 该用户为参加该会议
# 414 该时间段已被预约

# 415 请输入完整会议室信息
# 416 请输入完整会议室信息 417 请输入完整会议室信息 418 请输入完整会议室信息 419 请输入完整会议室信息
"""

会议室管理管理员相关接口=============================================================================

"""


@router.post('/manager/Register', summary="新用户注册", tags=['会议室管理端用户'])  # 路径操作器
async def userRegister(hostInfo: hostInfo):
    name = hostInfo.name  # 用户名
    password = encrypt_password(hostInfo.password)  # 用户密码
    phone = hostInfo.phone  # 用户手机号
    email = hostInfo.email  # 用户邮箱
    theid = generate_uuid()  # 随机生成一个用户id
    user_class = 0  # TODO，稍后再看
    if name is not None and password is not None and phone is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "SELECT * FROM host WHERE phone = {} LIMIT 1".format(str(phone))  # 查询用户是否注册过
            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchone()
                if data is not None:
                    print('该用户已注册')
                    return {"msg": False, "error": '该用户已注册', "code": 400}
                sql_insert = "INSERT INTO host (name, password, phone, class, theid, email) VALUES ('{}', '{}', {}, " \
                             "{}, '{}', '{}')".format(
                    str(name), str(password), int(phone), int(user_class), str(theid), str(email))
                try:
                    db.cursor.execute(sql_insert)
                    db.conn.commit()
                    return {"msg": True, 'code': 200}
                except BaseException as e:
                    print('error', str(e))
                    db.conn.rollback()
                    return {"msg": False, "error": '注册失败，请稍后再试！！！', 'code': 402}
            except BaseException as e:
                print('error', str(e))
                return {"msg": False, "error": "网络连接错误，请稍后再试！！！", 'code': 403}
    else:
        return {"msg": False, "error": '请输入完整用户信息', 'code': 404}


def verify_user(token: str = Header(None)):
    print('当前用户的token为：', token)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token为空，请重新登录",
                            headers={"WWW-Authenticate": "Bearer"})
    user = verify_token(token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token已过期，请重新登录",
                            headers={"WWW-Authenticate": "Bearer"})
    return user


@router.post('/manager/login', summary="用户登录", tags=['会议室管理端用户'])
async def userLogin(hostlogin: hostlogin):
    # 账号密码登录
    phone = hostlogin.phone  # 用户手机号
    input_password = hostlogin.password  # 用户密码
    # print(phone, input_password)
    if phone is not None and input_password is not None:
        encode_password = encrypt_password(input_password)  # 对用户的密码进行解密
        with DatabaseContextManager(mypool) as db:
            sql = "SELECT class, name FROM host WHERE phone = '{}' AND password = '{}' LIMIT 1".format(int(phone),
                                                                                                       str(encode_password))
            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchone()
                if data is None:
                    return {"msg": False, "error": "账号或者密码错误或者您尚未注册", "code": 405}
                else:
                    # 生成token
                    login_token = generate_token(phone)
                    return {"msg": True, "token": login_token, 'user_class': data[0], 'name': data[1], "code": 200}
            except Exception as e:
                print(str(e))
                return {"msg": False, "error": '网络错误，请稍后再试！！！', 'code': 403}
    else:
        return {"msg": False, "error": '请输入完整用户信息', 'code': 404}


@router.get('/manager/token_login', summary='token登录', tags=['会议室管理端用户'])
async def token_login(current_user: str = Depends(verify_user)):
    """
    token登录接口
    :param current_user:
    :return:
    """
    print('用户信息：', current_user)
    # 查询用户的基本信息
    with DatabaseContextManager(mypool) as db:
        sql = 'SELECT class, name FROM host WHERE phone = {} LIMIT 1'.format(int(current_user))
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchone()
            if data is None:
                return {"msg": False, "error": "token已过期，请重新登录", "code": 401}
            else:
                # 生成token
                login_token = generate_token(current_user)
                return {"msg": True, "token": login_token, 'user_class': data[0], 'name': data[1], "code": 200}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.post('/manager/modifyPassword', summary="修改密码", tags=['会议室管理端用户'])
async def modifyPassword(modifyPassword: modifyPassword, current_user: str = Depends(verify_user)):
    """
    修改密码接口
    :param modifyPassword:
    :param current_user:
    :return:
    """
    current_user = current_user.decode('utf-8')  # 用户的手机号
    print('用户的手机号:', current_user)
    new_password = modifyPassword.new_password  # 新密码
    old_password = modifyPassword.old_password  # 旧密码
    if new_password is None and old_password is None:
        return {"msg": False, "error": "请输入完整的密码信息", "code": 404}
    else:  # 修改密码
        # 判断一下用户的旧密码是否正确
        encode_old_password = encrypt_password(old_password)
        with DatabaseContextManager(mypool) as db:
            # 查询用户信
            sql_find_user_pwd = "SELECT password FROM host WHERE phone = '{}' AND password = '{}' LIMIT 1".format(
                int(current_user), str(encode_old_password))
            try:
                db.cursor.execute(sql_find_user_pwd)
                data = db.cursor.fetchone()
                if data is None:
                    return {"msg": False, "error": "密码错误", "code": 405}
                else:
                    # 修改密码
                    encode_new_password = encrypt_password(new_password)
                    sql_modify_pwd = "UPDATE host SET password = '{}' WHERE phone = '{}'".format(
                        str(encode_new_password),
                        int(current_user))
                    try:
                        db.cursor.execute(sql_modify_pwd)
                        db.conn.commit()
                        return {"msg": True, "code": 200}
                    except BaseException as e:
                        print('error', str(e))
                        db.conn.rollback()
                        return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
            except BaseException as e:
                print('error', str(e))
                return {"msg": False, "error": "网络连接错误，请稍后再试！！！", 'code': 403}


@router.post('/manager/forgetPassword', summary="忘记密码获取验证码", tags=['会议室管理端用户'])
async def forgetPassword(forgetpassword: forgetPassword):
    """
    忘记密码接口
    :return:
    """
    phone = forgetpassword.phone  # 用户手机号
    if phone is None:
        return {"msg": False, "error": "请输入手机号", "code": 404}
    # 判断该手机号是否注册过
    with DatabaseContextManager(mypool) as db:
        sql = "SELECT email FROM host WHERE phone = '{}' LIMIT 1".format(int(phone))
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchone()
            print('email', data)
            if data is None:
                return {"msg": False, "error": "该手机号未注册", "code": 405}
            else:
                if data[0] == '':
                    return {"msg": False, "error": "该手机号未绑定邮箱", "code": 405}
                # 发送验证码
                code_num = generate_verification_code()  # 生成验证码
                # 将验证码存入缓存并设置过期时间
                redis_db = redis.Redis(host="43.143.229.40", password="team2111..", port=6379, db=0)
                redis_db.set(phone, code_num, ex=60)  # 设置过期时间为1分钟
                redis_db.close()
                # 发送验证码
                send_email_forgetpassword(receiver_name=phone, receiver_email=data[0], code=code_num)
                return {"msg": True, "code": 200}
        except BaseException as e:
            print('error', str(e))
            redis_db.close()
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.post('/manager/resetPassword', summary="重置密码", tags=['会议室管理端用户'])
async def resetPassword(resetpassword: resetPassword):
    """
    重置密码接口
    :return:
    """
    phone = resetpassword.phone  # 用户手机号
    code = resetpassword.code  # 验证码
    new_password = resetpassword.new_password  # 新密码
    if phone is None or code is None or new_password is None:
        return {"msg": False, "error": "请输入完整的密码信息", "code": 404}
    # 判断验证码是否正确
    redis_db = redis.Redis(host="43.143.229.40", password="team2111..", port=6379, db=0)
    redis_code = redis_db.get(phone)
    redis_db.close()
    if redis_code is None:
        return {"msg": False, "error": "验证码已过期，请重新获取", "code": 407}
    if str(redis_code.decode()) != str(code):
        return {"msg": False, "error": "验证码错误", "code": 405}
    # 修改密码
    encode_new_password = encrypt_password(new_password)
    with DatabaseContextManager(mypool) as db:
        # 查询用户信
        sql_modify_pwd = "UPDATE host SET password = '{}' WHERE phone = '{}'".format(str(encode_new_password),
                                                                                     int(phone))
        try:
            db.cursor.execute(sql_modify_pwd)
            db.conn.commit()
            return {"msg": True, "code": 200}
        except BaseException as e:
            print('error', str(e))
            db.conn.rollback()
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.get('/manager/getRoomInfo', summary="获取某会议的参会人员的基本信息", tags=['会议室管理端用户'])
async def getRoomInfo(session_uuid: str, current_user: str = Depends(verify_user)):
    if session_uuid is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "SELECT users_phone FROM meets WHERE session_uuid = '{}' LIMIT 1".format(str(session_uuid))
            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchone()[0]
                if data is not None:
                    print('user_data', data)
                    user_list = data.split(',')  # 获取所有用户的手机号
                    # 通过用户的手机号出查询用户的基本信息
                    user_info = []
                    for i in user_list:
                        sql_user = "SELECT name,gender,department, phone FROM users WHERE phone = '{}' LIMIT 1".format(
                            str(i))
                        try:
                            db.cursor.execute(sql_user)
                            data_user = db.cursor.fetchone()
                            if data_user is not None:
                                # 解析出用户的姓名，性别，部门，手机号
                                data_user_dict = {'name': data_user[0], 'gender': data_user[1],
                                                  'department': data_user[2],
                                                  'phone': data_user[3]}
                                user_info.append(data_user_dict)
                        except BaseException as e:
                            print('error', str(e))
                            continue

                    return {"msg": True, "data": user_info, "code": 200}
                else:
                    return {"msg": False, "data": "会议不存在或者该会议还未要求参会人员", "code": 406}
            except BaseException as e:
                print('error', str(e))
                return {"msg": False, "data": "网络连接错误，请稍后再试！！！", 'code': 403}

    return {"msg": False, "error": "请输入具体的会议id", "code": 404}


"""
管理员操作参会用户相关接口====================================================================================
"""


@router.get('/user/getUserInfo', summary="获取某系的所有用户信息", tags=['会议室用户'],
            description="前端发0代表电子系，1代表计算机系，2代表机械系，3代表经管系，4代表自动化系")
async def getUserInfo(choices: str, current_user: str = Depends(verify_user)):
    user = int(choices)
    if user is None:
        return {"msg": False, "error": "请选择用户类型", 'code': 404}
    if user > 4 or user < 0:
        return {"msg": False, "error": "请选择正确的用户类型", 'code': 404}
    with DatabaseContextManager(mypool) as db:
        user_class = ['电子系', '计算机系', '机械系', '经管系', '自动化系']
        sql = "SELECT phone,name,gender,department, user_email FROM users WHERE department = '{}'".format(str(user_class[user]))
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchall()
            if data is not None:
                # 解析数据
                res_lsit = []
                for i in data:
                    res_lsit.append({'phone': i[0], 'name': i[1], 'gender': i[2], 'department': i[3], 'email': [-1]})
            return {"msg": True, "data": res_lsit, "code": 200}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.get('/user/getAllUserInfo', summary="获取所有用户信息", tags=['会议室用户'])
async def getAllUserInfo(current_user: str = Depends(verify_user)):
    with DatabaseContextManager(mypool) as db:
        sql = "SELECT phone,name,gender,department, user_email FROM users"
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchall()
            if data is not None:
                # 解析数据
                res_lsit = []
                for i in data:
                    res_lsit.append({'phone': i[0], 'name': i[1], 'gender': i[2], 'department': i[3], 'email': i[4]})
            return {"msg": True, "data": res_lsit, "code": 200}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.get('/user/getUserInfobyname', summary="根据姓名获取用户信息", tags=['会议室用户'])
async def getUserInfobyname(name: str, current_user: str = Depends(verify_user)):
    if name is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "SELECT phone,name,gender,department, user_email FROM users WHERE name = '{}'".format(str(name))
            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchone()
                print('data', data)
                if data is not None:
                    # 解析数据
                    res_dict = {'phone': data[0], 'name': data[1], 'gender': data[2], 'department': data[3],
                                'email': data[4]}
                    return {"msg": True, "data": res_dict, "code": 200}
                else:
                    return {"msg": False, "data": "用户不存在！！！", "code": 405}
            except BaseException as e:
                print('error', str(e))
                if "doesn't exist" in str(e) or "Unknown table" in str(e):
                    return {"msg": False, "data": "用户不存在！！！", "code": 405}
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
    return {"msg": False, "error": "请输入姓名", "code": 404}


@router.get('/user/getUserInfobyphone', summary="根据手机号获取用户信息", tags=['会议室用户'])
async def getUserInfobyphone(phone: str, current_user: str = Depends(verify_user)):
    if phone is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "SELECT phone,name,gender,department, user_email FROM users WHERE phone = '{}'".format(str(phone))
            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchone()
                print('data', data)
                if data is not None:
                    # 解析数据
                    res_dict = {'phone': data[0], 'name': data[1], 'gender': data[2], 'department': data[3],
                                'email': data[4]}
                    return {"msg": True, "data": res_dict, "code": 200}
                else:
                    return {"msg": False, "data": "用户不存在！！！", "code": 405}
            except BaseException as e:
                print('error', str(e))
                if "doesn't exist" in str(e) or "Unknown table" in str(e):
                    return {"msg": False, "data": "用户不存在！！！", "code": 405}
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
    return {"msg": False, "error": "请输入手机号", "code": 404}


@router.get('/user/getMeetInfo', summary="获取某用户所参加的所有会议", tags=['会议室用户'])
async def getMeetInfo(user_phone: str, current_user: str = Depends(verify_user)):
    user_phone = user_phone
    if user_phone is not None:
        with DatabaseContextManager(mypool) as db:
            # 查询信息
            sql = "SELECT u.time, m.room_name, m.conference_title, m.conference_main_content, m.am_or_pm, h.name FROM " \
                  "`{}` as u  JOIN meets as m ON (u.am_session_uuid = m.session_uuid OR u.pm_session_uuid = " \
                  "m.session_uuid) JOIN host as h ON m.host_uuid = h.theid".format(
                str(user_phone))
            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchall()
                if data:
                    # 解析数据
                    data_list = []
                    for i in data:
                        data_dict = {'time': i[0], 'room_name': i[1], 'conference_title': i[2],
                                     'conference_main_content': i[3], 'am_or_pm': i[4], 'host_name': i[5]}
                        data_list.append(data_dict)
                    return {"msg": True, "data": data, "code": 200}
                else:
                    return {"msg": False, "data": "该用户不存在会议", "code": 406}
            except BaseException as e:
                print('error', str(e))
                if "doesn't exist" in str(e) or "Unknown table" in str(e):
                    print('表不存在')
                    return {'msg': False, "data": '该用户未注册！！！', 'code': 405}
                return {"msg": False, "data": "网络连接错误，请稍后再试！！！", 'code': 403}
    return {"msg": False, "data": "请填写用户的手机号", "code": 404}


@router.delete('/user/deleteUser', summary="删除用户", tags=['会议室用户'])
async def deleteUser(checkUser: checkUser, current_user: str = Depends(verify_user)):
    iphone = checkUser.iphone
    if iphone is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "DELETE FROM users WHERE phone = '{}' ".format(str(iphone))
            try:
                db.cursor.execute(sql)
                # 删除用户表
                sql_delete = "DROP TABLE `{}`".format(str(iphone))
                db.cursor.execute(sql_delete)
                db.conn.commit()
                return {"msg": True, "data": "用户删除成功", "code": 200}
            except BaseException as e:
                print('error', str(e))
                db.conn.rollback()
                if "Unknown table" in str(e) or "doesn't exist" in str(e):
                    return {"msg": False, "data": "用户不存在！！！", "code": 405}
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
    return {"msg": False, "error": "请输入手机号", "code": 404}


@router.post('/user/modifyUser', summary="修改用户信息", tags=['会议室用户'])
async def modifyUser(user: user, current_user: str = Depends(verify_user)):
    gender = user.gender
    name = user.name
    department = user.department
    phone = user.phone
    if gender is not None and phone is not None and name is not None and department is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "UPDATE users set gender = '{}', name = '{}',department= '{}' WHERE phone = '{}' ".format(str(gender),
                                                                                                            str(name),
                                                                                                            str(department),
                                                                                                            str(phone))
            try:
                db.cursor.execute(sql)
                db.conn.commit()
                return {"msg": True, "data": "用户信息修改成功", "code": 200}
            except BaseException as e:
                print('error', str(e))
                db.conn.rollback()
                if "Unknown table" in str(e) or "doesn't exist" in str(e):
                    return {"msg": False, "data": "用户不存在！！！", "code": 405}
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
    else:
        return {"msg": False, "data": "请输入完整的用户信息", "code": 404}


"""
主页小工具====================================================================================
"""


@router.get('/weather', summary="获取天气", tags=['天气'])
async def getWeather(request: Request):
    ip = request.client.host
    if ip is not None:
        data = getweather(ip)
        return data
    return {"msg": False, "error": "无法获取到您的位置信息", "code": 403}


"""
会议室接口======================================================================================
"""


@router.post('/room/Register', summary="会议室注册", tags=['会议室'])
async def roomRegister(Room: Room, current_user: str = Depends(verify_user)):
    code = generate_uuid()  # 生成一个随机的会议室编码
    room_name = Room.room_name
    room_position = Room.room_position
    room_description = Room.room_description
    if room_name is not None and room_position is not None and room_description is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "SELECT * FROM room WHERE room_name = {} LIMIT 1".format(str(room_name))  # 查询会议室是否存在
            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchone()
                if data is None:  # 未注册过
                    try:
                        sql_insert = "INSERT INTO room (code, room_name, room_position, room_description) " \
                                     "VALUES ('{}'," \
                                     "\"{}\",'{}','{}')".format(str(code), str(room_name), str(room_position),
                                                                str(room_description))
                        db.cursor.execute(sql_insert)
                        db.conn.commit()
                        return {"msg": True, "data": "会议室注册成功", "code": 200}
                    except BaseException as e:
                        db.conn.rollback()
                        return {"msg": False, "error": "网络连接错误，请稍后再试！！！", 'code': 403}
                else:
                    return {"msg": False, "error": "会议室已存在", "code": 408}
            except BaseException as e:
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}

    return {"msg": False, "data": "请输入完整的会议室信息", "code": 404}


@router.get('/room/getRoom', summary="获取所有会议室信息", tags=['会议室'])
async def getRoom(current_user: str = Depends(verify_user)):
    with DatabaseContextManager(mypool) as db:
        sql = "SELECT * FROM room"
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchall()
            # 解析数据
            room_list = []
            for i in data:
                room_list.append(
                    {'conference_code': i[0], 'room_name': i[1], 'room_position': i[2], 'room_description': i[3]})
            return {"msg": True, "data": room_list, 'code': 200}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


# @router.post('/room/reviseRoom', description="审批通过后会创建会议室表，0是驳回，2是通过", summary="审批会议室",
#              tags=['会议室'])
# async def reviseRoom(reviseRoom: reviseRoom):
#     room_state = reviseRoom.room_state
#     code = reviseRoom.code
#     if room_state is not None:
#         with DatabaseContextManager(mypool) as db:
#             sql = "UPDATE room set room_state = {} WHERE code = '{}'".format(int(room_state), str(code))
#             if int(room_state) == 0:  # 驳回
#                 print('驳回')
#                 try:
#                     db.cursor.execute(sql)
#                     db.conn.commit()
#                     return {"msg": True}
#                 except BaseException as e:
#                     print('error', str(e))
#                     db.conn.rollback()
#                     return {"msg": False, "error": str(e)}
#             elif int(room_state) == 2:  # 通过
#                 print("通过")
#                 try:
#                     db.cursor.execute(sql)
#                     sql_Inquire = "SELECT room_name FROM room WHERE code = '{}' LIMIT 1".format(str(code))  # 查询这个会议室的名字
#                     try:
#                         db.cursor.execute(sql_Inquire)
#                         data = db.cursor.fetchone()
#                         if data is not None:
#                             room_name = data[0]  # 获取会议室名
#                             # 创建该会议室的表
#                             createSql = """
#                                      CREATE TABLE `{}` (
#                                        time date NOT NULL COMMENT '日期',
#                                        am_isorder tinyint NOT NULL COMMENT '上午是否预约；9:00-12:00。0是未预约，1是预约',
#                                        pm_isorder tinyint NOT NULL COMMENT '下午是否预约；13:00-17:00。0是未预约，1是预约',
#                                        am_host_uuid varchar(255) DEFAULT NULL COMMENT '上午会议主持人的uuid',
#                                        am_session_uuid varchar(255) DEFAULT NULL COMMENT '上午会议编码',
#                                        pm_host_uuid varchar(255) DEFAULT NULL COMMENT '下午会议主持人的uuid',
#                                        pm_session_uuid varchar(255) DEFAULT NULL COMMENT '下午会议编码',
#                                        PRIMARY KEY (`time`)
#                                      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3
#                                          """.format(str(room_name))
#                             try:
#                                 db.cursor.execute(createSql)
#                                 db.conn.commit()
#                                 return {"msg": True}
#                             except BaseException as e:
#                                 db.conn.rollback()
#                                 return {"msg": False, "error": str(e)}
#                         else:
#                             db.conn.rollback()
#                             return {"msg": False, "error": "会议室不存在"}
#                     except BaseException as e:
#                         print('error', str(e))
#                         db.conn.rollback()
#                         return {"msg": False, "error": str(e)}
#                 except BaseException as e:
#                     print('error', str(e))
#                     db.conn.rollback()
#                     return {"msg": False, "error": str(e)}
#             else:
#                 return {"msg": False, "error": "输入错误"}


# @router.get('/room/getApprovalRoom', description="获取所有状态码为1（新建状态的会议室）的接口", summary="获取待审批会议室", tags=['会议室'])
# async def getApprovalRoom():
#     with DatabaseContextManager(mypool) as db:
#         sql = "SELECT * FROM room WHERE room_state = 1"
#         try:
#             db.cursor.execute(sql)
#             data = db.cursor.fetchall()
#             return {"msg": True, "data": data}
#         except BaseException as e:
#             print('error', str(e))
#             return {"msg": False, "error": str(e)}

#
# @router.get('/room/getReviseRoom', description="获取所有状态码为0和2的会议室", summary="获取可修改会议室",
#             tags=['会议室'])  # TODO：不理解为什么要获取0的会议室
# async def getReviseRoom():
#     with DatabaseContextManager(mypool) as db:
#         sql = "SELECT * FROM room WHERE room_state IN (0, 2)"
#         try:
#             db.cursor.execute(sql)
#             data = db.cursor.fetchall()
#             return {"msg": True, "data": data}
#         except BaseException as e:
#             print('error', str(e))
#             return {"msg": False, "error": str(e)}


@router.delete('/room/deleteRoom', description="通过code（会议室编码）删除room里面的对应数据，还要删除对应会议室表",
               summary="删除会议室", tags=['会议室'])
async def deleteRoom(code: code, current_user: str = Depends(verify_user)):
    code = code.code  # 获取会议室编码
    with DatabaseContextManager(mypool) as db:
        sql_find = "SELECT room_name FROM room WHERE code = '{}' LIMIT 1".format(str(code))
        try:
            db.cursor.execute(sql_find)
            data = db.cursor.fetchone()
            if data is not None:
                room_name = data[0]
                print(room_name)
                #  删除会议室表
                deleteSql = "DROP TABLE IF EXISTS `{}`".format(str(room_name))
                try:
                    db.cursor.execute(deleteSql)
                    try:
                        #  删除room表数据
                        sql = "DELETE FROM room WHERE code = '{}' ".format(str(code))
                        db.cursor.execute(sql)
                        db.conn.commit()
                        return {"msg": True, "data": "会议室删除成功", "code": 200}
                    except BaseException as e:
                        print('error', str(e))
                        db.conn.rollback()
                        if "Unknown table" in str(e) or "doesn't exist" in str(e):
                            return {"msg": False, "data": "会议室不存在！！！", "code": 405}
                        return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                except BaseException as e:
                    print('error', str(e))
                    db.conn.rollback()
                    return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
            else:
                return {"msg": False, "error": "会议室不存在", "code": 405}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, 'error': '网络连接错误，请稍后再试！！！', 'code': 403}


@router.post('/room/modifyRoom', summary="修改会议室", tags=['会议室'])
async def modifyRoom(Room: modifyRoom, current_user: str = Depends(verify_user)):
    code = Room.code  # 获取会议室编码
    room_name = Room.room_name  # 会议室名字
    room_position = Room.room_position  # 会议室位置
    room_description = Room.room_description  # 会议室描述
    if code is not None and room_position is not None and room_description is not None and room_name is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "UPDATE room set room_name = '{}', room_position = '{}',room_description= '{}' WHERE " \
                  "code " \
                  "= '{}' ".format(
                str(room_name), str(room_position), str(room_description), str(code))
            try:
                db.cursor.execute(sql)
                db.conn.commit()
                return {"msg": True, "data": "会议室信息修改成功", "code": 200}
            except BaseException as e:
                print('error', str(e))
                db.conn.rollback()
                if "Unknown table" in str(e) or "doesn't exist" in str(e):
                    return {"msg": False, "data": "会议室不存在！！！", "code": 405}
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
    else:
        return {"msg": False, "data": "请输入完整的会议室信息", "code": 404}


"""
会议记录相关接口=======================================================================================
"""


@router.get('/meets/getMeetsDate', description="获取某个会议室的会议记录用来前端验证",
            summary="获取某个会议室的会议记录",
            tags=['会议'])
async def getFormalRoom(room_name: str, current_user: str = Depends(verify_user)):
    """
    获取某个会议室的会议记录
    :param room_name:
    :return:
    """
    with DatabaseContextManager(mypool) as db:
        sql = "SELECT * FROM `{}` ".format(str(room_name))
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchall()
            # 解析数据
            meet_list = []
            for i in data:
                meet_list.append({'time': i[0], 'am_isorder': i[1], 'pm_isorder': i[2], 'am_host_uuid': i[3],
                                  'am_session_uuid': i[4], 'pm_host_uuid': i[5], 'pm_session_uuid': i[6]})
            return {"msg": True, "data": meet_list, 'code': 200}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.post('/meets/addMeet', summary="创建（预约）会议", tags=['会议'], description="主持人通过输入会议详细添加会议")
async def addMeet(meetInfo: meetInfo, current_user: str = Depends(verify_user)):
    time = meetInfo.time  # 会议时间
    session_uuid = generate_uuid()  # 生成会议室编码
    # host_uuid = meetInfo.host_uuid  # 会议主持人编码  TODO 可能不需要
    room_name = meetInfo.room_name  # 会议室名字
    conference_title = meetInfo.conference_title  # 会议主题
    conference_main_content = meetInfo.conference_main_content  # 会议主要内容
    conference_people_number = meetInfo.conference_people_number  # 会议人数
    all_day = meetInfo.all_day
    print('上午还是下午的会议', all_day)
    user_phone = current_user.decode()  # 当前登录用户的手机号
    print('用户的手机号', user_phone)
    # 通过token获取用户的uuid
    with DatabaseContextManager(mypool) as db:
        sql = "SELECT theid FROM host WHERE phone = '{}' LIMIT 1".format(str(user_phone))
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchone()
            print("用户的uuid：", data)
            if data is not None:
                host_uuid = data[0]  # 获取当前登录用户的uuid
            else:
                return {"msg": False, "error": "用户不存在", "code": 404}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
    if int(all_day) == 1:  # 该会议是上午的的会议
        am_isorder = 1
        pm_isorder = 0
        am_host_uuid = host_uuid
        pm_host_uuid = 0
        am_session_uuid = session_uuid
        pm_session_uuid = 0
        am_or_pm = 0
    else:  # 该会议是下午的会议
        pm_isorder = 1
        am_isorder = 0
        pm_host_uuid = host_uuid
        am_host_uuid = 0
        pm_session_uuid = session_uuid
        am_session_uuid = 0
        am_or_pm = 1
    state = 1
    if time is not None and host_uuid is not None and room_name is not None and conference_people_number is not None and conference_main_content is not None and conference_title is not None:
        with DatabaseContextManager(mypool) as db:
            sql = "SELECT * FROM `{}` WHERE time = '{}' LIMIT 1".format(str(room_name), str(time))

            try:
                db.cursor.execute(sql)
                data = db.cursor.fetchone()
                print('查询会议时间是否存在', data)
                if data is None:
                    try:
                        sql_time = "INSERT INTO `{}` (time, am_isorder, pm_isorder, am_host_uuid, pm_host_uuid, " \
                                   "am_session_uuid," \
                                   "pm_session_uuid) VALUES ('{}',{}, {}, '{}', '{}','{}','{}')".format(str(room_name),
                                                                                                        str(time),
                                                                                                        int(am_isorder),
                                                                                                        int(pm_isorder),
                                                                                                        str(am_host_uuid),
                                                                                                        str(pm_host_uuid),
                                                                                                        str(am_session_uuid),
                                                                                                        str(pm_session_uuid))
                        db.cursor.execute(sql_time)
                        print('第一次插入成功')
                        try:
                            if int(all_day) == 1:  # 该会议是上午的的会议
                                # 将time转换为datetime格式
                                time = time + ' 09:00:00'
                            else:  # 该会议是下午的会议
                                # 将time转换为datetime格式
                                time = time + ' 13:00:00'
                            time_datetime = datetime.datetime.strptime(str(time), '%Y-%m-%d %H:%M:%S')
                            print('转换后的会议时间:', time_datetime)
                            sql_insert = "INSERT INTO meets (session_uuid, host_uuid, room_name,conference_title," \
                                         "conference_main_content, conference_people_number, state, am_or_pm, " \
                                         "meet_time) VALUES " \
                                         "('{}','{}','{}','{}'," \
                                         "'{}',{},'{}','{}', '{}')".format(str(session_uuid), str(host_uuid),
                                                                           str(room_name),
                                                                           str(conference_title),
                                                                           str(conference_main_content),
                                                                           int(conference_people_number), str(state),
                                                                           int(am_or_pm), str(time_datetime))
                            db.cursor.execute(sql_insert)
                            print('插入成功')
                            db.conn.commit()
                            return {"msg": True, "data": "会议预约成功", "code": 200}
                        except BaseException as e:
                            db.conn.rollback()
                            print('error', str(e))
                            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                    except BaseException as e:
                        db.conn.rollback()
                        print('error', str(e))
                        return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                else:
                    am_ordered = data[1]  # 上午是否被预约  0 未被预约 1 被预约
                    pm_ordered = data[2]  # 下午是否被预约  0 未被预约 1 被预约
                    if int(all_day) == 1:  # 该会议是上午的的会议
                        if am_ordered == 1:  # 上午已经被预约
                            return {"msg": False, "data": "该时间段已被预约", "code": 414}
                        sql = "UPDATE `{}` set am_isorder = '{}', am_host_uuid = '{}',am_session_uuid= '{}' WHERE time = " \
                              "'{}' ".format(str(room_name), int(am_isorder), str(am_host_uuid), str(am_session_uuid),
                                             str(time))
                        try:
                            # 转换时间格式
                            time = time + ' 09:00:00'
                            time_datetime = datetime.datetime.strptime(str(time), '%Y-%m-%d %H:%M:%S')
                            print('转换后的会议时间:', time_datetime)
                            db.cursor.execute(sql)
                            sql_insert = "INSERT INTO meets (session_uuid, host_uuid, room_name,conference_title," \
                                         "conference_main_content, conference_people_number, state, am_or_pm, meet_time) VALUES " \
                                         "('{}','{}','{}','{}'," \
                                         "'{}',{},'{}','{}', '{}')".format(str(session_uuid), str(host_uuid),
                                                                           str(room_name),
                                                                           str(conference_title),
                                                                           str(conference_main_content),
                                                                           int(conference_people_number), str(state),
                                                                           int(am_or_pm), str(time_datetime))
                            db.cursor.execute(sql_insert)
                            db.conn.commit()
                            return {"msg": True, "data": "会议预约成功", "code": 200}
                        except BaseException as e:
                            print('error', str(e))
                            db.conn.rollback()
                            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                    else:  # 该会议是下午的会议
                        if pm_ordered == 1:  # 下午已经被预约
                            return {"msg": False, "data": "该时间段已被预约", "code": 414}
                        sql = "UPDATE `{}` set pm_isorder = '{}', pm_host_uuid = '{}',pm_session_uuid= '{}' WHERE time = " \
                              "'{}' ".format(str(room_name), int(pm_isorder), str(pm_host_uuid), str(pm_session_uuid),
                                             str(time))
                        try:
                            # 转换时间格式
                            time = time + ' 13:00:00'
                            time_datetime = datetime.datetime.strptime(str(time), '%Y-%m-%d %H:%M:%S')
                            print('转换后的会议时间:', time_datetime)
                            db.cursor.execute(sql)
                            sql_insert = "INSERT INTO meets (session_uuid, host_uuid, room_name,conference_title," \
                                         "conference_main_content, conference_people_number, state, am_or_pm, meet_time) VALUES " \
                                         "('{}','{}','{}','{}'," \
                                         "'{}',{},'{}','{}', '{}')".format(str(session_uuid), str(host_uuid),
                                                                           str(room_name),
                                                                           str(conference_title),
                                                                           str(conference_main_content),
                                                                           int(conference_people_number), str(state),
                                                                           int(am_or_pm), str(time_datetime))
                            db.cursor.execute(sql_insert)
                            db.conn.commit()
                            return {"msg": True, "data": "会议预约成功", "code": 200}
                        except BaseException as e:
                            print('error', str(e))
                            db.conn.rollback()
                            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
            except BaseException as e:
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}

    return {"msg": False, "data": "请输入完整", "code": 404}


@router.get('/meets/getIndividualMeet', summary="获取该主持人举办的会议", description="主持人通过uuid查看自己",
            tags=['会议'])
async def getIndividualMeet(current_user: str = Depends(verify_user)):
    with DatabaseContextManager(mypool) as db:
        current_user_phone = current_user.decode('utf-8')  # 解码
        print("当前用户的手机号码为：", current_user_phone)

        sql_get_host_uuid = "SELECT theid FROM host WHERE phone = {}".format(str(current_user_phone))  # 获取当前用户的uuid
        try:
            db.cursor.execute(sql_get_host_uuid)
            data = db.cursor.fetchone()
            print('user_uuid:', data)
            if data is not None:
                host_uuid = data[0]  # 获取当前用户的uuid
                print("当前用户的uuid为：", host_uuid)
            else:
                return {"msg": False, "data": "当前用户未注册", "code": 405}
        except BaseException as e:
            print('error:', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
        sql = "SELECT * FROM meets WHERE host_uuid = '{}'".format(str(host_uuid))
        try:
            db.cursor.execute(sql)
            data = db.cursor.fetchall()
            if data:
                all_list = []
                max_time = None  # 最大时间
                min_time = None  # 最小时间
                for i in data:
                    res = {}
                    uuid = i[0]  # 获取会议编码
                    room_name = i[2]  # 获取会议室名字
                    conference_title = i[4]  # 获取会议主题
                    conference_main_content = i[5]  # 获取会议主要内容
                    conference_people_number = i[6]  # 获取会议人数
                    am_or_pm = i[8]  # 获取会议时间段
                    sql_find = "SELECT t1.time, t2.name FROM `{}` as t1 JOIN host as t2 ON t1.am_host_uuid = t2.theid OR " \
                               "t1.pm_host_uuid = t2.theid WHERE (t1.am_session_uuid = '{}' OR " \
                               "t1.pm_session_uuid = '{}')".format(
                        str(room_name), str(uuid), str(uuid))
                    try:
                        db.cursor.execute(sql_find)
                        data_find = db.cursor.fetchall()
                        if data_find:
                            # res.append(uuid)
                            # res.append(room_name)
                            # res.append(conference_title)
                            # res.append(conference_main_content)
                            # res.append(conference_people_number)
                            # res.append(am_or_pm)
                            # res.append(data_find[0][1])  # 本条会议的主持人
                            # res.append(data_find[0][0])  # 本条会议的日期
                            if am_or_pm == 0:
                                am_or_pm = '上午'
                            else:
                                am_or_pm = '下午'
                            res['session_uuid'] = uuid  # 给前端会议编码
                            res['room_name'] = room_name  # 给前端会议室名字
                            res['conference_title'] = conference_title  # 给前端会议主题
                            res['conference_main_content'] = conference_main_content  # 给前端会议主要内容
                            res['conference_people_number'] = conference_people_number  # 给前端会议人数
                            res['am_or_pm'] = am_or_pm  # 给前端会议时间段
                            res['host_name'] = data_find[0][1]  # 给前端主持人名字
                            res['time'] = data_find[0][0]  # 给前端会议时间
                            if len(all_list) == 0:
                                # 第一条数据
                                max_time = data_find[0][0]
                                min_time = data_find[0][0]
                                all_list.append(res)
                            else:
                                # 不是第一条数据
                                # 与上一条日期进行判断
                                # 如果如果是同一天，那么就往后添加
                                if data_find[0][0] > max_time:
                                    all_list.insert(0, res)
                                    max_time = data_find[0][0]
                                elif data_find[0][0] < min_time:
                                    all_list.append(res)
                                    min_time = data_find[0][0]
                                elif data_find[0][0] == max_time:
                                    if max_time == min_time:
                                        all_list.append(res)
                                    else:
                                        all_list.insert(0, res)
                                elif data_find[0][0] == min_time:
                                    if max_time == min_time:
                                        all_list.append(res)
                                    else:
                                        all_list.append(res)
                        else:
                            continue
                    except BaseException as e:
                        print('error', str(e))
                        continue
                return {"msg": True, "data": all_list, "code": 200}
            else:
                return {"msg": False, "data": "暂无数据", "code": 409}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.get('/meets/getPendingReviewMeet', summary="获取所有待审会议", tags=['会议'])
async def getAllMeet(current_user: str = Depends(verify_user)):
    with DatabaseContextManager(mypool) as db:
        sql_get_all_no_room = "SELECT * FROM meets WHERE state = 1"  # 查询所有待审会议
        try:
            db.cursor.execute(sql_get_all_no_room)
            data = db.cursor.fetchall()
            if data:
                # 获取今天的日期
                today = datetime.datetime.now().strftime('%Y-%m-%d')
                all_list = []
                for i in data:
                    res = {}
                    uuid = i[0]  # 获取会议编码
                    room_name = i[2]  # 获取会议室名字
                    conference_title = i[4]  # 获取会议主题
                    conference_main_content = i[5]  # 获取会议主要内容
                    conference_people_number = i[6]  # 获取会议人数
                    am_or_pm = i[8]  # 获取会议时间段
                    sql_find = "SELECT t1.time, t2.name FROM `{}` as t1 JOIN host as t2 ON t1.am_host_uuid = t2.theid OR " \
                               "t1.pm_host_uuid = t2.theid WHERE t1.time >= '{}' AND (t1.am_session_uuid = '{}' OR " \
                               "t1.pm_session_uuid = '{}')".format(
                        str(room_name), str(today), str(uuid), str(uuid))
                    try:
                        db.cursor.execute(sql_find)
                        data_find = db.cursor.fetchall()
                        if data_find:
                            # print('22222222222222', data_find)
                            # res.append(uuid)
                            # res.append(room_name)
                            # res.append(conference_title)
                            # res.append(conference_main_content)
                            # res.append(conference_people_number)
                            # res.append(am_or_pm)
                            # res.append(data_find[0][0])
                            # res.append(data_find[0][1])
                            res['session_uuid'] = uuid  # 给前端会议编码
                            res['room_name'] = room_name  # 给前端会议室名字
                            res['conference_title'] = conference_title  # 给前端会议主题
                            res['conference_main_content'] = conference_main_content  # 给前端会议主要内容
                            res['conference_people_number'] = conference_people_number  # 给前端会议人数
                            if am_or_pm == 0:
                                am_or_pm = '上午'
                            else:
                                am_or_pm = '下午'

                            res['am_or_pm'] = am_or_pm  # 给前端会议时间段
                            res['host_name'] = data_find[0][1]  # 给前端主持人名字
                            res['time'] = data_find[0][0]  # 给前端会议时间
                            all_list.append(res)
                        else:
                            continue
                    except BaseException as e:
                        print('error', str(e))
                        continue
                return {"msg": True, "data": all_list, "code": 200}

            else:
                return {"msg": False, "data": "暂无数据", "code": 409}
        except BaseException as e:
            print('error', str(e))
            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}


@router.post('/meets/ReviewMeet', summary="审核会议", description="通过会议编码和会议室名字，修改状态码，0为拒绝，2为通过",
             tags=['会议'])
async def ReviewMeet(review: ReviewMeet, current_user: str = Depends(verify_user)):
    session_uuid = review.session_uuid  # 会议编码
    state = review.status  # 状态码
    room_name = review.room_name  # 会议室名字
    if session_uuid is not None and state is not None and room_name is not None:
        with DatabaseContextManager(mypool) as db:
            # 判断一下会议是否存在
            sql_find = "SELECT * FROM meets WHERE session_uuid = '{}' LIMIT 1".format(str(session_uuid))
            try:
                db.cursor.execute(sql_find)
                data_find = db.cursor.fetchone()
                if data_find is not None:  # 会议存在
                    # 判断一下状态码
                    if int(state) == 2:  # 同意
                        # 更新状态码
                        sql_update = "UPDATE meets SET state = '{}' WHERE session_uuid = '{}'".format(str(2),
                                                                                                      str(session_uuid))
                        try:
                            db.cursor.execute(sql_update)
                            db.conn.commit()
                            return {"msg": True, "data": "审核通过", "code": 200}
                        except BaseException as e:
                            print('error', str(e))
                            db.conn.rollback()
                            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                    elif int(state) == 0:  # 拒绝
                        # 更新状态码
                        sql_update = "UPDATE meets SET state = '{}' WHERE session_uuid = '{}'".format(str(0),
                                                                                                      str(session_uuid))
                        try:
                            db.cursor.execute(sql_update)
                            sql_delete = "DELETE FROM `{}` WHERE am_session_uuid = '{}' OR pm_session_uuid = '{}'".format(
                                str(room_name), str(session_uuid), str(session_uuid))
                            db.cursor.execute(sql_delete)
                            db.conn.commit()
                            return {"msg": True, 'data': "审批成功，会议已经退回", "code": 200}
                        except BaseException as e:
                            print('error', str(e))
                            db.conn.rollback()
                    else:
                        return {"msg": False, "data": "状态码错误", "code": 404}
                else:
                    return {"msg": False, "data": "会议不存在", "code": 406}
            except BaseException as e:
                print('error', str(e))
                return {"msg": False, "error": str(e)}
    return {"msg": False, "data": "请填写完整数据", "code": 404}


@router.post('/meets/invite', summary="邀请单个参会人员",
             description="通过会议编码和被邀请人手机号，添加会议人；会议时间是前端通过get请求保存下来的",
             tags=['会议'])  # TODO 通知参加用户，计划拿RabbitMQ来实现
async def invite(inviteInfo: inviteUserInfo, current_user: str = Depends(verify_user)):
    session_uuid = inviteInfo.session_uuid  # 会议编码
    user_phone = inviteInfo.user_phone  # 被邀请人手机号
    time = inviteInfo.time  # 会议时间
    if session_uuid is not None and user_phone is not None and time is not None:
        with DatabaseContextManager(mypool) as db:
            # 判断会议时间是否已经过期
            # 获取今天的日期
            today = datetime.datetime.now().strftime('%Y-%m-%d')
            if today > time:
                return {"msg": False, "data": "会议时间已过期", "code": 410}
            # 判断会议算是否存在,并查询该会议是上午还是下午的
            sql_find = "SELECT am_or_pm, room_name, host_uuid, conference_title FROM meets WHERE session_uuid = '{}' LIMIT 1".format(
                str(session_uuid))
            try:
                db.cursor.execute(sql_find)
                data_find = db.cursor.fetchone()
                if data_find is not None:  # 会议存在
                    # 获取会议室地址、主持人、会议主题
                    room_name = data_find[1]
                    host_uuid = data_find[2]
                    conference_title = data_find[3]
                    # 判断是上午还是下午的会议
                    # 将time转化为datetime格式
                    datetime_time = datetime.datetime.strptime(time, '%Y-%m-%d')
                    if int(data_find[0]) == 0:  # 上午的会议
                        # 判断该用户该会议时间段是否已经存在会议
                        sql_user_time = "SELECT COUNT(am_time) FROM `{}` WHERE time = '{}' AND am_time IS NULL LIMIT 1".format(
                            str(user_phone), datetime_time)
                        try:
                            db.cursor.execute(sql_user_time)
                            data_user_time = db.cursor.fetchone()
                            num = data_user_time[0]
                            if num == 0:  # 该用户该会议时间段不存在会议
                                #  往该用户的会议时间段插入数据
                                try:
                                    # 更新一下会议表的信息
                                    # 先拉取一下之前存入的会议人员信息
                                    sql_get_people_number = "SELECT users_phone FROM meets WHERE session_uuid = '{}' LIMIT 1".format(
                                        str(session_uuid))
                                    try:
                                        db.cursor.execute(sql_get_people_number)
                                        data_people_number = db.cursor.fetchone()
                                        data_people_number = data_people_number[0]  # 获取参加会议的用户的手机号
                                        if data_people_number is not None:  # 之前存入的会议人员信息
                                            data_people_number_list = data_people_number.split(',')
                                            if user_phone in data_people_number_list:  # 之前存入的会议人员信息
                                                print('该用户已经邀请过了')
                                                return {"msg": False, "data": "该用户已经邀请过了", 'code': 411}
                                            else:  # 之前没有存入的会议人员信息
                                                users_phone = str(data_people_number) + str(user_phone) + ','
                                                sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                                           "session_uuid = '{}'".format(
                                                    str(users_phone),
                                                    str(session_uuid))
                                                try:
                                                    db.cursor.execute(sql_insert_people_number)
                                                    # 往该用户的会议时间段插入数据
                                                    sql_insert_user_time = "INSERT INTO `{}` (time, am_time, am_session_uuid) VALUES ('{}', '{}', '{}')".format(
                                                        str(user_phone), datetime_time, datetime_time,
                                                        str(session_uuid))
                                                    db.cursor.execute(sql_insert_user_time)
                                                    db.conn.commit()
                                                    # 查询会议主持人的姓名
                                                    sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                        str(host_uuid))
                                                    db.cursor.execute(sql_get_host_name)
                                                    data_host_name = db.cursor.fetchone()
                                                    host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                    # 通知参加用户，将该消息发布到RabbitMQ
                                                    sent_message(queue_name=user_phone,
                                                                 message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                     room_name, time, conference_title, host_name))
                                                    return {"msg": True, "data": "邀请成功", "code": 200}
                                                except BaseException as e:
                                                    print('error:', str(e))
                                                    if 'Duplicate entry' in str(e):  # 之前已经插入过该用户的会议时间段数据
                                                        sql_update = "UPDATE `{}` SET am_time = '{}', am_session_uuid = '{}' WHERE time = '{}'".format(
                                                            str(user_phone), datetime_time, str(session_uuid),
                                                            datetime_time)
                                                        db.cursor.execute(sql_update)
                                                        db.conn.commit()
                                                        sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                            str(host_uuid))
                                                        db.cursor.execute(sql_get_host_name)
                                                        data_host_name = db.cursor.fetchone()
                                                        host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                        # 通知参加用户，将该消息发布到RabbitMQ
                                                        sent_message(queue_name=user_phone,
                                                                     message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                         room_name, time, conference_title, host_name))
                                                        return {"msg": True, "data": "邀请成功", "code": 200}
                                                    db.conn.rollback()
                                                    return {"msg": False, "error": '网络连接错误，请稍后再试！！！',
                                                            'code': 403}
                                        else:  # 之前没有存入的会议人员信息
                                            print('无数据')
                                            # 直接添加新的数据
                                            insert_data = str(user_phone) + ','
                                            sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                                       "session_uuid = '{}'".format(str(insert_data),
                                                                                                    str(session_uuid))
                                            try:
                                                db.cursor.execute(sql_insert_people_number)
                                                # 往该用户的会议时间段插入数据
                                                sql_insert_user_time = "INSERT INTO `{}` (time, am_time, am_session_uuid) VALUES ('{}', '{}', '{}')".format(
                                                    str(user_phone), datetime_time, datetime_time, str(session_uuid))
                                                db.cursor.execute(sql_insert_user_time)
                                                db.conn.commit()
                                                print('1111111111111111')
                                                # 查询会议主持人的姓名
                                                sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                    str(host_uuid))
                                                db.cursor.execute(sql_get_host_name)
                                                data_host_name = db.cursor.fetchone()
                                                print('2222222222222222222')
                                                print(data_host_name)
                                                print(data_host_name[0])
                                                host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                # 通知参加用户，将该消息发布到RabbitMQ
                                                sent_message(queue_name=user_phone,
                                                             message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                 room_name, time, conference_title, host_name))
                                                return {"msg": True, "data": "邀请成功", "code": 200}
                                            except BaseException as e:
                                                print('error:', str(e))
                                                if 'Duplicate entry' in str(e):  # 之前已经插入过该用户的会议时间段数据
                                                    sql_update = "UPDATE `{}` SET am_time = '{}', am_session_uuid = " \
                                                                 "'{}' WHERE time = '{}'".format(
                                                        str(user_phone), datetime_time, str(session_uuid),
                                                        datetime_time)
                                                    db.cursor.execute(sql_update)
                                                    db.conn.commit()
                                                    # 查询会议主持人的姓名
                                                    sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                        str(host_uuid))
                                                    db.cursor.execute(sql_get_host_name)
                                                    data_host_name = db.cursor.fetchone()
                                                    host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                    # 通知参加用户，将该消息发布到RabbitMQ
                                                    sent_message(queue_name=user_phone,
                                                                 message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                     room_name, time, conference_title, host_name))
                                                    return {"msg": True, "data": "邀请成功", "code": 200}
                                                db.conn.rollback()
                                                return {"msg": False, "error": '网络连接错误，请稍后再试！！！',
                                                        'code': 403}
                                    except BaseException as e:
                                        print('error', str(e))
                                        return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                                except BaseException as e:
                                    print('error', str(e))
                                    db.conn.rollback()
                                    return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                            else:  # 该用户该会议时间段存在会议
                                return {"msg": False, "data": "该用户该会议时间段存在会议", "code": 412}
                        except BaseException as e:
                            print('error', str(e))
                            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                    else:  # 下午的会议
                        # 判断该用户该会议时间段是否已经存在会议
                        sql_user_time = "SELECT COUNT(pm_time) FROM `{}` WHERE time = '{}' AND pm_time IS NULL LIMIT 1".format(
                            str(user_phone), datetime_time)
                        try:
                            db.cursor.execute(sql_user_time)
                            data_user_time = db.cursor.fetchone()
                            num = data_user_time[0]
                            if num == 0:  # 该用户该会议时间段不存在会议
                                #  往该用户的会议时间段插入数据
                                try:
                                    # 更新一下会议表的信息
                                    # 先拉取一下之前存入的会议人员信息
                                    sql_get_people_number = "SELECT users_phone FROM meets WHERE session_uuid = '{}' LIMIT 1".format(
                                        str(session_uuid))
                                    try:
                                        db.cursor.execute(sql_get_people_number)
                                        data_people_number = db.cursor.fetchone()
                                        data_people_number = data_people_number[0]  # 获取参加会议的用户的手机号
                                        if data_people_number is not None:  # 之前存入的会议人员信息
                                            data_people_number_list = data_people_number.split(',')
                                            if user_phone in data_people_number_list:  # 之前存入的会议人员信息
                                                print('该用户已经邀请过了')
                                                return {"msg": False, "data": "该用户已经邀请过了", 'code': 411}
                                            else:  # 之前没有存入的会议人员信息
                                                users_phone = str(data_people_number) + str(user_phone) + ','
                                                sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                                           "session_uuid = '{}'".format(
                                                    str(users_phone),
                                                    str(session_uuid))
                                                try:
                                                    db.cursor.execute(sql_insert_people_number)
                                                    # 往该用户的会议时间段插入数据
                                                    sql_insert_user_time = "INSERT INTO `{}` (time, pm_time, pm_session_uuid) VALUES ('{}', '{}', '{}')".format(
                                                        str(user_phone), datetime_time, datetime_time,
                                                        str(session_uuid))
                                                    db.cursor.execute(sql_insert_user_time)
                                                    db.conn.commit()
                                                    # 查询会议主持人的姓名
                                                    sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                        str(host_uuid))
                                                    db.cursor.execute(sql_get_host_name)
                                                    data_host_name = db.cursor.fetchone()
                                                    host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                    # 通知参加用户，将该消息发布到RabbitMQ
                                                    sent_message(queue_name=user_phone,
                                                                 message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                     room_name, time, conference_title, host_name))
                                                    return {"msg": True, "data": "邀请成功", "code": 200}
                                                except BaseException as e:
                                                    print('error:', str(e))
                                                    if 'Duplicate entry' in str(e):  # 之前已经插入过该用户的会议时间段数据
                                                        sql_update = "UPDATE `{}` SET pm_time = '{}', pm_session_uuid " \
                                                                     "= '{}' WHERE time = '{}'".format(
                                                            str(user_phone), datetime_time, str(session_uuid),
                                                            datetime_time)
                                                        db.cursor.execute(sql_update)
                                                        db.conn.commit()
                                                        # 查询会议主持人的姓名
                                                        sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                            str(host_uuid))
                                                        db.cursor.execute(sql_get_host_name)
                                                        data_host_name = db.cursor.fetchone()
                                                        host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                        # 通知参加用户，将该消息发布到RabbitMQ
                                                        sent_message(queue_name=user_phone,
                                                                     message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                         room_name, time, conference_title, host_name))
                                                        return {"msg": True, 'data': '邀请成功', "code": 200}
                                                    db.conn.rollback()
                                                    return {"msg": False, "error": '网络连接错误，请稍后再试！！！',
                                                            'code': 403}
                                        else:  # 之前没有存入的会议人员信息
                                            print('无数据')
                                            # 直接添加新的数据
                                            insert_data = str(user_phone) + ','
                                            sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                                       "session_uuid = '{}'".format(str(insert_data),
                                                                                                    str(session_uuid))
                                            try:
                                                db.cursor.execute(sql_insert_people_number)
                                                # 往该用户的会议时间段插入数据
                                                sql_insert_user_time = "INSERT INTO `{}` (time, pm_time, pm_session_uuid) VALUES ('{}', '{}', '{}')".format(
                                                    str(user_phone), datetime_time, datetime_time, str(session_uuid))
                                                db.cursor.execute(sql_insert_user_time)
                                                db.conn.commit()
                                                print('222222222')
                                                # 查询会议主持人的姓名
                                                sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                    str(host_uuid))
                                                db.cursor.execute(sql_get_host_name)
                                                data_host_name = db.cursor.fetchone()
                                                print(data_host_name)
                                                host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                # 通知参加用户，将该消息发布到RabbitMQ
                                                print('发送消息')
                                                sent_message(queue_name=user_phone,
                                                             message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                 room_name, time, conference_title, host_name))
                                                return {"msg": True, "data": "邀请成功", "code": 200}
                                            except BaseException as e:
                                                print('error:', str(e))
                                                if 'Duplicate entry' in str(e):  # 之前已经插入过该用户的会议时间段数据
                                                    sql_update = "UPDATE `{}` SET pm_time = '{}', pm_session_uuid = " \
                                                                 "'{}' WHERE time = '{}'".format(
                                                        str(user_phone), datetime_time, str(session_uuid),
                                                        datetime_time)
                                                    db.cursor.execute(sql_update)
                                                    db.conn.commit()
                                                    # 查询会议主持人的姓名
                                                    sql_get_host_name = "SELECT name FROM host WHERE theid = '{}' LIMIT 1".format(
                                                        str(host_uuid))
                                                    db.cursor.execute(sql_get_host_name)
                                                    data_host_name = db.cursor.fetchone()
                                                    host_name = data_host_name[0]  # 获取会议主持人的姓名
                                                    # 通知参加用户，将该消息发布到RabbitMQ
                                                    sent_message(queue_name=user_phone,
                                                                 message="您好，您被邀请加入会议，请准时参加。会议地点：{}。会议时间：{}。会议主题：{}。会议主持人：{}。".format(
                                                                     room_name, time, conference_title, host_name))
                                                    return {"msg": True, "data": "邀请成功", "code": 200}
                                                db.conn.rollback()
                                                return {"msg": False, "error": '网络连接错误，请稍后重试！！！',
                                                        'code': 403}
                                    except BaseException as e:
                                        print('error', str(e))
                                        return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                                except BaseException as e:
                                    print('error', str(e))
                                    db.conn.rollback()
                                    return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                            else:  # 该用户该会议时间段存在会议
                                return {"msg": False, "data": "该用户该会议时间段存在会议", "code": 412}
                        except BaseException as e:
                            print('error', str(e))
                            return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
                else:
                    return {"msg": False, "data": "会议不存在", "code": 406}
            except BaseException as e:
                print('error', str(e))
                return {"msg": False, "error": '网络连接错误，请稍后再试！！！', 'code': 403}
    return {"msg": False, "data": "请填写完整数据", "code": 404}


@router.post('/meets/invite_out', summary="邀请校外人员参加会议",
             description="通过会议编码和被邀请人手机号，添加会议人；会议时间是前端通过get请求保存下来的",
             tags=['会议'])
async def invite_out(inviteInfo: inviteOutUserInfo, current_user: str = Depends(verify_user)):
    session_uuid = inviteInfo.session_uuid  # 会议编码
    user_phone = inviteInfo.user_phone  # 被邀请人手机号
    user_name = inviteInfo.user_name  # 被邀请人姓名
    time = inviteInfo.time  # 会议时间
    user_email = inviteInfo.user_email  # 被邀请人邮箱
    if session_uuid is not None and user_phone is not None and user_name is not None and time is not None:
        with DatabaseContextManager(mypool) as db:
            # 判断该会议是否过期
            # 获取今天的日期
            today = datetime.datetime.now().strftime('%Y-%m-%d')
            if today > time:
                return {"msg": False, "data": "会议时间已过期", "code": 410}
            sql_find = "SELECT * FROM meets WHERE session_uuid = '{}' LIMIT 1"
            db.cursor.execute(sql_find.format(str(session_uuid)))
            data_find = db.cursor.fetchone()
            if data_find is None:  # 会议不存在
                return {"msg": False, "data": "会议不存在", "code": 406}
            # 会议没过期，那么判断该用户是否有参加该会议的条件
            redis_db = redis.Redis(host="43.143.229.40", password="team2111..", port=6379, db=2)
            try:
                res = redis_db.hget(str(user_phone), str(time))
                print('res', res)
                if res is None:
                    print('res111')
                    # 邀请该用户参加会议
                    redis_db.hset(str(user_phone), str(time), str(session_uuid) + ',')
                    # 先拉取一下之前存入的会议人员信息
                    sql_get_people_number = "SELECT users_phone, am_or_pm FROM meets WHERE session_uuid = '{}' LIMIT 1".format(
                        str(session_uuid))
                    db.cursor.execute(sql_get_people_number)
                    data_people_number = db.cursor.fetchone()
                    print('data_people_number', data_people_number)
                    if data_people_number[0] is None:  # 之前没有存入的会议人员信息
                        am_or_pm = data_people_number[1]  # 判断是上午还是下午
                        # 直接添加新的数据
                        insert_data = str(user_phone) + ','
                        sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                   "session_uuid = '{}'".format(str(insert_data),
                                                                                str(session_uuid))
                        db.cursor.execute(sql_insert_people_number)
                        db.conn.commit()
                        redis_db.close()
                        if user_email is not None:
                            # 发送邮件通知
                            sql_find_room = "SELECT m.room_name, m.conference_main_content, m.conference_title, " \
                                            "h.name, h.phone FROM meets as m JOIN host as h ON m.host_uuid = h.theid " \
                                            "WHERE session_uuid = '{}' LIMIT 1".format(
                                str(session_uuid))
                            db.cursor.execute(sql_find_room)
                            data_room_name = db.cursor.fetchone()
                            print('data_room_name', data_room_name)
                            if data_room_name is not None:  # 找到了会议室名称
                                print('sfgsaawfw')
                                room_name = data_room_name[0]  # 会议室名称
                                conference_main_content = data_room_name[1]  # 会议内容
                                conference_title = data_room_name[2]  # 会议标题
                                host_name = data_room_name[3]  # 会议主持人姓名
                                host_phone = data_room_name[4]  # 会议主持人手机号
                                print('__------------__')
                                send_QQ_email_plain(receiver_email=str(user_email), receiver_name=str(user_name),
                                                    mtime=str(time), address=str(room_name), master=str(host_name),
                                                    content=str(conference_main_content), title=str(conference_title),
                                                    user_phone=str(host_phone), am_or_pm=str(am_or_pm))
                        return {"msg": True, "data": "邀请成功", "code": 200}

                    data_people_number = data_people_number[0]  # 获取参加会议的用户的手机号
                    am_or_pm = data_people_number[1]  # 判断是上午还是下午
                    users_phone = str(data_people_number) + str(user_phone) + ','
                    sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                               "session_uuid = '{}'".format(
                        str(users_phone),
                        str(session_uuid))
                    db.cursor.execute(sql_insert_people_number)
                    db.conn.commit()
                    redis_db.close()
                    if user_email is not None:
                        # 发送邮件通知
                        sql_find_room = "SELECT m.room_name, m.conference_main_content, m.conference_title, " \
                                        "h.name, h.phone FROM meets as m JOIN host as h ON m.host_uuid = h.theid " \
                                        "WHERE session_uuid = '{}' LIMIT 1".format(
                            str(session_uuid))
                        db.cursor.execute(sql_find_room)
                        data_room_name = db.cursor.fetchone()
                        if data_room_name is not None:  # 找到了会议室名称
                            room_name = data_room_name[0]  # 会议室名称
                            conference_main_content = data_room_name[1]  # 会议内容
                            conference_title = data_room_name[2]  # 会议标题
                            host_name = data_room_name[3]  # 会议主持人姓名
                            host_phone = data_room_name[4]  # 会议主持人手机号
                            send_QQ_email_plain(receiver_email=str(user_email), receiver_name=str(user_name),
                                                mtime=str(time), address=str(room_name), master=str(host_name),
                                                content=str(conference_main_content), title=str(conference_title),
                                                user_phone=str(host_phone), am_or_pm=str(am_or_pm))
                    return {"msg": True, "data": "邀请成功", "code": 200}
                else:  # 该用户有参加该会议的条件
                    # 进行下一步判断
                    # 将cache中的数据转化为list
                    res = res.decode('utf-8')
                    res_list = res.split(',')
                    if str(session_uuid) in res_list:  # 该用户已经参加了该会议
                        return {"msg": False, "data": "该用户已经参加了该会议", "code": 411}
                    else:  # 该用户没有参加该会议
                        redis_db.hset(str(user_phone), str(time), res + str(session_uuid) + ',')
                        # 先拉取一下之前存入的会议人员信息
                        sql_get_people_number = "SELECT users_phone, am_or_pm FROM meets WHERE session_uuid = '{}' LIMIT 1".format(
                            str(session_uuid))
                        db.cursor.execute(sql_get_people_number)
                        data_people_number = db.cursor.fetchone()
                        if data_people_number[0] is None:  # 之前没有存入的会议人员信息
                            # 直接添加新的数据
                            am_or_pm = data_people_number[1]  # 判断是上午还是下午
                            insert_data = str(user_phone) + ','
                            sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                       "session_uuid = '{}'".format(str(insert_data),
                                                                                    str(session_uuid))
                            db.cursor.execute(sql_insert_people_number)
                            db.conn.commit()
                            redis_db.close()
                            if user_email is not None:
                                # 发送邮件通知
                                sql_find_room = "SELECT m.room_name, m.conference_main_content, m.conference_title, " \
                                                "h.name, h.phone FROM meets as m JOIN host as h ON m.host_uuid = h.theid " \
                                                "WHERE session_uuid = '{}' LIMIT 1".format(
                                    str(session_uuid))
                                db.cursor.execute(sql_find_room)
                                data_room_name = db.cursor.fetchone()
                                if data_room_name is not None:  # 找到了会议室名称
                                    room_name = data_room_name[0]  # 会议室名称
                                    conference_main_content = data_room_name[1]  # 会议内容
                                    conference_title = data_room_name[2]  # 会议标题
                                    host_name = data_room_name[3]  # 会议主持人姓名
                                    host_phone = data_room_name[4]  # 会议主持人手机号
                                    send_QQ_email_plain(receiver_email=str(user_email), receiver_name=str(user_name),
                                                        mtime=str(time), address=str(room_name), master=str(host_name),
                                                        content=str(conference_main_content),
                                                        title=str(conference_title), user_phone=str(host_phone), am_or_pm=str(am_or_pm))
                            return {"msg": True, "data": "邀请成功", "code": 200}
                        data_people_number = data_people_number[0]  # 获取参加会议的用户的手机号
                        am_or_pm = data_people_number[1]  # 判断是上午还是下午
                        users_phone = str(data_people_number) + str(user_phone) + ','
                        sql_insert_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                   "session_uuid = '{}'".format(
                            str(users_phone),
                            str(session_uuid))
                        db.cursor.execute(sql_insert_people_number)
                        db.conn.commit()
                        redis_db.close()
                        if user_email is not None:
                            # 发送邮件通知
                            sql_find_room = "SELECT m.room_name, m.conference_main_content, m.conference_title, " \
                                            "h.name, h.phone FROM meets as m JOIN host as h ON m.host_uuid = h.theid " \
                                            "WHERE session_uuid = '{}' LIMIT 1".format(
                                str(session_uuid))
                            db.cursor.execute(sql_find_room)
                            data_room_name = db.cursor.fetchone()
                            if data_room_name is not None:  # 找到了会议室名称
                                room_name = data_room_name[0]  # 会议室名称
                                conference_main_content = data_room_name[1]  # 会议内容
                                conference_title = data_room_name[2]  # 会议标题
                                host_name = data_room_name[3]  # 会议主持人姓名
                                host_phone = data_room_name[4]  # 会议主持人手机号
                                send_QQ_email_plain(receiver_email=str(user_email), receiver_name=str(user_name),
                                                    mtime=str(time), address=str(room_name), master=str(host_name),
                                                    content=str(conference_main_content), title=str(conference_title),
                                                    user_phone=str(host_phone), am_or_pm=str(am_or_pm))
                        return {"msg": True, "data": "邀请成功", "code": 200}
            except BaseException as e:
                print('error:', str(e))
                return {"msg": False, "error": "网络连接错误，请稍后再试！！！", "code": 403}
    return {"msg": False, "data": "请填写完整数据", "code": 404}


@router.delete('/meets/delete_conference_user', summary="删除该参加会议人员",
               description="通过会议编码和被邀请人手机号，删除该会议人员；会议时间是前端通过get请求保存下来的",
               tags=['会议'])
async def delete_conference_user(conferenceUsers: ConferenceUsers, current_user: str = Depends(verify_user)):
    session_uuid = conferenceUsers.session_uuid  # 会议编码
    user_phone = conferenceUsers.user_phone  # 被邀请人手机号
    user_email = conferenceUsers.user_email  # 被邀请人邮箱
    if session_uuid is not None and user_phone is not None:
        with DatabaseContextManager(mypool) as db:
            # 判断该会议是否过期
            # 获取今天的日期
            try:
                today = datetime.datetime.now().strftime('%Y-%m-%d')
                sql_get_time = "SELECT room_name, am_or_pm FROM meets WHERE session_uuid = '{}' LIMIT 1".format(
                    str(session_uuid))
                db.cursor.execute(sql_get_time)
                name = db.cursor.fetchone()
                sql = "SELECT time FROM `{}` WHERE (am_session_uuid = '{}' OR pm_session_uuid = '{}') LIMIT 1".format(
                    name[0], str(session_uuid), str(session_uuid))
                db.cursor.execute(sql)
                data_time = db.cursor.fetchone()
                if data_time is None:  # 没有该会议
                    return {"msg": False, "data": "没有该会议", 'code': 406}
                time = data_time[0].strftime('%Y-%m-%d')
                if today > time:
                    return {"msg": False, "data": "会议时间已过期", 'code': 410}
                # 开始删除该会议人员
                sql = "SELECT users_phone FROM meets WHERE session_uuid = '{}' LIMIT 1".format(str(session_uuid))
                db.cursor.execute(sql)
                users = db.cursor.fetchone()
                if users[0] is not None:
                    users_phones = users[0].split(',')
                    if str(user_phone) in users_phones:  # 该用户参加了该会议
                        users_phones.remove(str(user_phone))
                        users_phones = ','.join(users_phones)
                        # 更新数据库
                        sql_update_people_number = "UPDATE meets SET users_phone = '{}' WHERE " \
                                                   "session_uuid = '{}'".format(str(users_phones),
                                                                                str(session_uuid))
                        db.cursor.execute(sql_update_people_number)
                        am_or_pm = name[1]
                        # 更新该用户的会议表
                        if am_or_pm == 0:  # 上午会议
                            sql_update_session_uuid = "UPDATE `{}` SET am_session_uuid = NULL, am_time = NULL WHERE " \
                                                      "am_session_uuid = '{}'".format(str(user_phone),
                                                                                      str(session_uuid))
                        elif am_or_pm == 1:  # 下午会议
                            sql_update_session_uuid = "UPDATE `{}` SET pm_session_uuid = NULL, pm_time = NULL WHERE " \
                                                      "pm_session_uuid = '{}'".format(str(user_phone),
                                                                                      str(session_uuid))
                        try:
                            db.cursor.execute(sql_update_session_uuid)
                            db.conn.commit()
                        # 捕获该错误是不是表不存在的错误
                        except BaseException as e:
                            # 判断是什么错误
                            if "doesn't exist" in str(e):
                                db.conn.rollback()  # 先回滚之前的操作
                                db.cursor.execute(sql_update_people_number)
                                db.conn.commit()
                                # 那么说明该用户是外来人员，那么就不用更新数据库，更新redis就行
                                redis_db = redis.Redis(host="43.143.229.40", password="team2111..", port=6379, db=2)
                                users_phone = redis_db.hget(str(user_phone), str(time))
                                users_phone = users_phone.decode('utf-8')
                                users_phone = users_phone.split(',')
                                if str(session_uuid) in users_phone:  # 该用户参加了该会议
                                    users_phone.remove(str(session_uuid))
                                    users_phone = ','.join(users_phone)
                                    redis_db.hset(str(user_phone), str(time), users_phone)
                                    redis_db.close()
                                    if user_email is not None:
                                        # 发送邮件通知
                                        send_email_back(receiver_email=str(user_email),
                                                        receiver_name=str(users_phone),
                                                        mtime=str(time), address=str(name[0]))
                                    return {"msg": True}
                            # 都不是，那么就报错，基本不存在这个可能的
                            return {"msg": False, "error": "网络连接错误，请稍后再试！！！", "code": 403}
                        send_email_back(receiver_email=str(user_email), receiver_name=str(user_phone),
                                        mtime=str(time), address=str(name[0]))
                        return {"msg": True, "data": "删除成功", "code": 200}
                    else:
                        return {"msg": False, "data": "该用户没有参加该会议", "code": 413}
                return {"msg": False, "error": '该会议没有邀请该人员参加', "code": 406}
            except BaseException as e:
                print('error:', str(e))
                return {"msg": False, "error": "网络连接错误，请稍后再试！！！", "code": 403}
    return {"msg": False, "data": "请填写完整数据", "code": 404}


@router.get('/meets/get_all_conference_user', summary="获取所有参加会议的用户",
            description="通过会议编码，获取所有参加该会议的用户；会议时间是前端通过get请求保存下来的",
            tags=['会议'])
async def get_all_conference_user(session_uuid: str, current_user: str = Depends(verify_user)):
    if session_uuid is not None:  # 判断是否有会议编码
        with DatabaseContextManager(mypool) as db:
            try:
                sql_get_time = "SELECT users_phone FROM meets WHERE session_uuid = '{}' LIMIT 1".format(
                    str(session_uuid))
                db.cursor.execute(sql_get_time)
                users = db.cursor.fetchone()
                # print(users)
                if users[0] is not None:  # 有参加该会议的用户
                    users_list = users[0].split(',')
                    users_data = []
                    for i in users_list:
                        try:
                            #  通过用户的user_phone查询用户的信息
                            sql_get_user_info = "SELECT name, department, user_email, gender FROM users WHERE phone = {} LIMIT 1".format(
                                str(i))
                            db.cursor.execute(sql_get_user_info)
                            user_info = db.cursor.fetchone()
                            if user_info is not None:
                                user_name = user_info[0]
                                user_department = user_info[1]
                                user_email = user_info[2]
                                user_gender = user_info[3]
                                phone = str(i)
                                user_data = {"name": user_name, "department": user_department, "email": user_email,
                                             "gender": user_gender, "phone": phone}
                                users_data.append(user_data)
                        except BaseException as e:
                            print('error:', str(e))
                            continue
                    return {"msg": True, "data": users_data, "code": 200}
                return {"msg": False, "error": '该会议没有参加任何人', "code": 406}
            except BaseException as e:
                print('error:', str(e))
                return {"msg": False, "error": "网络连接错误，请稍后再试！！！", "code": 403}
    return {"msg": False, "data": "请填写完整数据", "code": 404}
