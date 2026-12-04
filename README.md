**# 강의노트 봇 (Lecture QA Bot)



## 1. 목적

시험 대비를 할 때 수십 쪽짜리 강의 슬라이드 PDF를 넘기며 «그 개념이 몇 주차 몇 교시 몇 쪽에 있었더라?» 를 찾는 일이 번거롭다.
슬랙에서 `@봇 interrupt 가 뭐 하는 거야?` 처럼 묻기만 하면, 봇이 **내 강의 슬라이드에서 찾아** 답하고 **주차 · 교시 · 쪽**을 함께 알려 준다.
근거가 자료에 없으면 지어내지 않고 «찾지 못했습니다» 라고 답하도록 만든다.

- **주제**: 최신인공지능 13주차 강의자료 (LangGraph 에이전트 · ReAct · 체크포인터 · interrupt 승인 · Agentic RAG) — 3교시분 73쪽
- **형태**: 슬랙 멘션 → 같은 스레드에 답 + 📚 근거

## 2. 기능

| 슬랙에서 | 봇이 하는 일 |
|---|---|
| `@봇 interrupt 가 뭐 하는 거야?` | 강의 슬라이드를 검색해 답 + `📚 근거  최신인공지능 13주차 2교시 p.12` |
| (같은 스레드) `@봇 그럼 재개하면 노드는 어떻게 실행돼?` | 앞 대화를 기억해 «interrupt 로 멈춘 뒤 재개하면…» 로 풀어서 검색 |
| `@봇 13주차 2교시 슬라이드 목록 보여줘` | **MCP 도구 `list_slides`** 가 해당 교시 슬라이드의 쪽 번호 · 제목을 보여 줌 (읽기 — 승인 없음) |
| `@봇 복습 메모 남겨줘: interrupt 앞에는 부작용 금지` | MCP 도구 `add_note` → ⏸ **승인 요청** → 같은 스레드에 `@봇 승인` / `@봇 거부` |
| `@봇 검색 질문` | LLM 없이 뽑힌 근거 청크와 거리만 보여 줌 (검색이 문제인지 구분할 때) |
| `@봇 도움말` | 사용법 |

- 질문에 «N주차», «M교시» 가 들어 있으면 그 슬라이드만 검색한다 (주차 필터). 해당 주차 청크가 없으면 전체 검색으로 돌아간다.
- 인사 · 잡담은 검색 없이 바로 답한다 (📚 근거가 붙지 않는다).

> ※ 위 예시 질문은 [7번 테스트표](#7-테스트표)에서 실제로 돌려 본 것만 남긴다.

## 3. 사용 모델과 선택 근거

| 역할 | 모델 | 쓰이는 곳 |
|---|---|---|
| 생성 | `gemma3:4b` | contextualize · classify · grade · rewrite · answer · general (판단은 구조화 출력(JSON)) |
| 임베딩 | `qwen3-embedding:0.6b` | 슬라이드 · 질문 벡터화 (인덱스를 만든 모델과 **같아야** 함) |
| 도구 선택 | `llama3.2:3b` | MCP 도구를 고르는 `tool_agent` 하나 |

**선택 근거**

- **llama3.2:3b (도구 모델)**: `gemma3:4b` 는 도구 호출을 지원하지 않는다 — `ollama show` 의 Capabilities 에 `tools` 가 없고, `bind_tools` 를 하면 `does not support tools (status code: 400)` (13주차 3교시 실측). 그래서 도구를 고르는 단계만 `tools` 가 있는 `llama3.2:3b` 로 분리했다.
- **gemma3:4b (생성)**: 4주차 어림 계산에서 4B(Q4) 는 약 3.2GB 로 8GB VRAM 에 여유 있게 올라가고, 판단 노드를 JSON 구조화 출력으로 돌릴 수 있다. 【4주차 모델 비교표의 품질 · 속도 근거를 한두 줄 옮겨 적기】
- **qwen3-embedding:0.6b (임베딩)**: 다국어(한국어 포함) 임베딩 모델이고 0.6B 라 생성 · 도구 모델과 함께 올려도 가볍다. 기준 코드의 기본값이다. 【바꿔 본 임베딩 모델이 있으면 결과를 최종 보고서에 적기】

**VRAM (실습실 PC 8GB)** — 세 모델이 함께 올라간다는 점이 핵심

| 모델 | 어림 (4주차 공식) | 실측 (`ollama ps` SIZE) |
|---|---|---|
| gemma3:4b | 약 3.2GB (가중치 2.2 + KV 0.2 + 오버헤드 0.7) | 【기입】 |
| llama3.2:3b | 약 2.6GB (가중치 3×4.5÷8≈1.7 + 0.2 + 0.7) | 【기입】 |
| qwen3-embedding:0.6b | 1GB 이내 (소형 · 어림) | 【기입】 |
| **합계** | 약 6.8GB 어림 → 8GB 이내 | 【기입】 |

## 4. 사용 스택

- **슬랙**: slack_bolt (Socket Mode) — `slack_agent_bot.py`
- **RAG**: LangChain + FAISS (로컬 인덱스) + Ollama 임베딩 · PDF 는 pdfplumber 로 읽음
- **그래프**: LangGraph `StateGraph` + `InMemorySaver`(스레드별 기억) — `bot_graph.py`
- **MCP**: FastMCP 서버(`mcp_server.py`) 의 도구를 `ToolNode` 로 연결, 쓰기 · 삭제 도구는 `interrupt` 로 승인
- **LangSmith**: 쓰지 않음 (이번 요건에서 제외)

**그래프 구조**

```mermaid
flowchart TD
    S([START]) --> CT[contextualize<br/>후속 질문 풀기]
    CT --> CL{classify}
    CL -->|강의| SE[search]
    CL -->|도구| TA[tool_agent<br/>llama3.2:3b]
    CL -->|도움말| H[help]
    CL -->|일반| G[general]
    SE --> GR{grade}
    GR -->|근거 충분| A[answer]
    GR -->|부실 · 재시도 남음| RW[rewrite]
    RW --> SE
    GR -->|부실 · 재시도 상한| GU[give_up<br/>찾지 못했습니다]
    TA -->|도구 요청| T[tools<br/>쓰기 · 삭제는 ⏸ 승인]
    TA -->|요청 없음| TD[tool_done]
    T -->|왕복 남음| TA
    T -->|왕복 상한| TN[tool_answer]
    A --> E([END])
    GU --> E
    H --> E
    G --> E
    TD --> E
    TN --> E
```

| 노드 | 하는 일 |
|---|---|
| contextualize | «그럼 · 그거» 가 든 후속 질문을 앞 대화로 풀어 독립된 질문으로 바꿈 |
| classify | 질문을 `강의 · 도구 · 도움말 · 일반` 중 하나로 분류 (검색할지 판단) |
| search → grade | 슬라이드 3개를 가져와 «이 근거로 답할 수 있나» 판정 |
| rewrite | 부실하면 강의 용어로 질문을 고쳐 다시 검색 (최대 2번 — 종료 조건) |
| tools | MCP 도구 실행. `DANGEROUS = {add_note, delete_note}` 는 실행 직전에 멈추고 사람에게 묻는다 |

> `list_slides` 는 읽기만 하므로 `DANGEROUS` 에 넣지 않았다 (승인 피로 방지 — 되돌릴 수 없는 도구에만 승인).

## 5. 실행 방법

### 저장소 구조

이 봇은 수업 저장소의 `code/` 폴더 구조를 그대로 쓴다. `slack_bot/` 의 **한 단계 위**에 수업 코드 `faiss_io.py` 와 `requirements.txt` 가 있어야 한다.

```
<저장소>/
├─ .env.example · .gitignore
├─ faiss_io.py            ← 수업 코드 (13주차 code/ 에서 가져옴)
├─ requirements.txt       ← 수업 코드 (slack_bot/requirements.txt 가 -r ../requirements.txt 로 읽음)
└─ slack_bot/
   ├─ bot_config.py · bot_graph.py · slack_agent_bot.py
   ├─ build_my_index.py · mcp_server.py · requirements.txt
   ├─ README.md · CONTEXT.md · captures/
   └─ my_data/ · index_my/   ← 저장소에 올리지 않음 (아래에서 직접 만든다)
```

### 설치 → 실행

```powershell
python -m venv venv
venv\Scripts\Activate.ps1          # Git Bash: source venv/Scripts/activate
cd slack_bot
pip install -r requirements.txt     # pdfplumber 포함

ollama pull gemma3:4b
ollama pull qwen3-embedding:0.6b
ollama pull llama3.2:3b             # MCP 도구를 고르는 모델 (필수)
```

1. **`.env` 만들기** — 저장소 맨 위에 `.env.example` 을 `.env` 로 복사하고 값을 채운다 (`SLACK_BOT_TOKEN` 은 `xoxb-`, `SLACK_APP_TOKEN` 은 `xapp-` 로 시작). `.env` 는 올리지 않는다.
2. **자료 넣기** — RAG 자료는 저장소에 없다. 이클래스의 최신인공지능 **13주차 강의자료(1·2·3교시 PDF)** 를 받아 아래 이름으로 `slack_bot/my_data/` 에 넣는다.

   | 받은 파일 | 넣을 이름 |
   |---|---|
   | 1교시_ReAct와_에이전트_루프.pdf | `최신인공지능_13주차_1교시.pdf` |
   | 2교시_기억하고_멈추고_스스로_판단한다.pdf | `최신인공지능_13주차_2교시.pdf` |
   | 3교시_에이전트_실습과_프로젝트_중간점검.pdf | `최신인공지능_13주차_3교시.pdf` |

   파일명 규칙 `과목_N주차_M교시.pdf` 에서 `course · week · session` 메타데이터를 읽는다.
3. **인덱스 만들기**

   ```powershell
   python build_my_index.py --show    # 저장 없이 청크 수 · 출처 확인 (73청크가 나와야 함)
   python build_my_index.py           # my_data/ → index_my/ , slides.json
   ```
4. **터미널에서 먼저 확인** (MCP 포함 — `--no-mcp` 없이)

   ```powershell
   python bot_graph.py                # 데모 질문 · 📚 근거 · 경로 · MCP 도구 호출
   python bot_graph.py --chat         # 직접 질문하며 확인
   ```
5. **슬랙 실행**

   ```powershell
   python slack_agent_bot.py          # 끝낼 때 Ctrl+C
   ```

   슬랙 앱은 Socket Mode 로 만들고 `app_mention` 이벤트를 구독한다. 쓰기 · 삭제 승인은 요청한 사람(또는 `.env` 의 `SLACK_ALLOWED_USERS`)만 할 수 있다.

> 인덱스를 만들 때와 봇을 실행할 때 `EMBED_MODEL` 이 같아야 한다 (다르면 벡터 차원이 달라 검색이 깨진다).
> RAG 만 먼저 확인하려면 두 실행 명령 모두 `--no-mcp` 를 붙인다.

## 6. 한계와 개선 방향

### 자료 · 읽기에서 확인한 한계 (인덱싱 단계에서 직접 확인)

- **한글 띄어쓰기가 NUL 문자로 들어 있다.** 이 슬라이드(PDF)는 단어 사이가 공백이 아니라 NUL(`\x00`) 문자다. pypdf 로 읽으면 «학 습 목표와 구성» 처럼 벌어지거나 NUL 이 섞이고, PyMuPDF 는 공백을 지워 «체크포인터=상태를저장하는장치» 가 된다. → pdfplumber 로 읽고 NUL 을 공백으로 바꿔 해결 (CONTEXT.md 2절).
- **잘린 코드 박스.** 2교시 p.8 의 코드 박스는 PDF 안에서 이미 잘려 `f l h h k i t lit…` 같은 깨진 글자로 추출된다. 이 쪽을 근거로 한 «SQLite 체크포인터 코드» 질문은 정확히 답하기 어렵다.
- **그림 · 도식 속 정보.** 화살표 · 색 · 배치로 전달하는 의미(예: 2교시 p.4 채팅방 도식)는 글자로만 남는다.
- **관계없는 쪽이 섞임.** 1교시 p.3 은 «AI 뉴스 발표» 안내 쪽이라 강의 질문과 무관하게 검색될 수 있다.
- **교차 주차 언급.** 슬라이드 본문에 «9주차», «11주차» 가 자주 나온다. 그 주차로 필터를 걸면 청크가 없어 전체 검색으로 돌아간다.

### 실측한 실패 (직접 돌려 보고 기입)

> 【틀린 답 1개 이상 + 원인 추정 — «근거 문서가 맞는데 답이 틀렸으면 생성 문제, 근거부터 엉뚱하면 검색 문제»】
>
> | 질문 | 봇의 답 | 정답(원문) | 📚 근거는 맞았나 | 원인 추정 |
> |---|---|---|---|---|
> | 【】 | 【】 | 【】 | 【】 | 【검색 / 생성 / 분류】 |

### 개선 방향

- 표 · 그림이 많은 쪽은 멀티모달 모델로 설명을 만들어 본문에 합친다.
- 하이브리드 검색(BM25 + 벡터)으로 `thread_id`, `tools_condition` 같은 고유 용어 검색을 보강한다.
- 검색된 슬라이드의 앞뒤 쪽(±1)을 함께 근거로 준다 (한 개념이 여러 슬라이드에 걸칠 때).
- `InMemorySaver` 는 봇을 끄면 스레드 기억과 승인 대기가 사라진다 → SQLite 체크포인터(2교시 p.8)로 영속화.

## 7. 테스트표

질문 5개를 슬랙(또는 `python bot_graph.py --chat`)에서 돌려 **직접 기입**한다. «맞나» 는 슬라이드 원문과 대조한다. 정답 위치는 원문에서 확인한 쪽이다.

| # | 질문 | 종류 | 봇의 답 (한 줄 요약) | 📚 근거 (봇이 보여 준 것) | 맞나 (○/×) | 메모 |
|---|---|---|---|---|---|---|
| 1 | interrupt 는 어떤 일을 하나요? | 표준 | 【】 | 【】 | 【】 | 정답 위치: 2교시 p.12 |
| 2 | thread_id 를 하나로 쓰면 어떻게 돼? | 구어체 | 【】 | 【】 | 【】 | 정답 위치: 2교시 p.9 (대화가 한 방에 섞임 · 개인정보 사고) |
| 3 | «interrupt 앞에 부작용을 두면 왜 안 돼?» → «그럼 어디에 둬야 해?» | 이어 묻기 | 【】 | 【】 | 【】 | 정답 위치: 2교시 p.15 (앞: 조회 · 검증만 / 뒤: 부작용) |
| 4 | ReAct 에서 tools_condition 은 무슨 역할을 하나요? | 표준 | 【】 | 【】 | 【】 | 정답 위치: 1교시 p.8 · p.12 |
| 5 | Docker 로 이 봇을 배포하는 방법 알려줘 | 자료에 없는 것 | 【】 | 【】 | 【】 | «찾지 못했습니다» 라고 했나? 【】 |

- 판정 메모 예: 근거 쪽은 맞는데 답이 틀림 → 생성 문제 / 근거부터 엉뚱함 → 검색 문제 (`@봇 검색 질문` 으로 뽑힌 근거만 확인).
- 5번은 근거가 부실하면 `grade → rewrite → search` 를 최대 2번 돈 뒤 `give_up` 으로 끝나는 경로가 정상이다 (터미널 `경로:` 줄).
