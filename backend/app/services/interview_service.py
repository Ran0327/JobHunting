from app.integrations.llm.base import ChatMessage, LLMProvider
from app.integrations.llm.factory import get_llm

SYSTEM_PROMPT = (
    "你是求职辅助网站的模拟面试官。点评要具体、简洁，只基于候选人的回答，"
    "不要编造候选人没有说过的经历。"
)

FALLBACK_REVIEW = (
    "回答已收到。建议补充你具体负责的模块、使用的方法，以及一个可量化的结果。"
)


class InterviewServiceD:
    def __init__(self, llm: LLMProvider | None = None) -> None:
        self.llm = llm or get_llm()

    async def review(
        self,
        *,
        question: str,
        kind: str,
        guide: str,
        direction: str,
        answer: str,
    ) -> str:
        prompt = (
            f"面试方向：{direction or '未指定'}\n"
            f"题目类型：{kind or '通用'}\n"
            f"题目：{question}\n"
            f"题目要点：{guide or '无'}\n"
            f"候选人回答：{answer}\n\n"
            "请用中文给出 3 句点评："
            "1）回答里具体做得好的地方；"
            "2）最需要补的一个点；"
            "3）一个可以马上改进的表达建议。"
            "不要复述题目，不要加标题，不要编造经历。"
        )
        chunks: list[str] = []
        async for token in self.llm.stream(
            [
                ChatMessage(role="system", content=SYSTEM_PROMPT),
                ChatMessage(role="user", content=prompt),
            ],
            session_id="interview-review",
        ):
            chunks.append(token)
        text = "".join(chunks).strip()
        return text or FALLBACK_REVIEW
