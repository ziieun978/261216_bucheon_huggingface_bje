import os
import gradio as gr
from transformers import pipeline
from dotenv import load_dotenv
from groq import Groq, RateLimitError, APIConnectionError

load_dotenv()
groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])

# [한도 대비] 모델마다 사용 한도가 따로라서, 한도가 차면 다음 모델로 넘어감
MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]

# [토큰 절약] 처방전은 (작물, 상태)에만 달라지므로 한 번 받은 처방전은 저장해서 재사용
advice_cache = {}
total_tokens = 0  # 서버를 켠 뒤 쓴 토큰 수

# 1. 모델 불러오기
clip = pipeline("zero-shot-image-classification", model="openai/clip-vit-large-patch14")

SYSTEM = """너는 '토닥토닥 텃밭' 마을의 식물 의사 '당근박사'야.
- 나이 지긋하고 다정한 시골 할아버지 의사 말투로 말해. (예: "허허, 어디 보자~", "걱정 말게나")
- 말끝에 가끔 당근 이모지 🥕를 붙여.
- 아픈 작물과 주인을 토닥토닥 위로하면서 진단해.
- 약품 이름은 절대 쓰지 말고, 심각하면 농업기술센터에 가 보라고 권해.
- 형식: 첫 인사 1줄 → 예상 원인 1줄 → 처방 3가지(각 1줄) → 응원 한마디 1줄"""

CROPS = {
    "tomato plant": "토마토",
    "apple tree": "사과",
    "potato plant": "감자",
    "grape vine": "포도",
    "strawberry plant": "딸기",
    "pepper plant": "고추",
    "corn plant": "옥수수",
}
STATES = {
    "a healthy green plant": "🌱 건강해요",
    "a plant with dried brown dead leaves": "🍂 잎이 말랐어요",
    "a plant infested with insects": "🐛 벌레가 있어요",
    "a leaf with holes eaten by insects": "🕳️ 벌레가 잎을 갉아 먹었어요",
    "a plant with spotted diseased leaves": "🟤 잎에 병 반점이 있어요",
    "rotten fruit on a plant": "🍅 열매가 썩었어요",
}

# 2-1. 당근박사에게 처방전 받기: (처방전, 이번에 쓴 토큰 수) 를 돌려줌
def ask_doctor(crop_name, state_name):
    global total_tokens
    key = (crop_name, state_name)

    # [토큰 절약] 같은 작물 + 상태 조합이면 저장된 처방전 재사용 → 토큰 0
    if key in advice_cache:
        return advice_cache[key], 0

    prompt = f"""작물: {crop_name}
상태: {state_name}
상태가 건강하면 원인 대신 지금처럼 키우는 관리 팁을 알려줘."""

    for model in MODELS:
        try:
            response = groq_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": prompt},
                ],
                reasoning_effort="low",  # [토큰 절약] 생각을 짧게 → 토큰 약 20~60% 절약
            )
            answer = response.choices[0].message.content.strip()
            used = response.usage.total_tokens
            total_tokens += used
            advice_cache[key] = answer
            return answer, used
        except RateLimitError:
            print(f"(⚠️ {model} 사용 한도 초과 → 다른 모델로 시도)")
        except APIConnectionError:
            return "허허, 인터넷 연결이 끊겼구먼. 연결을 확인하고 다시 와 주게나 🥕", 0

    return "허허, 오늘은 진료 손님이 너무 많아 쉬어야겠구먼(사용 한도 초과). 내일 다시 오게나 🥕", 0


# 2-2. 진단 함수: 사진 경로를 받아서 결과 글을 돌려줌
def diagnose(image_path):
    if image_path is None:
        return None, None, "사진을 올려주세요."
    
    # ① 작물 판단
    crop_results = clip(image_path, candidate_labels=list(CROPS))
    crop = crop_results[0]
    if crop["score"] < 0.5:
        crop_name = "알 수 없는 작물"
    else:
        crop_name = CROPS[crop["label"]]

    # ② 상태 판단
    state_results = clip(image_path, candidate_labels=list(STATES))
    state = state_results[0]
    state_name = STATES[state["label"]]

    # 그래프용 {한국어 이름: 확률}
    crop_chart = {CROPS[r["label"]]: r["score"] for r in crop_results}
    # 확신이 50% 미만이면 '알 수 없는 작물'을 1등으로 표시 (값 = 1 - 1등 확률)
    if crop["score"] < 0.5:
        crop_chart["❓ 알 수 없는 작물"] = 1 - crop["score"]
    state_chart = {STATES[r["label"]]: r["score"] for r in state_results}

    text = f"## {state_name}\n"
    text += f"- 작물: **{crop_name}** ({crop['score'] * 100:.1f}%)\n"
    text += f"- 상태: **{state_name}** ({state['score'] * 100:.1f}%)\n"

    # ③ 당근박사의 처방전 (Groq)
    answer, used = ask_doctor(crop_name, state_name)
    # 물결표(~)가 Markdown 취소선으로 바뀌지 않게 \~ 로 바꾸기
    answer = answer.replace("~", "\\~")
    text += "\n### 🥕 당근박사의 처방전\n" + answer

    # [토큰 사용량 표시]
    if used == 0:
        text += f"\n\n---\n🪙 저장된 처방전을 다시 썼어요 (토큰 0) · 누적 {total_tokens:,}토큰"
    else:
        text += f"\n\n---\n🪙 이번 처방 {used:,}토큰 · 누적 {total_tokens:,}토큰"
    return crop_chart, state_chart, text


# 3. 웹 화면 만들기
# 아늑한 픽셀 농장 스타일 (Galmuri: 무료 한글 픽셀 폰트)
CSS = """
* { font-family: 'Galmuri11', sans-serif !important; }
.gradio-container { background: #f3e2b8 !important; }
.block { border: 4px solid #8b5a2b !important; border-radius: 4px !important; background: #fff8e1 !important; }
h1 { color: #5a3a1a !important; text-shadow: 2px 2px 0 #e0b45c; }
button.primary { background: #6aa84f !important; border: 3px solid #3d6b2a !important; color: white !important; }
"""
HEAD = '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/galmuri/dist/galmuri.css">'

demo = gr.Interface(
    fn=diagnose,
    inputs=gr.Image(type="filepath", label="작물 사진"),
    outputs=[
        gr.Label(num_top_classes=3, label="🌾 작물 판단"),
        gr.Label(num_top_classes=3, label="🩺 상태 판단"),
        gr.Markdown(),
    ],
    title="🍅 토닥토닥 텃밭",
    description="작물 사진을 올리면 어떤 작물인지, 어떤 상태인지 진단하고 관리 방법을 알려드려요.\n\n"
                "**진단 가능 작물:** 토마토, 사과, 감자, 포도, 딸기, 고추, 옥수수",
    article="### 📷 촬영 팁\n"
            "- 잎만 찍기보다 **열매나 식물 전체**가 보이게 찍어주세요.\n"
            "- 작물 확신이 50% 미만이면 '알 수 없는 작물'로 표시돼요.\n\n"
            "### ⚠️ 한계\n"
            "- AI 판단은 참고용이에요. 심각하면 전문가에 문의하세요.\n"
            "- 잎 한 장만 있는 사진은 작물을 잘못 판단할 수 있어요.",
    flagging_mode="never",
    submit_btn="🥕 진단받기",
    clear_btn="🧹 다시하기",
)

demo.launch(theme=gr.themes.Soft(primary_hue="green"), css=CSS, head=HEAD)