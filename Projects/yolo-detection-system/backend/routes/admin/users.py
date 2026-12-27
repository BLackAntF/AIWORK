from datetime import datetime, date
from flask import request
from routes.admin import admin_bp
from models import (User, DetectionHistory, ChatHistory, Notification, KnowledgeFavorite,
                    SamplePool, ShareLink, AdminLog, Knowledge, db)
from utils.response import success, bad_request, not_found, error
from middleware.auth_middleware import admin_required
from utils.audit import log_user_action
from utils.params import parse_pagination


def _get_user_with_counts(user):
    """获取用户信息并附带检测数和对话数"""
    data = user.to_dict()
    data['is_active'] = user.is_active
    data['detection_count'] = user.detection_histories.count()
    data['chat_count'] = user.chat_histories.count()
    return data


@admin_bp.route('/users', methods=['GET'])
@admin_required
def get_users(current_user):
    """获取用户列表（分页、筛选）

    Query Params:
        page: 页码，默认 1
        page_size: 每页数量，默认 20
        role: 角色筛选 user/admin
        status: 状态筛选 active/inactive
        keyword: 用户名/邮箱搜索
    """
    page, page_size = parse_pagination()
    role_filter = request.args.get('role', '').strip()
    status_filter = request.args.get('status', '').strip()
    keyword = request.args.get('keyword', '').strip()

    query = User.query

    if role_filter and role_filter in ('user', 'admin'):
        query = query.filter(User.role == role_filter)

    if status_filter == 'active':
        query = query.filter(User.is_active == True)
    elif status_filter == 'inactive':
        query = query.filter(User.is_active == False)

    if keyword:
        # contains() 由 ORM 生成参数化的 LIKE，避免 SQL 注入且兼容 SQLite
        query = query.filter(
            User.username.contains(keyword) |
            User.email.contains(keyword)
        )

    total = query.count()
    users = query.order_by(User.created_at.desc()) \
        .offset((page - 1) * page_size) \
        .limit(page_size) \
        .all()

    return success(data={
        'list': [_get_user_with_counts(u) for u in users],
        'total': total,
        'page': page,
        'page_size': page_size
    })


@admin_bp.route('/users/stats', methods=['GET'])
@admin_required
def get_user_stats(current_user):
    """获取用户统计数据"""
    total = User.query.count()
    active = User.query.filter_by(is_active=True).count()

    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    new_today = User.query.filter(User.created_at >= today_start).count()

    return success(data={
        'total': total,
        'active': active,
        'new_today': new_today
    })


@admin_bp.route('/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user_detail(current_user, user_id):
    """获取用户详情"""
    user = User.query.get(user_id)
    if not user:
        return not_found('用户不存在')

    return success(data=_get_user_with_counts(user))


@admin_bp.route('/users/<int:user_id>/status', methods=['PUT'])
@admin_required
def update_user_status(current_user, user_id):
    """启用/禁用用户

    Body: { is_active: bool }
    """
    user = User.query.get(user_id)
    if not user:
        return not_found('用户不存在')

    if user.id == current_user.id:
        return bad_request('不能修改自己的状态')

    data = request.get_json() or {}
    is_active = data.get('is_active')

    if is_active is None:
        return bad_request('is_active 参数不能为空')

    user.is_active = bool(is_active)
    db.session.commit()

    log_user_action(
        user_id=current_user.id,
        username=current_user.username,
        action='toggle_user_status',
        target_user_id=user_id,
        detail=f"{'启用' if user.is_active else '禁用'}用户 {user.username}"
    )

    message = '用户已启用' if user.is_active else '用户已禁用'
    return success(message=message)


@admin_bp.route('/users/<int:user_id>/role', methods=['PUT'])
@admin_required
def update_user_role(current_user, user_id):
    """修改用户角色

    Body: { role: 'user'|'admin' }
    """
    user = User.query.get(user_id)
    if not user:
        return not_found('用户不存在')

    data = request.get_json() or {}
    role = data.get('role', '').strip()

    if role not in ('user', 'admin'):
        return bad_request('角色值无效，只能是 user 或 admin')

    old_role = user.role
    user.role = role
    db.session.commit()

    log_user_action(
        user_id=current_user.id,
        username=current_user.username,
        action='change_user_role',
        target_user_id=user_id,
        detail=f"将用户 {user.username} 的角色从 {old_role} 改为 {role}"
    )

    return success(message='角色已更新')


@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(current_user, user_id):
    """删除用户及其全部关联数据

    关联数据按外键依赖顺序清理：样本反馈（引用检测历史）→ 分享链接 →
    检测历史 → 对话历史 → 站内通知 → 知识收藏 → 管理操作日志；
    用户上传的知识与已审核样本的审核人改为置空，避免连带删除内容。
    """
    user = User.query.get(user_id)
    if not user:
        return not_found('用户不存在')

    if user.id == current_user.id:
        return bad_request('不能删除自己')

    deleted_username = user.username
    try:
        deleted_samples = SamplePool.query.filter_by(user_id=user_id) \
            .delete(synchronize_session=False)
        deleted_shares = ShareLink.query.filter_by(user_id=user_id) \
            .delete(synchronize_session=False)
        deleted_detections = DetectionHistory.query.filter_by(user_id=user_id) \
            .delete(synchronize_session=False)
        deleted_chats = ChatHistory.query.filter_by(user_id=user_id) \
            .delete(synchronize_session=False)
        deleted_notifications = Notification.query.filter_by(user_id=user_id) \
            .delete(synchronize_session=False)
        deleted_favorites = KnowledgeFavorite.query.filter_by(user_id=user_id) \
            .delete(synchronize_session=False)
        deleted_logs = AdminLog.query.filter_by(user_id=user_id) \
            .delete(synchronize_session=False)

        Knowledge.query.filter_by(uploader_id=user_id).update(
            {'uploader_id': None}, synchronize_session=False
        )
        SamplePool.query.filter_by(reviewed_by=user_id).update(
            {'reviewed_by': None}, synchronize_session=False
        )

        db.session.delete(user)
        db.session.commit()

        log_user_action(
            user_id=current_user.id,
            username=current_user.username,
            action='delete_user',
            target_user_id=user_id,
            detail=(f"删除用户 {deleted_username}，同时删除 {deleted_detections} 条检测记录、"
                    f"{deleted_chats} 条对话记录、{deleted_notifications} 条通知、"
                    f"{deleted_favorites} 条收藏、{deleted_samples} 条样本反馈、"
                    f"{deleted_shares} 条分享链接和 {deleted_logs} 条操作日志")
        )

        return success(message='用户已删除', data={
            'deleted_detections': deleted_detections,
            'deleted_chats': deleted_chats,
            'deleted_notifications': deleted_notifications,
            'deleted_favorites': deleted_favorites,
            'deleted_samples': deleted_samples,
            'deleted_shares': deleted_shares,
            'deleted_logs': deleted_logs
        })
    except Exception as e:
        db.session.rollback()
        return error(message=f'删除失败: {str(e)}')
