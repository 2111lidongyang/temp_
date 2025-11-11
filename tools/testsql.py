# # 使用 with 语句自动管理游标和连接
# from tools.test import DatabaseContextManager, pool
# from threading import Thread
#
#
# def test_sql():
#     with DatabaseContextManager(pool) as db:
#         print('我是{}中的数据库连接'.format(db.pool), db)
#         db.cursor.execute("SELECT * FROM tb_user")
#         data = db.cursor.fetchall()
#         print(data)
#
#
# for i in range(5):
#     print('我是线程：', i)
#     t = Thread(target=test_sql)
#     t.start()
# 0x000002C30343E550