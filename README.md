# 261216_bucheon_huggingface_bje

**🍅 토닥토닥 텃밭**: Hugging Face CLIP 모델로 작물 사진을 진단하고, 당근박사가 처방전을 내려 주는 Gradio 웹 서비스

작물 사진을 올리면 Hugging Face의 CLIP 모델이 어떤 작물인지, 어떤 상태인지 판단하고, 마을 식물 의사 **🥕 당근박사**가 다정한 할아버지 말투로 처방전을 내려 줍니다.

## 기능

- **작물 판단**: 사진이 토마토, 사과, 감자, 포도, 딸기, 고추, 옥수수 중 어떤 작물인지 판단합니다. 확신이 50% 미만이면 "알 수 없는 작물"로 표시합니다.
- **상태 판단**: 건강, 마른 잎, 벌레, 벌레 먹은 잎, 병 반점, 썩은 열매 중 가장 가까운 상태를 고릅니다.
- **확률 그래프**: 작물 판단과 상태 판단 결과를 상위 3개 후보의 확률 막대그래프로 보여줍니다.
- **당근박사의 처방전**: 판단 결과를 Groq LLM에 보내 예상 원인, 처방 3가지, 응원 한마디를 당근박사 말투로 받아옵니다. 건강한 작물에는 원인 대신 관리 팁을 알려줍니다.
- **학습 없이 분류 (zero-shot)**: 후보를 영어 문장으로 적어 두면 CLIP이 사진과 가장 비슷한 문장을 고릅니다. 딕셔너리에 한 줄만 추가하면 작물이나 상태를 늘릴 수 있습니다.
- **아늑한 농장 스타일 화면**: Gradio 웹 화면에 한글 픽셀 폰트(Galmuri), 크림색 바탕, 나무색 테두리를 적용했습니다.

## 파일 구성

```
261216_bucheon_huggingface_bje/
├── 261216_bucheon_huggingface_bje.py   # 웹 서비스 본체 (CLIP + Groq + Gradio)
├── README.md
├── requirements.txt                    # 설치할 패키지 목록
├── .gitignore                          # .env, __pycache__ 제외
└── screenshot/                         # 실행 화면
    ├── result1.png                     # 건강한 토마토
    ├── result2.png                     # 벌레가 있는 줄기
    ├── result3.png                     # 벌레가 갉아 먹은 잎
    └── result4.png                     # 건강한 딸기
```

| 이름 | 하는 일 |
|---|---|
| `clip` | Hugging Face `zero-shot-image-classification` 파이프라인 (CLIP 모델) |
| `CROPS` / `STATES` | CLIP에 보낼 영어 후보 문장과 화면에 보여줄 한국어 이름 |
| `SYSTEM` | 당근박사 캐릭터 설정 (말투, 답변 형식, 약품 이름 금지) |
| `diagnose(image_path)` | 작물 판단 → 상태 판단 → Groq 처방전 순서로 실행하고 `(작물 그래프, 상태 그래프, 처방전)`을 돌려줌 |
| `demo` | Gradio 웹 화면 (사진 입력 1칸, 출력 3칸) |

## 설치

Python 3.11 콘다 환경(`llm`)에서 실행했습니다.

```bash
conda activate llm
pip install -r requirements.txt
```

| 패키지 | 버전 | 용도 |
|---|---|---|
| transformers | 5.27.1 | Hugging Face 모델 불러오기 (`pipeline`) |
| torch | 2.15.0 (CPU) | 모델 실행 |
| gradio | 6.33.1 | 웹 화면 |
| groq | 1.7.0 | 당근박사 처방전 (LLM) |

> 처음 실행할 때 CLIP 모델(약 1.7GB)을 자동으로 내려받아서 시간이 걸립니다. 두 번째 실행부터는 저장된 모델을 사용합니다.

## HF 토큰 설정 (HF_TOKEN)

사용하는 CLIP 모델은 공개 모델이라 **토큰 없이도 실행됩니다.** 토큰을 설정하면 다운로드 제한이 넉넉해지고, 비공개 모델이나 승인이 필요한(gated) 모델도 쓸 수 있습니다.

1. [huggingface.co](https://huggingface.co)에 가입하고 **Settings → Access Tokens**에서 **Read** 권한 토큰을 발급합니다.
2. 프로젝트 폴더에 `.env` 파일을 만들고 키를 넣습니다. Groq 키도 같은 파일에 넣습니다.

```
HF_TOKEN=발급받은_HF_토큰
GROQ_API_KEY=발급받은_Groq_키
```

- `load_dotenv()`가 `.env`를 읽으면 `transformers`가 환경변수 `HF_TOKEN`을 자동으로 사용합니다.
- **Groq**: [console.groq.com](https://console.groq.com)에서 발급합니다.

> ⚠️ `.env` 파일은 깃허브에 올리지 마세요.

## 실행

```bash
conda activate llm
python 261216_bucheon_huggingface_bje.py
```

1. 터미널에 `Running on local URL: http://127.0.0.1:7860`이 나오면 브라우저에서 엽니다.
2. 작물 사진을 끌어다 놓고 **🥕 진단받기**를 누릅니다.
3. 작물 그래프, 상태 그래프, 당근박사의 처방전이 나옵니다. **🧹 다시하기**를 누르면 처음으로 돌아갑니다.

> 💡 코드를 고친 뒤에는 터미널에서 `Ctrl + C`로 서버를 끄고 다시 실행해야 반영됩니다.

## 동작 흐름도 (Flowchart)

```mermaid
flowchart TD
    A[📷 사용자가 작물 사진 업로드] --> B{사진이 있나?}
    B -- 없음 --> B1[사진을 올려주세요 안내]
    B -- 있음 --> C[🤗 CLIP ① 작물 판단<br/>후보 7종과 비교]
    C --> D{확신 50% 이상?}
    D -- 예 --> E[작물 이름 확정]
    D -- 아니오 --> F[알 수 없는 작물]
    E --> G[🤗 CLIP ② 상태 판단<br/>후보 6가지와 비교]
    F --> G
    G --> H[📊 확률 그래프 2개 만들기]
    G --> I[🥕 Groq LLM<br/>작물 + 상태 → 당근박사 처방전]
    H --> J[🖥️ Gradio 화면에 결과 표시]
    I --> J
```

## 실행 화면

### ① 건강한 토마토
작물을 **토마토 97%**로 판단하고, 상태는 **건강해요 79%**입니다. 당근박사가 지금처럼 키우는 관리 팁을 알려줍니다.

![건강한 토마토](screenshot/result1.png)

### ② 벌레가 있는 줄기
줄기만 찍혀서 작물 확신이 31%로 낮아 **알 수 없는 작물**로 표시하지만, 상태는 **벌레가 있어요 74%**로 판단합니다.

![벌레가 있는 줄기](screenshot/result2.png)

### ③ 벌레가 갉아 먹은 잎 (접사)
잎 일부만 찍혀 작물은 알 수 없지만, 상태는 **벌레가 잎을 갉아 먹었어요 78%**로 판단합니다.

![벌레가 갉아 먹은 잎](screenshot/result3.png)

### ④ 건강한 딸기
잎과 열매가 함께 보여서 작물을 **딸기 100%**로 확실하게 판단하고, 상태는 **건강해요 68%**입니다.

![건강한 딸기](screenshot/result4.png)

## 사용 모델

| 모델 | 제공 | 역할 |
|---|---|---|
| [`openai/clip-vit-large-patch14`](https://huggingface.co/openai/clip-vit-large-patch14) | Hugging Face | 사진과 글을 비교하는 zero-shot 이미지 분류. 작물 판단과 상태 판단에 사용 |
| `openai/gpt-oss-20b` | Groq API | 판단 결과를 바탕으로 당근박사 말투의 처방전 작성 |

### 모델을 바꾼 과정

처음에는 잎 병해 전용 모델 [`linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`](https://huggingface.co/linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification)(38종 분류)을 사용했습니다.

| 테스트 사진 | MobileNet (잎 병해 전용) | CLIP (zero-shot) |
|---|---|---|
| PlantVillage 데이터셋 (잎 한 장, 단색 배경) | ✅ 99~100% 정확 | ❌ 토마토 잎을 감자로 판단 |
| 실제 사진 (식물 전체, 복잡한 배경) | ❌ 15~60%, 토마토를 "포도 검은썩음병"으로 판단 | ✅ 작물 96~100% 정확 |

이 서비스에 쓸 사진은 대부분 **식물 전체가 찍힌 실제 사진**이라서, 장면 전체를 이해하는 CLIP으로 바꿨습니다.

### 한계

- CLIP은 **잎 한 장만** 찍은 사진에서는 작물을 잘못 판단할 수 있습니다. 열매나 식물 전체가 보이게 찍어야 정확합니다.
- 상태 판단은 "병 반점이 있다" 수준까지이며, **정확한 병 이름은 진단하지 않습니다.**
- 처방전은 LLM이 쓴 참고용 조언입니다. 심각한 경우에는 농업기술센터 같은 전문가에게 문의해야 합니다.
