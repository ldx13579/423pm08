import unittest
import json
from datetime import datetime, timedelta
from app import create_app, db
from app.models import User, Property, Facility, UserRole, UserStatus, VerificationStatus, PropertyStatus

class APITestCase(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()
        
        self._seed_facilities()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def _seed_facilities(self):
        facilities_data = [
            {'name': '空调', 'icon': 'fa-snowflake', 'category': '电器'},
            {'name': '洗衣机', 'icon': 'fa-tshirt', 'category': '电器'},
            {'name': '冰箱', 'icon': 'fa-igloo', 'category': '电器'},
            {'name': 'WiFi', 'icon': 'fa-wifi', 'category': '网络'},
            {'name': '独立卫生间', 'icon': 'fa-restroom', 'category': '卫生间'},
        ]
        
        for data in facilities_data:
            facility = Facility(**data)
            db.session.add(facility)
        
        db.session.commit()
    
    def _create_landlord(self):
        landlord = User(
            username='test_landlord',
            email='landlord@test.com',
            phone='13800138001',
            role=UserRole.LANDLORD,
            status=UserStatus.ACTIVE,
            real_name='张房东',
            id_verification_status=VerificationStatus.VERIFIED
        )
        landlord.set_password('password123')
        db.session.add(landlord)
        db.session.commit()
        return landlord
    
    def _create_tenant(self):
        tenant = User(
            username='test_tenant',
            email='tenant@test.com',
            phone='13800138002',
            role=UserRole.TENANT,
            status=UserStatus.ACTIVE,
            real_name='李租客',
            id_verification_status=VerificationStatus.VERIFIED
        )
        tenant.set_password('password123')
        db.session.add(tenant)
        db.session.commit()
        return tenant
    
    def _create_property(self, landlord):
        prop = Property(
            owner_id=landlord.id,
            title='精装修两室一厅 近地铁',
            description='精装修，拎包入住，周边配套齐全',
            province='北京市',
            city='北京市',
            district='朝阳区',
            address='建国路88号',
            property_type='整租',
            bedrooms=2,
            living_rooms=1,
            bathrooms=1,
            area=85.0,
            floor=12,
            total_floors=28,
            orientation='南北通透',
            decoration='精装修',
            expected_rent=5500,
            deposit_months=1,
            min_lease_months=3,
            status=PropertyStatus.AVAILABLE,
            published_at=datetime.utcnow()
        )
        db.session.add(prop)
        db.session.commit()
        return prop
    
    def _get_auth_token(self, username, password):
        response = self.client.post('/auth/login', 
            data=json.dumps({
                'username': username,
                'password': password
            }),
            content_type='application/json'
        )
        data = json.loads(response.data)
        return data['data']['access_token']
    
    def test_index(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
    
    def test_user_registration(self):
        response = self.client.post('/auth/register',
            data=json.dumps({
                'username': 'new_user',
                'email': 'newuser@test.com',
                'password': 'password123',
                'phone': '13800138003',
                'role': 'tenant'
            }),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
    
    def test_user_login(self):
        self._create_tenant()
        
        response = self.client.post('/auth/login',
            data=json.dumps({
                'username': 'test_tenant',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertIn('access_token', data['data'])
    
    def test_property_list(self):
        landlord = self._create_landlord()
        self._create_property(landlord)
        
        response = self.client.get('/property/list')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertGreater(len(data['data']['properties']), 0)
    
    def test_property_search_filters(self):
        landlord = self._create_landlord()
        self._create_property(landlord)
        
        response = self.client.get('/property/list?city=北京市&min_rent=5000&max_rent=6000&bedrooms=2')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
    
    def test_create_property_as_landlord(self):
        landlord = self._create_landlord()
        token = self._get_auth_token('test_landlord', 'password123')
        
        response = self.client.post('/property/create',
            data=json.dumps({
                'title': '测试房源 - 一室一厅',
                'description': '测试房源描述',
                'province': '上海市',
                'city': '上海市',
                'district': '浦东新区',
                'address': '张江高科技园区',
                'property_type': '整租',
                'bedrooms': 1,
                'bathrooms': 1,
                'area': 50.0,
                'expected_rent': 3500
            }),
            content_type='application/json',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertIn('property_id', data['data'])
    
    def test_publish_property(self):
        landlord = self._create_landlord()
        prop = self._create_property(landlord)
        prop.status = PropertyStatus.DRAFT
        db.session.commit()
        
        token = self._get_auth_token('test_landlord', 'password123')
        
        response = self.client.post(f'/property/{prop.id}/publish',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
    
    def test_create_booking(self):
        landlord = self._create_landlord()
        prop = self._create_property(landlord)
        tenant = self._create_tenant()
        
        token = self._get_auth_token('test_tenant', 'password123')
        
        tomorrow = (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d')
        
        response = self.client.post('/booking/create',
            data=json.dumps({
                'property_id': prop.id,
                'booking_date': tomorrow,
                'preferred_time': '下午2:00 - 4:00',
                'contact_name': '李租客',
                'contact_phone': '13800138002',
                'message': '想看看房子的具体情况'
            }),
            content_type='application/json',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertIn('booking_id', data['data'])
    
    def test_my_bookings(self):
        tenant = self._create_tenant()
        token = self._get_auth_token('test_tenant', 'password123')
        
        response = self.client.get('/booking/my',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
    
    def test_get_facilities(self):
        response = self.client.get('/property/facilities')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertIn('facilities', data['data'])
    
    def test_filter_options(self):
        response = self.client.get('/filter-options')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
    
    def test_recommended_properties(self):
        landlord = self._create_landlord()
        self._create_property(landlord)
        
        response = self.client.get('/recommended')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')

if __name__ == '__main__':
    unittest.main()
