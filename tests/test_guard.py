"""환각 방지 장치 테스트 (LLM·API 호출 없음): 인용 검증, 숫자 검증, 거리 게이트"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rag  # noqa: E402


def test_invalid_citation_detected():
    docs = [{"content": "a"}, {"content": "b"}]
    c = rag.verify_citations("롱샴은 가방 [D1]. 없는 근거 [D9].", docs)
    assert c["cited"] == [1] and c["invalid"] == [9]


def test_numbers_must_exist_in_evidence():
    ev = "가격: 대한민국 428,000 KRW (소비자가). 설립 1948년."
    assert rag.verify_numbers("428,000원이고 1948년에 설립 [D1]", ev) == []
    assert rag.verify_numbers("가격은 358,000원입니다", ev) == ["358000"]        # 지어낸 가격
    assert rag.verify_numbers("순위 1위, 점수 76점, [D12]", ev) == []              # 짧은 숫자·인용 번호는 제외


class _FakeRet:
    def __init__(self, dist):
        self.dist = dist

    def retrieve(self, q, k, use_filter, info):
        return [{"distance": self.dist, "content": "x", "metadata": {}}], info


def _atlas(dist):
    a = rag.BrandAtlas.__new__(rag.BrandAtlas)
    a.ret, a.llm = _FakeRet(dist), None
    return a


def test_gate_refuses_far_question_without_llm():
    out = _atlas(rag.MAX_DIST + 0.05).brand("오늘 날씨 어때?", {"brands": []}, None, 5, True)
    assert out["refused"] and "확인되지 않" in out["answer"]


def test_gate_skips_when_brand_known_or_follow_up():
    far = rag.MAX_DIST + 0.05
    assert not _atlas(far).brand("가격은?", {"brands": ["Longchamp"]}, None, 5, True).get("refused")
    assert not _atlas(far).brand("그럼 가격은?", {"brands": []}, [{"role": "user", "content": "q"}], 5, True).get("refused")
    assert not _atlas(0.10).brand("스페인 신발 브랜드", {"brands": []}, None, 5, True).get("refused")
