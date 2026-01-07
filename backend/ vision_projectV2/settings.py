import os
from pathlib import Path

# 1. 基础路径配置
BASE_DIR = Path(__file__).resolve().parent.parent

# 2. 安全配置
SECRET_KEY = 'django-insecure-imagine-cup-demo-key'
DEBUG = True
ALLOWED_HOSTS = ["*"]

# 3. 核心应用注册
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    
    # 必须的第三方库
    "rest_framework",
    "corsheaders",
    
    # 你的业务应用
    "core",
]

# 4. 中间件配置 (极其重要：CorsMiddleware 必须在第一行)
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # 必须排在最前面！
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", # 必须在 CorsMiddleware 之后
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# 5. 总路由指向
ROOT_URLCONF = "vision_project.urls"

# 6. 模板配置
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "vision_project.wsgi.application"

# 7. 数据库配置
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# 8. 国际化
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# 9. 静态文件
STATIC_URL = "static/"

# 10. 增强版跨域配置 (解决 Failed to fetch 的终极方案)
CORS_ALLOW_ALL_ORIGINS = True  # 开发环境允许所有来源
CORS_ALLOW_CREDENTIALS = True

# 显式允许常用的方法和头，防止 OPTIONS 预检请求失败
CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]

CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

# 使用 Path 对象更安全
BASE_DIR = Path(__file__).resolve().parent.parent

# 确保 MEDIA 配置如下
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# 12. 默认 ID 类型
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# 允许前端 3000 端口访问
CORS_ALLOWED_ORIGINS = [
    "http://127.0.0.1:3000",
    "http://localhost:3000",
]

# 或者为了方便开发测试，允许所有来源（生产环境不建议）：
# CORS_ALLOW_ALL_ORIGINS = True