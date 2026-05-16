from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default="user")  # admin / user
    # 额外用户资料
    real_name = db.Column(db.String(64))
    phone = db.Column(db.String(32))

    def set_password(self, pwd):
        self.password_hash = generate_password_hash(pwd)

    def check_password(self, pwd):
        return check_password_hash(self.password_hash, pwd)


class Hotel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    city = db.Column(db.String(64))
    star = db.Column(db.Integer)


class RoomType(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    price_per_night = db.Column(db.Float, nullable=False, default=0)
    total_rooms = db.Column(db.Integer, nullable=False, default=1)
    # 房型状态：可用/维护/停售
    status = db.Column(db.String(20), nullable=False, default="available")  # available / maintenance / closed


class DailyRoomAvailability(db.Model):
    """每天每种房型的可用房间数（覆盖总房量）"""
    id = db.Column(db.Integer, primary_key=True)
    room_type_id = db.Column(db.Integer, db.ForeignKey('room_type.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    available_rooms = db.Column(db.Integer, nullable=False)  # 该日期该房型的可用房间数
    room_type = db.relationship('RoomType', backref='daily_availability')
    __table_args__ = (db.UniqueConstraint('room_type_id', 'date', name='unique_room_date'),)


class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # 客户信息
    customer_id = db.Column(db.String(64))  # 客户 ID（这里存 User.id 即可）
    customer_name = db.Column(db.String(120), nullable=False)  # 客户姓名
    contact = db.Column(db.String(120))  # 联系方式
    member_level = db.Column(db.String(32))  # 会员等级
    # 订单信息
    order_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)  # 订单日期
    room_type_id = db.Column(db.Integer, db.ForeignKey('room_type.id'), nullable=False)  # 房型
    check_in_date = db.Column(db.Date, nullable=False)  # 入住日期
    check_out_date = db.Column(db.Date, nullable=False)  # 离店日期
    nights = db.Column(db.Integer, nullable=False)  # 间夜（单订单）
    rooms = db.Column(db.Integer, nullable=False, default=1)  # 预订间数
    price_per_night = db.Column(db.Float, nullable=False)  # 单价（元 / 晚）
    revenue = db.Column(db.Float, nullable=False)  # 订单收入
    notes = db.Column(db.Text)  # 备注 / 跟进

    # 订单状态与入住信息
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending / confirmed / cancelled / completed
    check_in_name = db.Column(db.String(120))  # 入住人姓名
    check_in_id = db.Column(db.String(64))  # 证件号

    room_type = db.relationship('RoomType', backref='sales')