# -*- coding: utf-8 -*-
"""历史详情病害档案补充逻辑单元测试

运行: pytest tests/test_history_profile.py 或 python tests/test_history_profile.py
覆盖：按 class_id 补充 disease_profile、同一类别复用查询、无 class_id 与异常元素容错。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routes import history as history_module


def _patch_profile(monkeypatch, calls):
    def fake_get_profile(class_id):
        calls.append(class_id)
        return {'disease_name': f'病害{class_id}'} if class_id != 99 else None

    monkeypatch.setattr(
        history_module.disease_profile_service, 'get_profile_for_llm', fake_get_profile
    )


def test_attach_disease_profiles(monkeypatch):
    """同一类别只查询一次，并写入每个检测项。"""
    calls = []
    _patch_profile(monkeypatch, calls)
    detections = [
        {'class_id': 9, 'class_name': '晚疫病'},
        {'class_id': 9, 'class_name': '晚疫病'},
        {'class_id': 99, 'class_name': '未知'},
    ]

    result = history_module._attach_disease_profiles(detections)

    assert result is detections
    assert calls == [9, 99]
    assert detections[0]['disease_profile']['disease_name'] == '病害9'
    assert detections[1]['disease_profile'] is detections[0]['disease_profile']
    assert detections[2]['disease_profile'] is None


def test_attach_disease_profiles_handles_missing_and_invalid(monkeypatch):
    """缺少 class_id、非字典元素和空列表都不应报错。"""
    calls = []
    _patch_profile(monkeypatch, calls)
    detections = [{'class_name': '健康叶片'}, 'not-a-dict']

    history_module._attach_disease_profiles(detections)

    assert detections[0]['disease_profile'] is None
    assert detections[1] == 'not-a-dict'
    assert calls == []
    assert history_module._attach_disease_profiles([]) == []
    assert history_module._attach_disease_profiles(None) is None
