"""✏️ 내 데이터 봇 설정 — 미니 프로젝트에서는 **이 파일 하나만** 고칩니다

   이 봇(bot_graph.py · slack_agent_bot.py)은 «무엇을 찾아 답하는 봇인가» 를 전부 여기서 읽습니다.
   기본값은 학칙 봇(10주차 학칙.pdf 전체)입니다. 내 데이터 봇으로 바꾸는 순서:

     ① 내 문서를  my_data/  폴더에 넣는다             (PDF · MD · TXT · CSV — 10주차 2교시 «형식»)
     ② python build_my_index.py                      → index_my/ 가 생긴다 (임베딩 · 저장)
     ③ 아래 «✏️» 표시 값을 내 주제로 바꾼다            (INDEX · TOPIC · 예시 질문 · 문서 이름 …)
     ④ python bot_graph.py                           → 터미널에서 먼저 확인
     ⑤ python slack_agent_bot.py                     → 슬랙에서

   ★ 10 · 12주차에 이미 만든 인덱스가 있으면 ① ② 를 건너뛰고 INDEX 에 그 폴더 경로만 적어도 됩니다.
     단, 그 인덱스를 만든 임베딩 모델과 .env 의 EMBED_MODEL 이 같아야 합니다 (다르면 차원이 달라 검색이 깨집니다).

  ⚠️ 아래 글자 안에 중괄호 { } 를 쓰지 마세요 — 프롬프트 틀(ChatPromptTemplate)이 변수로 읽습니다.
"""

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ── ✏️ ① 인덱스 — 어느 폴더의 벡터 인덱스를 읽나 (이 폴더 기준 경로) ─────────────
#    학칙 봇: "index_pdf"  (10주차 slack_bot_mode 에서 복사해 온 것)
#    내 데이터: "index_my"  (build_my_index.py 가 만든 것)  ·  12주차 인덱스: "../../../12week_new/code/…"
INDEX = os.getenv("BOT_INDEX", "index_my")
INDEX_DIR = (HERE / INDEX).resolve()

# ── ✏️ ② 무엇을 하는 봇인가 ──────────────────────────────────────────────
USE_RAG = True   # 문서에서 찾아 답하는 갈래 (② Agentic RAG)  — MCP 만 하는 팀은 False
USE_MCP = True   # 메모 도구 갈래 (③ MCP 도구 + 승인)          — RAG 만 하는 팀은 False (또는 --no-mcp)

BOT_INTRO = "최신인공지능 13주차 강의 QA 봇"
TOPIC = "강의"                                    # 분류 갈래 이름 (짧게 — «도구» «도움말» «일반» 과 겹치면 안 됨)
TOPIC_DESC = "최신인공지능 13주차 수업(LangGraph 에이전트 · ReAct · 체크포인터 · thread_id · interrupt 승인 · Agentic RAG · 미니 프로젝트 점검) 강의 슬라이드를 찾아봐야 답할 수 있는 질문"
TOPIC_EXAMPLES = [                                # 분류 예시 2~3개 — 헷갈리는 구어체를 넣을수록 좋다 (12주차)
    "interrupt 가 뭐 하는 거야?",
    "thread_id 를 하나로 쓰면 어떻게 돼?",
    "ReAct 에서 tools_condition 은 뭐 해?",
]
DOC_NAME = "강의 슬라이드"
REWRITE_HINT = "강의 용어(ReAct · ToolNode · tools_condition · 체크포인터 · thread_id · interrupt · Command · Agentic RAG 등)"
REWRITE_EXAMPLE = "'멈췄다가 이어서 하는 거' → 'interrupt 로 멈춘 뒤 Command(resume) 로 재개하는 방법은 무엇인가요?'"
CITE_EXAMPLE = "13주차 2교시 p.14"                # 답 끝에 밝힐 출처의 예
TOPIC_HELP = "13주차(에이전트 · 메모리 · 사람의 개입) 내용을 물으면 슬라이드에서 찾아 주차 · 교시 · 쪽과 함께 답합니다"

# 터미널 데모 질문 — (스레드, 질문). 같은 스레드에서 이어 묻는 줄을 꼭 넣으세요 (① 기억 확인)
DEMO = [
    ("thread-A", "interrupt 는 어떤 일을 하나요?"),
    ("thread-A", "그럼 재개하면 노드는 어떻게 실행돼?"),     # 이어 묻기 (① 기억 확인)
    ("thread-B", "안녕하세요!"),
    ("thread-B", "13주차 2교시 슬라이드 목록 보여줘"),       # MCP 도구 (list_slides)
    ("thread-B", "복습 메모 남겨줘: interrupt 앞에는 부작용 금지"),   # MCP 쓰기 도구 → 승인
]


# ── 출처 한 줄 — 슬랙 답 아래 «📚 근거» 에 쓰인다 (10주차 metadata 의 회수) ───────────
def source_label(doc) -> str:
    """metadata 로 «어디서 왔나» 한 줄을 만든다.

    강의 슬라이드(build_my_index.py): course · week · session · page → «최신인공지능 10주차 2교시 p.14»
    그 밖의 자료: title · source · page · row
    """
    m = doc.metadata
    if "week" in m and "session" in m:
        return f"{m.get('course', '')} {m['week']}주차 {m['session']}교시 p.{m.get('page', '?')}".strip()
    head = m.get("article") or m.get("title") or m.get("chapter") or ""
    where = m.get("source", "?")
    if "page" in m:
        where += f" p.{m['page']}"
    if "row" in m:
        where += f" 행{m['row']}"
    return f"{head} · {where}" if head else where


# ─────────────────────────────────────────────────────────────────────────
# ✏️ 예시 — 내 데이터 봇으로 바꾼 모습 (주석을 풀고 위 값 대신 쓰세요)
#
# INDEX = os.getenv("BOT_INDEX", "index_my")
# INDEX_DIR = (HERE / INDEX).resolve()
# BOT_INTRO = "동아리 안내 봇"
# TOPIC = "동아리"
# TOPIC_DESC = "우리 동아리의 회칙 · 모임 일정 · 회비 · 장비 대여 규칙을 찾아봐야 답할 수 있는 질문"
# TOPIC_EXAMPLES = ["회비 얼마야?", "카메라 빌리려면 어떻게 해?", "정기 모임 언제야?"]
# DOC_NAME = "동아리 자료"
# REWRITE_HINT = "회칙 용어(회비·정기모임·장비대여·가입·탈퇴 등)"
# REWRITE_EXAMPLE = "'돈 언제 내?' → '회비 납부 기한은 언제인가요?'"
# CITE_EXAMPLE = "회칙.md"
# TOPIC_HELP = "회칙 · 일정 · 회비 · 장비 대여를 물으면 동아리 자료에서 찾아 출처와 함께 답합니다"
# DEMO = [("thread-A", "회비는 얼마예요?"), ("thread-A", "그럼 그거 언제까지 내요?"), ("thread-B", "안녕!")]
