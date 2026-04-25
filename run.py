import os
from app import create_app, db
from app.models import User, Facility, UserRole, UserStatus, VerificationStatus

app = create_app(os.getenv('FLASK_ENV') or 'default')

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Facility': Facility
    }

@app.cli.command('init-db')
def init_db():
    db.create_all()
    print('Database initialized.')

@app.cli.command('seed-data')
def seed_data():
    existing_facilities = Facility.query.count()
    if existing_facilities > 0:
        print('Facility data already exists.')
        return
    
    facilities_data = [
        {'name': '空调', 'icon': 'fa-snowflake', 'category': '电器', 'description': '中央空调或独立空调'},
        {'name': '洗衣机', 'icon': 'fa-tshirt', 'category': '电器', 'description': '全自动洗衣机'},
        {'name': '冰箱', 'icon': 'fa-igloo', 'category': '电器', 'description': '冷藏冷冻冰箱'},
        {'name': '电视', 'icon': 'fa-tv', 'category': '电器', 'description': '液晶电视'},
        {'name': '热水器', 'icon': 'fa-shower', 'category': '电器', 'description': '燃气或电热水器'},
        {'name': '微波炉', 'icon': 'fa-microwave', 'category': '电器', 'description': '微波炉'},
        {'name': '电磁炉', 'icon': 'fa-fire', 'category': '电器', 'description': '电磁炉'},
        
        {'name': '床', 'icon': 'fa-bed', 'category': '家具', 'description': '双人床或单人床'},
        {'name': '衣柜', 'icon': 'fa-door-closed', 'category': '家具', 'description': '储物柜或衣柜'},
        {'name': '书桌', 'icon': 'fa-table', 'category': '家具', 'description': '书桌或餐桌'},
        {'name': '椅子', 'icon': 'fa-chair', 'category': '家具', 'description': '座椅'},
        {'name': '沙发', 'icon': 'fa-couch', 'category': '家具', 'description': '沙发'},
        
        {'name': '宽带', 'icon': 'fa-wifi', 'category': '网络', 'description': '光纤宽带'},
        {'name': 'WiFi', 'icon': 'fa-wifi', 'category': '网络', 'description': '无线WiFi覆盖'},
        
        {'name': '独立卫生间', 'icon': 'fa-restroom', 'category': '卫生间', 'description': '独立卫浴'},
        {'name': '24小时热水', 'icon': 'fa-shower', 'category': '卫生间', 'description': '24小时热水供应'},
        
        {'name': '阳台', 'icon': 'fa-sun', 'category': '其他', 'description': '带阳台'},
        {'name': '可做饭', 'icon': 'fa-utensils', 'category': '其他', 'description': '允许做饭'},
        {'name': '智能门锁', 'icon': 'fa-lock', 'category': '其他', 'description': '密码或指纹锁'},
        {'name': '电梯', 'icon': 'fa-elevator', 'category': '其他', 'description': '有电梯'},
        {'name': '停车位', 'icon': 'fa-car', 'category': '其他', 'description': '提供停车位'},
        {'name': '绿化率高', 'icon': 'fa-leaf', 'category': '其他', 'description': '小区绿化好'},
    ]
    
    for data in facilities_data:
        facility = Facility(
            name=data['name'],
            icon=data['icon'],
            category=data['category'],
            description=data['description']
        )
        db.session.add(facility)
    
    db.session.commit()
    print(f'Seeded {len(facilities_data)} facilities.')

@app.cli.command('create-admin')
def create_admin():
    admin = User.query.filter_by(role=UserRole.ADMIN).first()
    if admin:
        print('Admin user already exists.')
        return
    
    admin = User(
        username='admin',
        email='admin@rental.com',
        phone='13800138000',
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
        real_name='系统管理员',
        id_verification_status=VerificationStatus.VERIFIED
    )
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
    print('Admin user created.')
    print('Username: admin')
    print('Password: admin123')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
