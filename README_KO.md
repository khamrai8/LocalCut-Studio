# LocalCut Studio

![LocalCut Studio](assets/localcut-wordmark.png)

**Your videos. Your AI. Your machine.**

[English README](README.md)

LocalCut Studio is a desktop video-making toolkit built around local media processing. Arrange photos, videos and text cards; mix music; clean up interviews; and use local speech recognition and a local LLM to suggest and apply content-based cuts.

> **0.3.1-alpha · Windows-first · Korean / English UI**
>
> Early release candidate. Review all AI-generated edits before use. The 0.1.0 Windows build and 0.2.0 desktop layout were checked by the project owner; the 0.3.1 bilingual main window and both tool windows opened successfully on the owner's Windows PC, and the portable demo loaded. A fresh Windows demo export and live AI test have not been confirmed for 0.3.1.

## 무엇을 할 수 있나요?

| 기능 | 설명 |
| --- | --- |
| 영상 제작 | 사진·동영상·인트로·중간 메시지·엔딩을 목록에서 배열 |
| 자막 | 장면별 줄바꿈 자막, 위치·크기·투명도, 사진 별도 하단 영역 |
| BGM | 여러 곡의 재생 구간 지정, 영상/인터뷰 구간 음악 볼륨 감소 |
| 프로젝트 | JSON 저장 및 불러오기, 이전 V1.7/V2 프로젝트 변환 |
| 출력 | FHD/QHD/4K, H.264 MP4 / 30fps, 품질·인코딩 속도 선택 |
| 인터뷰 편집 | 침묵 제거, 배속, 잡음 제거, 음량 평준화, 개별 또는 일괄 처리 |
| 로컬 AI 축약 | 음성 인식 후 반복·추임새·불필요한 부연·지정 주제를 제거할 구간 제안 및 편집 |

### 설치 (Windows)

1. [Python 3.12 Windows 버전](https://www.python.org/downloads/windows/)을 설치합니다. Python Launcher(`py`)와 Tkinter가 포함되어 있어야 합니다.
2. 소스 ZIP을 임의의 새 폴더에 압축 해제합니다.
3. `SETUP.bat`을 한 번 실행합니다. 가상환경과 기본 패키지를 설치합니다.
4. `START.bat`으로 프로그램을 실행합니다. 실행할 때마다 패키지를 다시 설치하지 않습니다.

기본 기능은 AI 구성 없이 사용할 수 있습니다. 설치 과정에서는 인터넷 연결이 필요합니다. 소스 배포물에는 Python, FFmpeg 실행 파일, 모델, 폰트 또는 DeepFilter 실행 파일을 직접 포함하지 않습니다. 기본 FFmpeg는 imageio-ffmpeg 패키지에서 제공되는 실행 파일을 사용하며, 시스템 FFmpeg 또는 환경변수 `LOCALCUT_FFMPEG`로 지정한 실행 파일도 지원합니다. H.264(libx264) 및 AAC 인코더가 필요합니다.

### 영상 만들기

1. 사진/영상 추가 버튼으로 미디어를 가져옵니다.
2. Shift/Ctrl을 사용해 여러 장면을 선택하고 순서를 바꿉니다.
3. 인트로, 중간 메시지, 마지막 메시지를 넣습니다. 기존 메시지는 수정 버튼 또는 목록 더블클릭으로 수정합니다.
4. 각 사진의 재생 시간 및 자막을 입력한 뒤 **장면 설정 적용**을 누릅니다. 사진이 잘리지 않도록 별도 하단 자막 영역을 선택할 수도 있습니다.
5. BGM을 추가하고 타임라인 기준 시작/종료 시간 및 인터뷰 중 음악 비율을 설정합니다. 장면 순서를 변경해도 기존 BGM 절대 시간은 자동 이동하지 않습니다.
6. 프로젝트 저장 후 **최종 MP4 출력**에서 해상도, 품질, 속도를 선택하고 새 파일명을 지정합니다.

미리보기 제목 옆 **크기** 슬라이더를 움직여 미리보기 크기를 변경할 수 있습니다. BGM 영역은 기본 2행을 기준으로 화면 크기와 DPI에 맞춰 배치되고, 구분선을 끌어 높이를 조절할 수 있습니다.

기존 미디어는 그대로 유지합니다. 0.3.1부터 상대 경로는 프로젝트 JSON 폴더를 기준으로 찾으며 이전 프로그램 폴더 기준 경로도 지원합니다. 프로젝트 JSON과 하위 미디어 폴더를 함께 보관하면 다른 위치로 이동할 수 있습니다. 새 프로젝트 저장 시 JSON 폴더 내 파일은 상대 경로, 외부 파일은 절대 경로로 기록합니다. 원래 위치가 사라진 절대 경로는 자동으로 재검색하지 않습니다. 프로젝트와 출력 파일의 파일명은 새 이름을 사용하세요. 프로젝트 JSON은 원본 경로를 참조하므로 미디어 파일을 이동하면 기존 위치에 복원해야 할 수 있습니다. 미리보기는 선택 장면의 이미지 또는 원본 재생이며 완성본의 실시간 합성 미리보기는 아닙니다.

### 언어 전환 (한국어 / English)

상단 **도구 → 언어 / Language**에서 한국어 또는 English를 선택한 뒤, 현재 프로젝트를 저장하고 프로그램을 다시 실행합니다. 환경 설정은 Windows에서 `%LOCALAPPDATA%\LocalCut-Studio\settings.json`, Linux에서는 `$XDG_CONFIG_HOME/LocalCut-Studio/settings.json` (기본 `~/.config/LocalCut-Studio/settings.json`)에 보관합니다.

영문 UI에서도 장면 종류, 자막 배치, AI 편집 강도 등 내부 값은 기존 프로젝트 형식과 동일합니다. 사용자 자막, 메시지, 파일명, 원본 경로 또는 자동으로 인식된 발언은 번역하지 않습니다. UI의 언어 선택은 음성 인식 언어와 별개이며 AI 음성 인식은 기존 한국어 설정을 유지합니다. 운영체제/외부 도구의 메시지 및 실제 AI 발언·보고서 내용은 원문대로 표시될 수 있습니다.

### 인터뷰 편집 (선택)

상단 **인터뷰 편집** 버튼 또는 **도구 → 인터뷰 영상 편집기 열기**에서 침묵 제거, 속도, 소음 제거, 음량 조절을 필요한 기능만 선택하여 적용합니다. 기본 FFmpeg 필터는 별도 AI 설치 없이 사용합니다.

더 강한 잡음 제거가 필요하면 [DeepFilterNet 릴리스](https://github.com/Rikorose/DeepFilterNet/releases/tag/v0.5.6)에서 CPU 환경에 맞는 Windows 실행 파일을 별도로 내려받고 도구 내 파일 선택 버튼으로 지정합니다. AI 일반/AI 강력/복합 모드에서는 음성이 모노로 처리됩니다. 신뢰할 수 있는 공식 실행 파일만 사용하세요.

### 로컬 AI 인터뷰 축약 (선택)

1. [Ollama](https://ollama.com/download/windows)를 설치하고 로컬에서 실행합니다.
2. `SETUP.bat`을 먼저 실행한 뒤 `INSTALL_AI.bat`을 실행하세요. faster-whisper, Qwen3 4B 모델과 Whisper small 모델을 최초 1회 내려받습니다.
3. `START.bat` → **AI 축약** 버튼 또는 **도구 → AI 인터뷰 자동 축약**으로 이동합니다.
4. 파일을 추가한 후 선택할 영상 또는 전체 영상에 적용할 제거 유형, 강도, 제외 주제를 지정합니다.
5. 원본 옆에 새 MP4 및 JSON 보고서가 생성됩니다. 삭제할 구간이 없으면 영상은 생성하지 않고 검토 보고서를 남깁니다.

기본 Qwen3 4B 외에 `ollama pull qwen3:8b`로 8B 모델을 설치하면 UI에서 해당 모델을 선택할 수 있습니다. Whisper는 CPU INT8 경로를 사용하므로 별도 GPU가 필수는 아닙니다. Ollama 처리 속도와 메모리 사용량은 모델 및 하드웨어에 따라 달라집니다.

AI는 30~40초 분량에 강제 맞춤하지 않습니다. 원본의 첫·마지막 발언을 보호하고 최소 35%의 재생 시간을 남기도록 제한하며, 발언 순서를 유지하고 자동 배속하지 않습니다. 하지만 음성 인식 및 의미 판단이 틀릴 수 있으므로 결과와 삭제 구간을 반드시 검토하세요. 현재 음성 인식 설정은 한국어(`ko`)입니다.

### 글꼴

Windows는 맑은 고딕을 기본으로 사용합니다. 자막 및 메시지 글꼴을 바꾸려면 사용 권한이 있는 한글 지원 서체를 `fonts/caption.ttf` 또는 `fonts/caption.otf`로 복사하세요. 환경변수 `LOCALCUT_FONT`로 별도 글꼴 파일을 지정할 수도 있습니다. UI 자체에는 시스템 글꼴을 사용합니다. 서체는 배포물에 포함하지 않습니다.

### 개인정보와 로컬 처리

- 기본 영상 처리 및 음성 인식은 PC에서 실행됩니다. AI 편집은 Ollama의 로컬 API(`127.0.0.1:11434`)만 연결하도록 구성되어 있습니다. 모델 및 라이브러리 설치에는 인터넷이 필요하고, 실행 중 설치되지 않은 Whisper 모델을 자동 다운로드하지 않습니다.
- AI 음성 인식 캐시는 Windows에서 `%LOCALAPPDATA%\LocalCut-Studio\ai_cache`, Linux 계열에서는 `$XDG_CACHE_HOME/LocalCut-Studio/ai_cache` (기본 `~/.cache/LocalCut-Studio/ai_cache`)에 저장됩니다. 예전 버전 캐시는 자동으로 가져오지 않습니다.
- 프로젝트 및 AI 보고서에는 원본 경로, 자막, 발언 내용 등이 포함될 수 있습니다. 영상과 함께 민감한 데이터로 취급하고, 불필요하면 사용자가 삭제하세요. 캐시는 자동 삭제되지 않습니다.
- 이 프로그램 자체에 별도 원격 분석/텔레메트리 코드는 추가하지 않았지만, 외부 프로그램의 네트워크 설정과 동작까지 보장하는 보안 감사 제품은 아닙니다.
- 콘텐츠 및 폰트 사용 권한, 소속 기관의 자료 반출 규정을 확인하세요. 소스 저장소에는 실사용 영상, 음악, 자막, 인물 정보, 캐시, 모델, 개인 프로젝트를 올리지 마세요.

### 알려진 제한

- Windows 대상 초기 버전입니다. 0.1.0의 설치·기존 프로젝트 불러오기·MP4 출력은 실제 Windows에서 확인했습니다. 0.2.0의 메인 UI는 Windows에서 확인했으며, 0.3.1의 영문 메인 UI, 인터뷰 편집기, AI 축약 창 및 이동 가능한 데모 프로젝트 불러오기는 Windows에서 확인했습니다. 0.3.1의 Windows 데모 출력 및 실제 AI 축약은 재검증하지 않았습니다. Linux FFmpeg 처리 코어는 합성 자료로 확인했습니다.
- 실제 GPU/CPU 성능 또는 특정 AI 모델 정확도는 보장하지 않습니다. AI 축약은 배속 없이 구간을 제거하는 방식입니다.
- HDR 영상용 톤매핑, 다중 비디오 트랙, 고급 타임라인, 실시간 최종 합성 미리보기는 지원하지 않습니다.
- 4K·고품질 렌더링은 충분한 CPU, 저장 공간, 시간이 필요합니다.
- 한국어 및 영어 UI를 지원합니다. 영어 음성 인식 및 다국어 AI 분석은 이번 UI 변경으로 검증된 기능이 아닙니다.
- 창 크기에 맞춰 상단 편집 버튼이 한 줄 또는 두 줄로 배치됩니다. 하단 저장/불러오기/MP4 출력 영역은 중앙 패널과 별도로 고정했습니다.
- MP4 진행 막대는 완료 장면 수를 나타냅니다. 장면 연결·BGM 믹싱 단계는 별도 작업 상태로 표시되며 전체 소요 시간이나 ETA는 추정하지 않습니다.

## Development and tests

The application uses Python, Tkinter, Pillow, FFmpeg, faster-whisper and Ollama. `maker.py` is the main app; `editor.py` handles audio/silence processing; `smart_editor.py` handles semantic cuts; `localcut.py` provides shared paths and version metadata; `brand.py` generates the original program icon and wordmark; `i18n.py` manages interface translations and the local language preference.

From the project root in an environment with the basic dependencies and a Korean-capable local font:

```bash
python -m unittest discover -s tests -v
```

On Windows use `.venv\Scripts\python.exe` instead of `python` if the virtual environment is not activated. Tests use generated colors, tones, and fictitious text; no interview recordings or downloaded models are required.

## License / release status

공개 준비용 초안입니다. 프로젝트 소유자의 라이선스 선택이 아직 완료되지 않아 이 배포본은 오픈소스 라이선스를 부여하지 않습니다. 공개 전 프로젝트 라이선스와 제3자 구성요소의 배포 조건을 확인해야 합니다. See [THIRD_PARTY.md](THIRD_PARTY.md).
