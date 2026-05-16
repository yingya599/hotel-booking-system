"""重置数据库脚本 - 删除旧数据库并重新创建"""
import os
from app import app, db
from models import User, Hotel, Sale

with app.app_context():
    # 删除所有表
    db.drop_all()
    # 重新创建所有表
    db.create_all()
    # 创建默认管理员
    if not User.query.filter_by(username='admin').first():
        u = User(username='admin', email='admin@example.com', role='admin')
        u.set_password('admin123')
        db.session.add(u)
        db.session.commit()
    print("数据库已重置！")
    print("默认管理员账户：")
    print("  用户名：admin")
    print("  密码：admin123")

