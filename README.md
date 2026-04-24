# 房屋租赁平台

一个功能完整的房屋租赁管理平台，基于 Python Flask 框架开发。

## 功能特性

### 房东功能
- **免费发布房源**：房东可以免费发布房源信息
- **多媒体上传**：支持上传房屋照片和视频
- **信息填写**：填写户型、面积、配置设施、期望租金等详细信息
- **预约管理**：查看和确认租客的看房预约
- **申请审核**：在线审核租客的租房申请
- **合同管理**：电子签约、合同查看和管理
- **租金管理**：查看租金支付记录

### 租客功能
- **房源筛选**：按位置、价格区间、户型、面积、设施等条件筛选房源
- **预约看房**：在线预约看房，自动通知房东
- **租房申请**：看房后直接提交租房申请
- **电子签约**：在线签署租房合同
- **租金支付**：每月线上支付租金
- **电子收据**：系统自动生成电子收据
- **逾期提醒**：租金逾期时自动提醒

### 核心系统
- **身份核验**：签约前自动核验双方身份
- **通知系统**：站内通知、邮件、短信多渠道通知
- **滞纳金计算**：逾期时可选计算滞纳金
- **数据统计**：房东和租客各自的Dashboard统计

## 技术栈

- **后端框架**：Flask 2.3.3
- **数据库**：SQLAlchemy ORM（支持 SQLite / MySQL / PostgreSQL）
- **用户认证**：Flask-Login + JWT
- **数据迁移**：Flask-Migrate
- **表单验证**：Flask-WTF

## 项目结构

```
rental-platform/
├── app/
│   ├── __init__.py          # 应用初始化
│   ├── models.py            # 数据模型定义
│   ├── routes/              # 路由模块
│   │   ├── __init__.py
│   │   ├── main.py          # 首页、搜索路由
│   │   ├── auth.py          # 认证路由
│   │   ├── property.py      # 房源路由
│   │   ├── booking.py       # 预约路由
│   │   ├── application.py   # 申请路由
│   │   ├── contract.py      # 合同路由
│   │   └── payment.py       # 支付路由
│   ├── api/                 # API 版本控制
│   │   ├── __init__.py
│   │   └── v1.py
│   └── utils/               # 工具类
│       ├── __init__.py
│       ├── file_upload.py   # 文件上传工具
│       ├── notification.py  # 通知服务
│       ├── payment.py       # 支付服务
│       ├── contract.py      # 合同服务
│       ├── id_verification.py  # 身份核验服务
│       └── search.py        # 搜索服务
├── tests/                   # 测试文件
├── uploads/                 # 上传文件存储
├── contracts/               # 合同文件存储
├── receipts/                # 收据文件存储
├── config.py                # 配置文件
├── run.py                   # 应用入口
├── requirements.txt         # 依赖列表
└── .env                     # 环境变量
```

## 数据模型

### 主要实体
- **User**：用户（房东/租客/管理员）
- **Property**：房源信息
- **PropertyImage**：房源图片
- **PropertyVideo**：房源视频
- **Facility**：配置设施
- **Booking**：看房预约
- **RentalApplication**：租房申请
- **Contract**：租房合同
- **Payment**：租金支付记录
- **Receipt**：电子收据
- **Notification**：系统通知
- **Favorite**：收藏记录

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env` 文件并根据需要修改配置：

```bash
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret-key
```

### 3. 初始化数据库

```bash
python run.py init-db
```

### 4. 填充初始数据

```bash
python run.py seed-data
```

### 5. 创建管理员账户

```bash
python run.py create-admin
```

### 6. 运行应用

```bash
python run.py
```

应用将在 `http://localhost:5000` 启动

## API 文档

### 认证接口

#### 用户注册
```
POST /auth/register
Content-Type: application/json

{
    "username": "user123",
    "email": "user@example.com",
    "password": "password123",
    "phone": "13800138000",
    "role": "landlord"  # 或 "tenant"
}
```

#### 用户登录
```
POST /auth/login
Content-Type: application/json

{
    "username": "user123",
    "password": "password123"
}
```

### 房源接口

#### 搜索房源
```
GET /property/list?city=北京市&min_rent=1000&max_rent=5000&bedrooms=2
```

#### 发布房源
```
POST /property/create
Authorization: Bearer {token}
Content-Type: application/json

{
    "title": "精装修两室一厅",
    "province": "北京市",
    "city": "北京市",
    "district": "朝阳区",
    "address": "建国路88号",
    "property_type": "整租",
    "bedrooms": 2,
    "bathrooms": 1,
    "area": 85.0,
    "expected_rent": 5500,
    "facility_ids": [1, 2, 3]
}
```

#### 上传房源图片
```
POST /property/{id}/images
Authorization: Bearer {token}
Content-Type: multipart/form-data

images: [文件列表]
```

### 预约接口

#### 创建看房预约
```
POST /booking/create
Authorization: Bearer {token}
Content-Type: application/json

{
    "property_id": 1,
    "booking_date": "2024-05-15",
    "preferred_time": "下午2:00 - 4:00",
    "contact_name": "张三",
    "contact_phone": "13800138000"
}
```

#### 确认预约（房东）
```
POST /booking/{id}/confirm
Authorization: Bearer {token}
```

### 合同接口

#### 签署合同
```
POST /contract/{id}/sign
Authorization: Bearer {token}
Content-Type: application/json

{
    "signature_url": "/signatures/user1.png"
}
```

### 支付接口

#### 支付账单
```
POST /payment/{id}/pay
Authorization: Bearer {token}
Content-Type: application/json

{
    "payment_method": "alipay",
    "transaction_id": "2024050112345678"
}
```

## 核心流程

### 完整租房流程
1. **房东发布房源**：填写房源信息，上传图片视频
2. **租客搜索筛选**：按条件搜索，查看房源详情
3. **预约看房**：在线预约，房东确认时间
4. **提交申请**：看房后提交租房申请
5. **房东审核**：房东审核通过
6. **身份核验**：双方完成身份核验
7. **电子签约**：双方在线签署合同
8. **支付租金**：每月线上支付，生成电子收据
9. **逾期处理**：逾期自动提醒，可计算滞纳金

## 配置说明

### 关键配置项

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `LATE_FEE_PERCENTAGE` | 滞纳金日利率 | 0.05 (5%) |
| `LATE_FEE_GRACE_DAYS` | 宽限期天数 | 3 天 |
| `MAX_CONTENT_LENGTH` | 最大上传文件大小 | 50MB |
| `JWT_ACCESS_TOKEN_EXPIRES` | Access Token有效期 | 24小时 |

## 测试

运行单元测试：

```bash
python -m pytest tests/ -v
```

## 许可证

MIT License
