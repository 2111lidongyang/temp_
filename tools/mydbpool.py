import pymysql
from DBUtils.PooledDB import PooledDB
# from dbutils.pooled_db import PooledDB


class DatabaseConnectionPool:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_pool(*args, **kwargs)
        return cls._instance

    def _init_pool(self, host, port, user, password, db, maxconnections=10, mincached=2, maxcached=5, maxshared=3,
                   blocking=True, maxusage=None, setsession=None, reset=True):
        self.pool = PooledDB(
            creator=pymysql,  # 使用链接数据库的模块
            maxconnections=maxconnections,  # 连接池允许的最大连接数，0和None表示不限制连接数
            mincached=mincached,  # 初始化时，链接池中至少创建的空闲的链接，0表示不创建
            maxcached=maxcached,  # 链接池中最多闲置的链接，0和None不限制
            maxshared=maxshared,  # 链接池中最多共享的链接数量，0和None表示全部共享。PS: 无用，因为pymysql的threadsafety为1，不可共享
            blocking=blocking,  # 连接池中如果没有可用连接后，是否阻塞等待。True，等待；False，不等待然后报错
            maxusage=maxusage,  # 一个链接最多被重复使用的次数，None表示无限制
            setsession=setsession,  # 开始会话前执行的命令列表。如：["set datestyle to ...", "set time zone ..."]
            reset=reset,  # 用完是否释放至空闲池, True释放；False不释放，直接关闭连接
            host=host,
            port=port,
            user=user,
            password=password,
            db=db
        )

    def get_connection(self, **kwargs):
        # 允许在获取连接时传入额外的参数（如host, port, user等），但这些参数应该只在创建连接池时使用
        # 这里的kwargs参数仅用于演示目的，实际使用时可能不需要
        return self.pool.connection(**kwargs)


class DatabaseContextManager:
    def __init__(self, pool):
        self.pool = pool
        self.conn = None
        self.cursor = None

    def __enter__(self):
        self.conn = self.pool.get_connection()
        self.cursor = self.conn.cursor()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()  # 将连接放回到连接池中


# 创建一个连接池实例（由于是单例，所以多次创建会返回同一个实例）,外面直接调用这个实例即可
pool = DatabaseConnectionPool(host='43.143.229.40', port=3306, user='root', password='team2111..', db='conference_room')
