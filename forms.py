from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, IntegerField, FloatField, SelectField, DateField
from wtforms.validators import DataRequired, Email, Length, NumberRange


class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    remember = BooleanField('记住我')


class RegisterForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired(), Length(min=6)])
    is_admin = BooleanField('设为管理员')


class HotelForm(FlaskForm):
    name = StringField('酒店名', validators=[DataRequired()])
    city = StringField('城市')
    star = IntegerField('星级', validators=[NumberRange(min=1, max=5)])


class SaleForm(FlaskForm):
    # 客户信息
    customer_id = StringField('客户 ID')
    customer_name = StringField('客户姓名', validators=[DataRequired()])
    contact = StringField('联系方式')
    member_level = SelectField(
        '会员等级',
        choices=[('', '请选择'), ('普通', '普通'), ('银卡', '银卡'), ('金卡', '金卡'), ('白金', '白金'), ('钻石', '钻石')],
    )
    # 订单信息
    order_date = DateField('订单日期', validators=[DataRequired()])
    room_type_id = SelectField('房型', coerce=int, validators=[DataRequired()])
    check_in_date = DateField('入住日期', validators=[DataRequired()])
    check_out_date = DateField('离店日期', validators=[DataRequired()])
    rooms = IntegerField('预订间数', validators=[DataRequired(), NumberRange(min=1, max=20)])
    nights = IntegerField('间夜（单订单）', validators=[DataRequired()])
    price_per_night = FloatField('单价（元 / 晚）', validators=[DataRequired()])
    revenue = FloatField('订单收入', validators=[DataRequired()])
    notes = StringField('备注 / 跟进')


class AvailabilityForm(FlaskForm):
    check_in_date = DateField('入住日期', validators=[DataRequired()])
    check_out_date = DateField('离店日期', validators=[DataRequired()])
    room_type_id = SelectField('房型', coerce=int, validators=[DataRequired()])
    rooms = IntegerField('预订间数', validators=[DataRequired(), NumberRange(min=1, max=20)])
    notes = StringField('备注 / 需求')


class RoomTypeForm(FlaskForm):
    total_rooms = IntegerField('总房量', validators=[DataRequired(), NumberRange(min=1)])


class ProfileForm(FlaskForm):
    """普通用户修改个人信息"""

    username = StringField('用户名', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    real_name = StringField('真实姓名')
    phone = StringField('手机号')


class PasswordChangeForm(FlaskForm):
    """修改密码"""

    old_password = PasswordField('原密码', validators=[DataRequired()])
    new_password = PasswordField('新密码', validators=[DataRequired(), Length(min=6)])


class UserAdminForm(FlaskForm):
    """管理员编辑用户信息 / 角色"""

    username = StringField('用户名', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    role = SelectField('角色', choices=[('user', '普通用户'), ('admin', '管理员')])
    real_name = StringField('真实姓名')
    phone = StringField('手机号')


class BookingEditForm(FlaskForm):
    """管理员编辑预订"""

    check_in_date = DateField('入住日期', validators=[DataRequired()])
    check_out_date = DateField('离店日期', validators=[DataRequired()])
    rooms = IntegerField('预订间数', validators=[DataRequired(), NumberRange(min=1, max=20)])
    status = SelectField(
        '状态',
        choices=[
            ('pending', '待确认'),
            ('confirmed', '已确认'),
            ('cancelled', '已取消'),
            ('completed', '已完成'),
        ],
    )
    notes = StringField('备注')