from datetime import datetime, date, timedelta
import pandas as pd
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps

from models import db, User, Hotel, RoomType, Sale, DailyRoomAvailability
from forms import (
    LoginForm,
    RegisterForm,
    HotelForm,
    RoomTypeForm,
    AvailabilityForm,
    ProfileForm,
    PasswordChangeForm,
    UserAdminForm,
    BookingEditForm,
)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret'  # 实际项目请改为环境变量
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hotel.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    # 开发模式下：删除旧表并重新创建（仅用于开发）
    if app.config.get('DEBUG', False):
        db.drop_all()
    db.create_all()
    # 默认房型
    if not RoomType.query.first():
        db.session.add_all([
            RoomType(name='大床房', price_per_night=500, total_rooms=20),
            RoomType(name='双床房', price_per_night=520, total_rooms=20),
            RoomType(name='家庭套房', price_per_night=880, total_rooms=8),
            RoomType(name='海景套房', price_per_night=1200, total_rooms=6),
            RoomType(name='商务标间', price_per_night=450, total_rooms=30),
        ])
        db.session.commit()
    # 确保商务标间价格为450（如果之前已创建）
    biz = RoomType.query.filter_by(name='商务标间').first()
    if biz and biz.price_per_night != 450:
        biz.price_per_night = 450
        db.session.commit()
    # 创建默认管理员
    if not User.query.filter_by(username='admin').first():
        u = User(username='admin', email='admin@example.com', role='admin')
        u.set_password('admin123')
        db.session.add(u)
        db.session.commit()

@app.route('/')
@login_required
def index():
    # 仅管理员可查看“最近订单”首页，普通用户跳转到预订界面
    if not admin_required():
        return redirect(url_for('availability'))
    sales = Sale.query.join(RoomType).order_by(Sale.order_date.desc()).limit(20).all()
    return render_template('index.html', sales=sales)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        u = User.query.filter_by(username=form.username.data).first()
        if u and u.check_password(form.password.data):
            login_user(u, remember=form.remember.data)
            return redirect(url_for('index'))
        flash('用户名或密码错误')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('用户名已存在'); return redirect(url_for('register'))
        # 仅当当前用户已登录且为管理员时允许创建管理员账号
        role = 'admin' if current_user.is_authenticated and current_user.role == 'admin' and form.is_admin.data else 'user'
        u = User(username=form.username.data, email=form.email.data, role=role)
        u.set_password(form.password.data)
        db.session.add(u); db.session.commit()
        flash('注册成功'); return redirect(url_for('login'))
    return render_template('register.html', form=form)

def admin_required():
    return current_user.is_authenticated and current_user.role == 'admin'


def admin_only(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not admin_required():
            flash('需要管理员权限')
            return redirect(url_for('index'))
        return view_func(*args, **kwargs)

    return wrapper


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()
    if request.method == 'GET':
        form.username.data = current_user.username
        form.email.data = current_user.email
        form.real_name.data = current_user.real_name
        form.phone.data = current_user.phone
    if form.validate_on_submit():
        # 用户名/邮箱唯一性校验
        if User.query.filter(User.username == form.username.data, User.id != current_user.id).first():
            flash('用户名已被占用')
            return redirect(url_for('profile'))
        if User.query.filter(User.email == form.email.data, User.id != current_user.id).first():
            flash('邮箱已被占用')
            return redirect(url_for('profile'))
        current_user.username = form.username.data
        current_user.email = form.email.data
        current_user.real_name = form.real_name.data
        current_user.phone = form.phone.data
        db.session.commit()
        flash('个人信息已更新')
        return redirect(url_for('profile'))
    return render_template('profile.html', form=form)


@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = PasswordChangeForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.old_password.data):
            flash('原密码错误')
            return redirect(url_for('change_password'))
        current_user.set_password(form.new_password.data)
        db.session.commit()
        flash('密码已修改，请重新登录')
        logout_user()
        return redirect(url_for('login'))
    return render_template('change_password.html', form=form)

@app.route('/hotels', methods=['GET', 'POST'])
@login_required
def hotels():
    # 单酒店模式，关闭酒店管理入口
    flash('单酒店模式，已关闭酒店管理功能'); return redirect(url_for('index'))

@app.route('/hotels/<int:hotel_id>/delete', methods=['POST'])
@login_required
def delete_hotel(hotel_id):
    if not admin_required():
        flash('需要管理员权限'); return redirect(url_for('index'))
    hotel = Hotel.query.get_or_404(hotel_id)
    db.session.delete(hotel)
    db.session.commit()
    flash('已删除酒店')
    return redirect(url_for('index'))

@app.route('/room_types', methods=['GET', 'POST'])
@login_required
def room_types():
    if not admin_required():
        flash('需要管理员权限'); return redirect(url_for('index'))
    
    room_types_list = RoomType.query.order_by(RoomType.name).all()
    today = date.today()
    
    # 获取日期范围参数（默认未来30天，可查看过去）
    days_back = request.args.get('days_back', 0, type=int)  # 过去多少天
    days_ahead = request.args.get('days_ahead', 30, type=int)  # 未来多少天
    
    start_date = today - timedelta(days=days_back)
    end_date = today + timedelta(days=days_ahead)
    
    # 生成日期列表（从过去到未来）
    total_days = days_back + days_ahead + 1
    date_list = [start_date + timedelta(days=x) for x in range(total_days)]
    
    # 获取所有已设置的每日房间数（用于覆盖总房量）
    daily_room_settings = {}
    for d in date_list:
        for rt in room_types_list:
            setting = DailyRoomAvailability.query.filter_by(
                room_type_id=rt.id,
                date=d
            ).first()
            if setting:
                daily_room_settings[(rt.id, d)] = setting.available_rooms
    
    # 计算每一天每种房型的剩余数量（排除已退订订单）
    daily_availability = []
    for d in date_list:
        day_data = {'date': d, 'room_types': []}
        for rt in room_types_list:
            # 获取该日期该房型的可用房间数（如果有设置则使用设置值，否则使用总房量）
            available_rooms = daily_room_settings.get((rt.id, d), rt.total_rooms)
            
            # 计算该日期已预订的间数（查询与该日期有重叠的订单，且未退订）
            booked = db.session.query(db.func.sum(Sale.rooms)).filter(
                Sale.room_type_id == rt.id,
                Sale.check_out_date > d,
                Sale.check_in_date <= d,
                Sale.status != 'cancelled'
            ).scalar() or 0
            remaining = max(available_rooms - booked, 0)
            day_data['room_types'].append({
                'room_type': rt,
                'booked': booked,
                'remaining': remaining,
                'available_rooms': available_rooms,  # 该日期的可用房间数（可能被覆盖）
                'is_custom': (rt.id, d) in daily_room_settings  # 是否使用了自定义值
            })
        daily_availability.append(day_data)
    
    # 处理更新请求
    if request.method == 'POST':
        # 更新总房量
        room_type_id = request.form.get('room_type_id')
        new_total = request.form.get('total_rooms')
        if room_type_id and new_total:
            try:
                rt = RoomType.query.get(int(room_type_id))
                if rt:
                    rt.total_rooms = int(new_total)
                    db.session.commit()
                    flash(f'已更新 {rt.name} 的总房量为 {new_total}')
                    return redirect(url_for('room_types', days_back=days_back, days_ahead=days_ahead))
            except (ValueError, TypeError):
                flash('更新失败，请检查输入')
        
        # 更新特定日期的房间数
        date_str = request.form.get('date')
        room_type_id_daily = request.form.get('room_type_id_daily')
        available_rooms = request.form.get('available_rooms')
        if date_str and room_type_id_daily and available_rooms:
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                rt = RoomType.query.get(int(room_type_id_daily))
                if rt:
                    # 查找或创建该日期的设置
                    setting = DailyRoomAvailability.query.filter_by(
                        room_type_id=rt.id,
                        date=target_date
                    ).first()
                    if setting:
                        setting.available_rooms = int(available_rooms)
                    else:
                        setting = DailyRoomAvailability(
                            room_type_id=rt.id,
                            date=target_date,
                            available_rooms=int(available_rooms)
                        )
                        db.session.add(setting)
                    db.session.commit()
                    flash(f'已更新 {rt.name} 在 {date_str} 的可用房间数为 {available_rooms}')
                    return redirect(url_for('room_types', days_back=days_back, days_ahead=days_ahead))
            except (ValueError, TypeError) as e:
                flash(f'更新失败：{str(e)}')
        
        # 删除特定日期的自定义设置（恢复为总房量）
        delete_date = request.form.get('delete_date')
        delete_room_type_id = request.form.get('delete_room_type_id')
        if delete_date and delete_room_type_id:
            try:
                target_date = datetime.strptime(delete_date, '%Y-%m-%d').date()
                setting = DailyRoomAvailability.query.filter_by(
                    room_type_id=int(delete_room_type_id),
                    date=target_date
                ).first()
                if setting:
                    db.session.delete(setting)
                    db.session.commit()
                    flash(f'已删除该日期的自定义设置，恢复为总房量')
                    return redirect(url_for('room_types', days_back=days_back, days_ahead=days_ahead))
            except (ValueError, TypeError) as e:
                flash(f'删除失败：{str(e)}')
    
    return render_template('room_types.html', 
                         room_types_list=room_types_list,
                         daily_availability=daily_availability,
                         days_back=days_back,
                         days_ahead=days_ahead,
                         start_date=start_date,
                         end_date=end_date,
                         today=today)

@app.route('/stats')
@login_required
def stats():
    if not admin_required():
        flash('需要管理员权限'); return redirect(url_for('index'))
    # 仅统计已完成的订单（completed），营业额和销量都以完成订单为准
    qs = Sale.query.join(RoomType).filter(Sale.status == 'completed').all()
    if not qs: return render_template('stats.html', chart_data={}, room_type_chart_data={})
    
    # 准备数据 - 按入住日期统计，而不是订单日期
    data_list = []
    for s in qs:
        check_in = pd.to_datetime(s.check_in_date)
        check_out = pd.to_datetime(s.check_out_date)
        # 计算订单的总天数
        total_nights = (check_out - check_in).days
        # 每天的平均收入
        daily_revenue = s.revenue / total_nights if total_nights > 0 else s.revenue
        # 为订单的每一天创建一条记录
        current_date = check_in
        while current_date < check_out:
            data_list.append({
                'date': current_date.date(),
                'revenue': daily_revenue,  # 收入平均分配到每一天
                'nights': 1,  # 每天算1间夜
                'rooms': s.rooms,  # 预订间数
                'room_type': s.room_type.name if s.room_type else '未知'
            })
            current_date += timedelta(days=1)
    
    df = pd.DataFrame(data_list)
    if len(df) > 0:
        df['date'] = pd.to_datetime(df['date'])
    
    # 确定日期范围：使用数据所在月份，或当前月份
    if len(df) > 0:
        # 使用最早入住日期所在的月份
        earliest_checkin = df['date'].min()
        min_date = pd.Timestamp(earliest_checkin.year, earliest_checkin.month, 1)  # 月初
        # 计算该月的最后一天
        if earliest_checkin.month == 12:
            max_date = pd.Timestamp(earliest_checkin.year, 12, 31)
        else:
            max_date = pd.Timestamp(earliest_checkin.year, earliest_checkin.month + 1, 1) - timedelta(days=1)
    else:
        # 如果没有数据，使用当前月份
        today = date.today()
        min_date = pd.Timestamp(today.year, today.month, 1)
        if today.month == 12:
            max_date = pd.Timestamp(today.year, 12, 31)
        else:
            max_date = pd.Timestamp(today.year, today.month + 1, 1) - timedelta(days=1)
    
    # 生成完整的日期范围（该月的所有日期）
    all_dates = pd.date_range(start=min_date, end=max_date, freq='D')
    all_dates_list = [d.date() for d in all_dates]
    
    # 图表1：按日期和房型分组的柱状图
    df_room_type = df.groupby(['date', 'room_type']).agg({
        'rooms': 'sum'
    }).reset_index()
    
    # 获取所有房型
    all_room_types = sorted(df['room_type'].unique()) if len(df) > 0 else []
    
    # 构建柱状图数据
    room_type_chart_data = {
        'labels': [d.strftime('%Y-%m-%d') for d in all_dates_list],
        'datasets': []
    }
    
    colors = ['#4e79a7', '#f28e2b', '#e15759', '#76b7b2', '#59a14f', '#edc948', '#af7aa1', '#ff9d9a']
    for idx, rt in enumerate(all_room_types):
        rt_data = []
        for d in all_dates_list:
            d_pd = pd.Timestamp(d)
            val = df_room_type[(df_room_type['date'].dt.date == d) & (df_room_type['room_type'] == rt)]
            # 转换为 Python 原生 int 类型
            sum_val = int(val['rooms'].sum()) if not val.empty else 0
            rt_data.append(sum_val)
        
        room_type_chart_data['datasets'].append({
            'label': rt,
            'data': rt_data,
            'backgroundColor': colors[idx % len(colors)]
        })
    
    # 图表2：按日期的总收入折线图
    by_date = df.groupby('date').agg({
        'revenue': 'sum'
    }).reset_index()
    
    # 为所有日期填充收入数据（没有订单的日期为0）
    revenue_dict = {row['date'].date(): float(row['revenue']) for _, row in by_date.iterrows()}
    revenue_list = [float(revenue_dict.get(d, 0)) for d in all_dates_list]
    
    revenue_chart_data = {
        'labels': [d.strftime('%Y-%m-%d') for d in all_dates_list],
        'revenue': revenue_list
    }
    
    return render_template('stats.html', 
                         room_type_chart_data=room_type_chart_data,
                         revenue_chart_data=revenue_chart_data)


@app.route('/my_bookings')
@login_required
def my_bookings():
    """普通用户查看自己的预订记录"""
    bookings = Sale.query.filter_by(customer_id=str(current_user.id)).order_by(Sale.check_in_date.desc()).all()
    return render_template('my_bookings.html', bookings=bookings)


@app.route('/my_bookings/<int:booking_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_my_booking(booking_id):
    """普通用户维护自己的入住信息"""
    booking = Sale.query.get_or_404(booking_id)
    if booking.customer_id != str(current_user.id):
        flash('不能编辑他人的订单')
        return redirect(url_for('my_bookings'))

    if booking.status in ('cancelled', 'completed'):
        flash('该订单状态不可修改')
        return redirect(url_for('my_bookings'))

    if request.method == 'POST':
        booking.check_in_name = request.form.get('check_in_name')
        booking.check_in_id = request.form.get('check_in_id')
        booking.contact = request.form.get('contact')
        db.session.commit()
        flash('入住信息已更新')
        return redirect(url_for('my_bookings'))

    return render_template('edit_my_booking.html', booking=booking)


@app.route('/my_bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required
def cancel_my_booking(booking_id):
    """普通用户退订自己的订单"""
    booking = Sale.query.get_or_404(booking_id)
    if booking.customer_id != str(current_user.id):
        flash('不能操作他人的订单')
        return redirect(url_for('my_bookings'))

    if booking.status in ('cancelled', 'completed'):
        flash('该订单已无法退订')
        return redirect(url_for('my_bookings'))

    # 这里可以根据业务需要增加限制，例如已入住日期前N天不可退订等
    booking.status = 'cancelled'
    db.session.commit()
    flash('订单已退订')
    return redirect(url_for('my_bookings'))


@app.route('/admin/users')
@login_required
@admin_only
def admin_users():
    """管理员查看所有用户"""
    users = User.query.order_by(User.id).all()
    return render_template('admin_users.html', users=users)


@app.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_only
def admin_edit_user(user_id):
    """管理员编辑用户信息/角色"""
    user = User.query.get_or_404(user_id)
    form = UserAdminForm()
    if request.method == 'GET':
        form.username.data = user.username
        form.email.data = user.email
        form.role.data = user.role
        form.real_name.data = user.real_name
        form.phone.data = user.phone
    if form.validate_on_submit():
        if User.query.filter(User.username == form.username.data, User.id != user.id).first():
            flash('用户名已被占用')
            return redirect(url_for('admin_edit_user', user_id=user.id))
        if User.query.filter(User.email == form.email.data, User.id != user.id).first():
            flash('邮箱已被占用')
            return redirect(url_for('admin_edit_user', user_id=user.id))
        user.username = form.username.data
        user.email = form.email.data
        user.role = form.role.data
        user.real_name = form.real_name.data
        user.phone = form.phone.data
        db.session.commit()
        flash('用户信息已更新')
        return redirect(url_for('admin_users'))
    return render_template('admin_edit_user.html', form=form, user=user)


@app.route('/admin/bookings')
@login_required
@admin_only
def admin_bookings():
    """管理员查看所有预订"""
    bookings = Sale.query.join(RoomType).order_by(Sale.order_date.desc()).all()
    return render_template('admin_bookings.html', bookings=bookings)


@app.route('/admin/bookings/<int:booking_id>/status', methods=['POST'])
@login_required
@admin_only
def admin_update_booking_status(booking_id):
    """管理员修改预订状态：确认/取消/完成"""
    booking = Sale.query.get_or_404(booking_id)
    new_status = request.form.get('status')
    if new_status in ('pending', 'confirmed', 'cancelled', 'completed'):
        booking.status = new_status
        db.session.commit()
        flash('订单状态已更新')
    else:
        flash('无效的状态')
    return redirect(url_for('admin_bookings'))


@app.route('/admin/bookings/<int:booking_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_only
def admin_edit_booking(booking_id):
    """管理员编辑预订信息"""
    booking = Sale.query.get_or_404(booking_id)
    form = BookingEditForm()
    if request.method == 'GET':
        form.check_in_date.data = booking.check_in_date
        form.check_out_date.data = booking.check_out_date
        form.rooms.data = booking.rooms
        form.status.data = booking.status
        form.notes.data = booking.notes
    if form.validate_on_submit():
        if form.check_out_date.data <= form.check_in_date.data:
            flash('离店日期必须晚于入住日期')
            return redirect(url_for('admin_edit_booking', booking_id=booking.id))
        booking.check_in_date = form.check_in_date.data
        booking.check_out_date = form.check_out_date.data
        booking.rooms = form.rooms.data
        booking.status = form.status.data
        booking.notes = form.notes.data
        db.session.commit()
        flash('订单已更新')
        return redirect(url_for('admin_bookings'))
    return render_template('admin_edit_booking.html', form=form, booking=booking)


@app.route('/admin/room_types')
@login_required
@admin_only
def admin_room_types():
    """管理员房型列表（状态管理入口）"""
    room_types = RoomType.query.order_by(RoomType.name).all()
    return render_template('admin_room_types.html', room_types=room_types)


@app.route('/admin/room_types/<int:rt_id>/status', methods=['POST'])
@login_required
@admin_only
def admin_update_room_type_status(rt_id):
    """管理员修改房型状态：可用/维护/停售"""
    rt = RoomType.query.get_or_404(rt_id)
    status = request.form.get('status')
    if status in ('available', 'maintenance', 'closed'):
        rt.status = status
        db.session.commit()
        flash('房型状态已更新')
    else:
        flash('无效的状态')
    return redirect(url_for('admin_room_types'))


@app.route('/admin/room_types/<int:rt_id>/delete', methods=['POST'])
@login_required
@admin_only
def admin_delete_room_type(rt_id):
    """管理员删除房型"""
    rt = RoomType.query.get_or_404(rt_id)
    db.session.delete(rt)
    db.session.commit()
    flash('房型已删除')
    return redirect(url_for('admin_room_types'))

@app.route('/availability', methods=['GET', 'POST'])
@login_required
def availability():
    form = AvailabilityForm()
    room_types = RoomType.query.filter_by(status='available').order_by(RoomType.name).all()
    form.room_type_id.choices = [(r.id, f"{r.name} (￥{r.price_per_night:.0f}/晚)") for r in room_types]
    availability_data = []
    # 默认查询今天到明天
    default_check_in = date.today()
    default_check_out = default_check_in + timedelta(days=1)
    query_check_in = default_check_in
    query_check_out = default_check_out

    def calc_remaining(ci, co):
        result = []
        for rt in room_types:
            booked = db.session.query(db.func.sum(Sale.rooms)).filter(
                Sale.room_type_id == rt.id,
                Sale.check_out_date > ci,
                Sale.check_in_date < co,
                Sale.status != 'cancelled'
            ).scalar() or 0
            remaining = max(rt.total_rooms - booked, 0)
            result.append({'room_type': rt, 'remaining': remaining})
        return result

    if form.validate_on_submit():
        check_in = form.check_in_date.data
        check_out = form.check_out_date.data
        if check_out <= check_in:
            flash('离店日期必须晚于入住日期'); return redirect(url_for('availability'))
        nights = (check_out - check_in).days
        availability_data = calc_remaining(check_in, check_out)
        # 如果有余量且提交创建订单
        rt_selected = RoomType.query.get(form.room_type_id.data)
        if rt_selected:
            booked_selected = db.session.query(db.func.sum(Sale.rooms)).filter(
                Sale.room_type_id == rt_selected.id,
                Sale.check_out_date > check_in,
                Sale.check_in_date < check_out,
                Sale.status != 'cancelled'
            ).scalar() or 0
            remaining_selected = max(rt_selected.total_rooms - booked_selected, 0)
            if remaining_selected >= form.rooms.data:
                revenue = rt_selected.price_per_night * nights * form.rooms.data
                db.session.add(Sale(
                    customer_id=str(current_user.id),
                    customer_name=current_user.username,
                    contact=None,
                    member_level=None,
                    order_date=datetime.utcnow().date(),
                    room_type_id=rt_selected.id,
                    check_in_date=check_in,
                    check_out_date=check_out,
                    nights=nights,
                    rooms=form.rooms.data,
                    price_per_night=rt_selected.price_per_night,
                    revenue=revenue,
                    notes=form.notes.data,
                    status='pending',
                ))
                db.session.commit()
                flash('预订已提交')
                return redirect(url_for('availability'))
            else:
                flash('余量不足，换个日期或房型试试')
    else:
        # 初次进入或表单未提交，展示默认日期的余量
        availability_data = calc_remaining(default_check_in, default_check_out)
        form.check_in_date.data = default_check_in
        form.check_out_date.data = default_check_out
    return render_template('availability.html', form=form, availability_data=availability_data)

@app.route('/api/room_remaining')
@login_required
def api_room_remaining():
    try:
        ci_str = request.args.get('check_in')
        co_str = request.args.get('check_out')
        if ci_str and co_str:
            check_in = datetime.fromisoformat(ci_str).date()
            check_out = datetime.fromisoformat(co_str).date()
        else:
            check_in = date.today()
            check_out = check_in + timedelta(days=1)
        if check_out <= check_in:
            return {'error': 'check_out must be after check_in'}, 400
    except Exception:
        return {'error': 'invalid date format, use YYYY-MM-DD'}, 400

    room_types = RoomType.query.filter_by(status='available').order_by(RoomType.name).all()
    data = []
    for rt in room_types:
        booked = db.session.query(db.func.sum(Sale.rooms)).filter(
            Sale.room_type_id == rt.id,
            Sale.check_out_date > check_in,
            Sale.check_in_date < check_out,
            Sale.status != 'cancelled'
        ).scalar() or 0
        remaining = max(rt.total_rooms - booked, 0)
        data.append({
            'room_type_id': rt.id,
            'room_type': rt.name,
            'price_per_night': float(rt.price_per_night),
            'total_rooms': int(rt.total_rooms),
            'remaining': int(remaining)
        })
    return {'check_in': str(check_in), 'check_out': str(check_out), 'data': data}

# 已删除的路由，重定向到首页
@app.route('/sales')
@app.route('/sales/<int:sale_id>')
@app.route('/sales/<int:sale_id>/delete')
@login_required
def removed_routes():
    flash('该功能已移除'); return redirect(url_for('index'))


if __name__ == '__main__':
    # 使用8080端口，避免运营商过滤
    app.run(host='0.0.0.0', port=8080, debug=True)