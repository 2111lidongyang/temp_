import os

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from conference import conference_api
from fastapi_cdn_host import monkey_patch_for_docs_ui
import uvicorn
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import time

from tools.generate_qr_code import create_qr_code
from tools.minios import MinioCommand
from tools.mydbpool import pool as mypool, DatabaseContextManager
from tools.tokens import generate_token_by_session_uuid

app = FastAPI()
monkey_patch_for_docs_ui(app)

# 2、声明一个 源 列表；重点：要包含跨域的客户端 源
origins = ['*']

# 3、配置 CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # 允许访问的源
    allow_credentials=True,  # 支持 cookie
    allow_methods=["*"],  # 允许使用的请求方法
    allow_headers=["*"]  # 允许携带的 Headers
)

app.include_router(conference_api.router)

"""
终端运行该命令启动后端接口服务：uvicorn main:app --reload --port 8080
"""

# 创建调度器
scheduler = AsyncIOScheduler()


async def job(time_flag):
    print("任务正在运行...")
    # 获取当前时间
    now = time.strftime('%Y-%m-%d', time.localtime(time.time()))
    print(f"当前时间：{now}")
    # 连接minio
    m = MinioCommand(ip="43.143.229.40", api_port="9000", access_key="GFRTW6X53IYFASR3FN2Q",
                     secret_key="NE1+SErpSxo+hABqdhPEwIlkEMz22x02t22y+8XF")
    # 去meets表中查询快开始的会议，生成访客二维码，并通知用户
    with DatabaseContextManager(mypool) as db:
        if time_flag == 1:
            # 9点的会议
            now_time = now + "09:00:00"
            sql = "SELECT session_uuid, room_name FROM meets WHERE meet_time = '{}'".format(now_time)
            try:
                db.cursor.execute(sql)
                meets_data = db.cursor.fetchall()
                if len(meets_data) > 0:
                    for meet in meets_data:
                        session_uuid = meet[0]  # 会议ID
                        room_name = meet[1]  # 会议室名称
                        session_uuid_new = str(session_uuid) + "&" + str(room_name)  # 会议ID_会议室名称
                        # 生成token
                        token = generate_token_by_session_uuid(session_uuid_new)
                        # 生成访客二维码
                        if create_qr_code(token):
                            # 上传到minio
                            meet_code_name = str(room_name) + "_" + str(now_time) + ".png"
                            if m.UploadObject(meet_code_name, "taijiavatar", r'qrcode.png'):
                                print('会议邀请码上传minio成功')
                                avatar_url = 'http://43.143.229.40:9000/taijiavatar/' + meet_code_name
                                print(avatar_url)
                                os.remove(r'qrcode.png')
                                # 二维码链接保存到meets表中
                                update_code_url = "UPDATE meets SET visitor_qr_code_url = '{}' WHERE session_uuid = '{}'".format(
                                    avatar_url, session_uuid)
                                try:
                                    db.cursor.execute(update_code_url)
                                    db.conn.commit()
                                except BaseException as e:
                                    print('error:', str(e))
                                    db.conn.rollback()
                                    continue
                            # 通知该会议的参会者、主持人等
                            else:
                                print('会议邀请码上传minio失败')
                else:
                    print('没有快开始的会议')
                    return
            except Exception as e:
                print('error:', e)
                return
        elif time_flag == 2:
            # 13点的会议
            now_time = now + "13:00:00"
            print(f"当前时间：{now_time}")
            sql = "SELECT session_uuid, room_name FROM meets WHERE meet_time = '{}'".format(now_time)
            try:
                db.cursor.execute(sql)
                meets_data = db.cursor.fetchall()
                print('len', len(meets_data))
                if len(meets_data) > 0:
                    for meet in meets_data:
                        session_uuid = meet[0]  # 会议ID
                        room_name = meet[1]  # 会议室名称
                        session_uuid_new = str(session_uuid) + "&" + str(room_name)  # 会议ID_会议室名称
                        # 生成token
                        token = generate_token_by_session_uuid(session_uuid_new)
                        # 生成访客二维码
                        if create_qr_code(token):
                            # 上传到minio
                            meet_code_name = str(room_name) + "_" + str(now_time) + ".png"
                            if m.UploadObject(meet_code_name, "taijiavatar", r'qrcode.png'):
                                print('会议邀请码上传minio成功')
                                avatar_url = 'http://43.143.229.40:9000/taijiavatar/' + meet_code_name
                                print(avatar_url)
                                os.remove(r'qrcode.png')
                                # 二维码链接保存到meets表中
                                update_code_url = "UPDATE meets SET visitor_qr_code_url = '{}' WHERE session_uuid = '{}'".format(
                                    avatar_url, session_uuid)
                                try:
                                    db.cursor.execute(update_code_url)
                                    db.conn.commit()
                                except BaseException as e:
                                    print('error:', str(e))
                                    db.conn.rollback()
                                    continue
                            # 通知该会议的参会者、主持人等
                            else:
                                print('会议邀请码上传minio失败')
                else:
                    print('没有快开始的会议')
                    return
            except Exception as e:
                print('error:', e)
                return
        else:
            return


# # 每天的特定时间运行任务
scheduler.add_job(job, 'cron', hour=8, minute=30, args=[1])  # 每天08:30运行
scheduler.add_job(job, 'cron', hour=14, minute=10, args=[2])  # 每天12:30运行

# 启动调度器
# scheduler.start()

if __name__ == '__main__':
    uvicorn.run("main:app", port=8080, reload=True)
