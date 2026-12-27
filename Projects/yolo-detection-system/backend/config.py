import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# 判断是否为生产环境
IS_PRODUCTION = os.environ.get('FLASK_ENV', 'development') == 'production'


def _get_secret_key(key_name, default_value):
    """获取密钥，生产环境强制要求设置"""
    value = os.environ.get(key_name)
    if IS_PRODUCTION and not value:
        raise RuntimeError(f'{key_name} environment variable is required in production')
    return value or default_value


def _str_to_bool(value):
    """将字符串转换为布尔值"""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ('true', '1', 'yes', 'on')
    return bool(value)


class Config:
    # 安全密钥（生产环境必须通过环境变量设置）
    SECRET_KEY = _get_secret_key('SECRET_KEY', 'dev-secret-key-yolo-detection')

    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f'sqlite:///{os.path.join(BASE_DIR, "app.db")}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT 密钥（生产环境必须通过环境变量设置）
    JWT_SECRET_KEY = _get_secret_key('JWT_SECRET_KEY', 'dev-jwt-secret-key-yolo')
    JWT_ACCESS_TOKEN_EXPIRES = 86400

    # CORS 允许的来源（生产环境应配置具体域名）
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')

    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    RESULT_FOLDER = os.path.join(BASE_DIR, 'static', 'results')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'webp'}
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

    YOLO_MODEL_PATH = os.path.join(BASE_DIR, 'data', 'model', 'best.pt')
    # 置信度阈值：200 轮完整模型置信度正常，恢复 0.5（可用环境变量覆盖）
    YOLO_CONF_THRESHOLD = float(os.environ.get('YOLO_CONF_THRESHOLD', 0.5))
    YOLO_IOU_THRESHOLD = float(os.environ.get('YOLO_IOU_THRESHOLD', 0.45))
    YOLO_USE_MOCK = _str_to_bool(os.environ.get('YOLO_USE_MOCK', 'false'))
    # 当前部署模型版本标识，写入检测记录并用于模型版本对比分组
    MODEL_VERSION = os.environ.get('MODEL_VERSION', 'yolo26n-slimneck-distill')

    # 低置信度兜底阈值：最高置信度低于该值时提示候选并自动采集样本
    LOW_CONFIDENCE_THRESHOLD = float(os.environ.get('LOW_CONFIDENCE_THRESHOLD', 0.5))

    # 分享链接对外访问地址（如 http://192.168.1.10:5173）；留空时自动把 localhost 换成本机局域网 IP
    SHARE_PUBLIC_BASE_URL = os.environ.get('SHARE_PUBLIC_BASE_URL', '')

    # 可选检测完成邮件通知；默认关闭，密码仅从环境变量读取
    DETECTION_EMAIL_NOTIFICATIONS = _str_to_bool(
        os.environ.get('DETECTION_EMAIL_NOTIFICATIONS', 'false')
    )
    SMTP_HOST = os.environ.get('SMTP_HOST', '')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    SMTP_USERNAME = os.environ.get('SMTP_USERNAME', '')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
    SMTP_FROM = os.environ.get('SMTP_FROM') or SMTP_USERNAME
    SMTP_USE_TLS = _str_to_bool(os.environ.get('SMTP_USE_TLS', 'true'))
    SMTP_USE_SSL = _str_to_bool(os.environ.get('SMTP_USE_SSL', 'false'))
    SMTP_TIMEOUT_SECONDS = int(os.environ.get('SMTP_TIMEOUT_SECONDS', 10))

    LLM_API_KEY = os.environ.get('LLM_API_KEY') or ''
    LLM_BASE_URL = os.environ.get('LLM_BASE_URL') or ''
    LLM_MODEL = os.environ.get('LLM_MODEL') or 'qwen-turbo'
    LLM_USE_MOCK = _str_to_bool(os.environ.get('LLM_USE_MOCK', 'true'))
    LLM_TIMEOUT_SECONDS = int(os.environ.get('LLM_TIMEOUT_SECONDS', 20))
    LLM_FALLBACK_TO_MOCK = _str_to_bool(os.environ.get('LLM_FALLBACK_TO_MOCK', 'true'))
    # 回答输出上限：六段式结构化回答约需 1.5k~2.5k tokens，1000 会截断
    LLM_MAX_TOKENS = int(os.environ.get('LLM_MAX_TOKENS', '4096'))
    # 智谱 GLM-4.7+、DeepSeek Flash 等模型默认开启思考模式，
    # 思维链会占用输出预算并增加耗时/限流概率；true 时通过 extra_body 关闭
    LLM_DISABLE_THINKING = _str_to_bool(
        os.environ.get('LLM_DISABLE_THINKING', 'false')
    )

    # 关键接口进程内限流；多 worker 部署需使用共享限流存储
    KNOWLEDGE_ASK_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get('KNOWLEDGE_ASK_RATE_LIMIT_PER_MINUTE', 20)
    )
    DETECTION_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get('DETECTION_RATE_LIMIT_PER_MINUTE', 30)
    )
    BATCH_DETECTION_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get('BATCH_DETECTION_RATE_LIMIT_PER_MINUTE', 5)
    )
    SAMPLE_FEEDBACK_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get('SAMPLE_FEEDBACK_RATE_LIMIT_PER_MINUTE', 20)
    )

    # 批量检测单次上传图片上限
    MAX_BATCH_IMAGES = int(os.environ.get('MAX_BATCH_IMAGES', 20))
    # 单次导出 CSV 的最大行数
    EXPORT_MAX_ROWS = int(os.environ.get('EXPORT_MAX_ROWS', 5000))

    CHROMA_PATH = os.path.join(BASE_DIR, 'data', 'chroma')
    CHROMA_COLLECTION = 'knowledge'
