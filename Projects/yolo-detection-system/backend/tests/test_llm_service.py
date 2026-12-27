# -*- coding: utf-8 -*-
"""LLMService 请求参数组装与降级逻辑单元测试

运行: python tests/test_llm_service.py
覆盖：max_tokens/思考开关透传、在线与流式返回、调用失败降级标记。
不发起真实网络请求，使用 FakeClient 替换 OpenAI 客户端。
"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask

from services.llm_service import llm_service


def make_app(**overrides):
    """构造只包含 LLM 配置的最小 Flask 应用上下文。"""
    app = Flask(__name__)
    config = {
        'LLM_API_KEY': 'test-key',
        'LLM_BASE_URL': 'https://example.invalid/v1',
        'LLM_MODEL': 'test-model',
        'LLM_USE_MOCK': False,
        'LLM_TIMEOUT_SECONDS': 5,
        'LLM_MAX_TOKENS': 4096,
        'LLM_DISABLE_THINKING': False,
        'LLM_FALLBACK_TO_MOCK': True,
    }
    config.update(overrides)
    app.config.update(config)
    return app


class FakeCompletions:
    """记录 create 参数并返回预设响应/异常的假 completions 端点。"""

    def __init__(self, response=None, chunks=None, error=None):
        self.calls = []
        self.response = response
        self.chunks = chunks or []
        self.error = error

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        if kwargs.get('stream'):
            return iter(self.chunks)
        return self.response


def fake_client(completions):
    return SimpleNamespace(
        chat=SimpleNamespace(completions=completions)
    )


def message_response(content='在线回答'):
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message, finish_reason='stop')
    return SimpleNamespace(choices=[choice])


def stream_chunk(text):
    delta = SimpleNamespace(content=text)
    choice = SimpleNamespace(delta=delta)
    return SimpleNamespace(choices=[choice])


def install_client(completions):
    llm_service._client = fake_client(completions)
    return completions


def test_build_options_default():
    app = make_app()
    with app.app_context():
        options = llm_service._build_create_options([{'role': 'user'}])
    assert options['model'] == 'test-model'
    assert options['max_tokens'] == 4096
    assert options['temperature'] == 0.7
    assert options['timeout'] == 5
    assert 'extra_body' not in options
    assert 'stream' not in options


def test_build_options_disable_thinking_and_stream():
    app = make_app(LLM_DISABLE_THINKING=True, LLM_MAX_TOKENS=2048)
    with app.app_context():
        options = llm_service._build_create_options([], stream=True)
    assert options['stream'] is True
    assert options['max_tokens'] == 2048
    assert options['extra_body'] == {'thinking': {'type': 'disabled'}}


def test_generate_answer_online():
    completions = install_client(FakeCompletions(
        response=message_response('番茄晚疫病防治方案')
    ))
    app = make_app(LLM_DISABLE_THINKING=True)
    with app.app_context():
        result = llm_service.generate_answer('晚疫病怎么防治')
    assert result['answer'] == '番茄晚疫病防治方案'
    assert result['degraded'] is False
    kwargs = completions.calls[0]
    assert kwargs['max_tokens'] == 4096
    assert kwargs['extra_body'] == {'thinking': {'type': 'disabled'}}
    assert kwargs['messages'][0]['role'] == 'system'


def test_generate_answer_stream_online():
    chunks = [stream_chunk('农业防治'), stream_chunk('与化学防治')]
    completions = install_client(FakeCompletions(chunks=chunks))
    app = make_app()
    with app.app_context():
        items = list(llm_service.generate_answer_stream('晚疫病怎么防治'))
    texts = ''.join(item['text'] for item in items if item['type'] == 'delta')
    meta = [item for item in items if item['type'] == 'meta'][0]
    assert texts == '农业防治与化学防治'
    assert meta['degraded'] is False
    assert completions.calls[0]['stream'] is True


def test_api_error_falls_back_with_degraded_flag():
    completions = install_client(FakeCompletions(error=RuntimeError('429 rate limit')))
    original_mock = llm_service._generate_mock_answer
    llm_service._generate_mock_answer = lambda *args, **kwargs: {
        'answer': '本地模板', 'sources': []
    }
    app = make_app()
    try:
        with app.app_context():
            result = llm_service.generate_answer('晚疫病')
        assert result['answer'] == '本地模板'
        assert result['degraded'] is True
        assert completions.calls[0]['max_tokens'] == 4096
    finally:
        llm_service._generate_mock_answer = original_mock


def test_api_error_raises_when_fallback_disabled():
    install_client(FakeCompletions(error=RuntimeError('403 forbidden')))
    app = make_app(LLM_FALLBACK_TO_MOCK=False)
    with app.app_context():
        try:
            llm_service.generate_answer('晚疫病')
        except RuntimeError as exc:
            assert 'LLM API调用失败' in str(exc)
        else:
            raise AssertionError('关闭降级时应当抛出 RuntimeError')


def test_config_values_loaded():
    from config import Config
    assert isinstance(Config.LLM_MAX_TOKENS, int)
    assert Config.LLM_MAX_TOKENS > 1000
    assert isinstance(Config.LLM_DISABLE_THINKING, bool)


def _run_all():
    tests = [
        test_build_options_default,
        test_build_options_disable_thinking_and_stream,
        test_generate_answer_online,
        test_generate_answer_stream_online,
        test_api_error_falls_back_with_degraded_flag,
        test_api_error_raises_when_fallback_disabled,
        test_config_values_loaded,
    ]
    failed = []
    for test in tests:
        try:
            test()
            print(f'[PASS] {test.__name__}')
        except Exception as exc:
            failed.append((test.__name__, exc))
            print(f'[FAIL] {test.__name__}: {exc}')
    llm_service._client = None
    print(f'\n结果: {len(tests) - len(failed)} passed, {len(failed)} failed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(_run_all())
