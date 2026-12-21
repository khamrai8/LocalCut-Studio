"""Interface localization. Stored project values and media content stay canonical."""
from pathlib import Path
import json
import os
import re
import tempfile
import tkinter as tk

def settings_path():
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    return base / "LocalCut-Studio" / "settings.json"

def load_language(path=None):
    path = Path(path) if path is not None else settings_path()
    try:
        language=json.loads(path.read_text(encoding="utf-8")).get("language", "ko")
        return language if language in ("ko","en") else "ko"
    except (OSError,ValueError,AttributeError,TypeError):
        return "ko"

def save_language(language,path=None):
    if language not in ("ko","en"):
        raise ValueError("Unsupported interface language")
    path=Path(path) if path is not None else settings_path()
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        data=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data,dict):data={}
    except (OSError,ValueError):data={}
    data["language"]=language
    # Write atomically; never change project JSON or media.
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,mode="w",encoding="utf-8",delete=False) as f:
            tmp=Path(f.name);json.dump(data,f,ensure_ascii=False,indent=2)
        tmp.replace(path)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)

LANGUAGE=load_language()

EN={
"AI 축약 (AI판)":"AI Shortening (AI)",
"AI 축약은 AI Edition에서 사용할 수 있습니다. 일반판에서도 영상 제작과 인터뷰 편집은 가능합니다.":"AI shortening requires AI Edition. Video creation and interview editing are available in Standard Edition.",
"실행 환경 / AI 설정":"Runtime / AI setup",
"AI 모델 설치 안내":"AI model setup",
"AI 축약 실행 환경이 없습니다. 실행 환경 / AI 설정에서 준비하세요.":"AI shortening runtime is missing. Open Runtime / AI setup for instructions.",
"준비":"Ready",
"인터뷰 영상 편집기 열기":"Open Interview Editor",
"AI 인터뷰 자동 축약":"AI Interview Shortening",
"사진 / 자막 배치 설정":"Photo / Caption Layout",
"도구":"Tools",
"AI 축약":"AI Shortening",
"인터뷰 편집":"Interview Editor",
"장면 {scenes}개 · BGM {music}곡 · {minutes:02}:{seconds:02}":"{scenes} scenes · {music} music tracks · {minutes:02}:{seconds:02}",
"＋ 사진/영상 추가":"+ Add media",
"▣ 인트로":"▣ Intro",
"◆ 중간 메시지":"◆ Insert card",
"■ 마지막 메시지":"■ End card",
"✎ 메시지 수정":"✎ Edit card",
"↑ 위로":"↑ Up",
"↓ 아래로":"↓ Down",
"× 삭제":"× Remove",
"프로젝트 저장":"Save project",
"불러오기":"Open project",
"▶ MP4 출력":"▶ Export MP4",
"장면 목록":"Scenes",
"시작":"Start",
"종류":"Type",
"파일 / 메시지":"File / card",
"초":"Sec",
"자막":"Caption",
"미리보기 · 장면 설정":"Preview / scene",
"미리보기 크기":"Preview size",
"크기":"Size",
"장면을 선택하세요":"Select a scene",
"원본 재생 / 열기":"Open original",
"재생 시간 (초)":"Duration (sec)",
"자막 (줄바꿈 가능)":"Caption (multiline)",
"장면 시작/끝 페이드 (검정)":"Fade to/from black",
"장면 설정 적용":"Apply scene settings",
"메시지 내용 / 디자인 수정":"Edit card text / design",
"이전 버전 시간 지정 자막 수정":"Edit legacy timed captions",
"BGM 트랙":"Music tracks",
" · 인터뷰 구간 자동 감쇠":" · Auto ducking in interviews",
"＋ 추가":"+ Add",
"수정":"Edit",
"삭제":"Remove",
"곡":"Track",
"시작 초":"Start (s)",
"종료 초":"End (s)",
"볼륨 %":"Volume %",
"인터뷰 중 비율 %":"Ducking %",
"출력 중":"Exporting",
"MP4 출력이 끝난 후 프로그램을 닫아 주세요.":"Please wait for MP4 export to finish before closing.",
"사진":"Photo",
"메시지":"Card",
"인터뷰":"Interview",
"전체 재생 시간 {minutes}분 {seconds}초 ({total:.1f}초)":"Total {minutes}m {seconds}s ({total:.1f}s)",
"미디어":"Media",
"{count}개 선택 — 순서 이동 가능":"{count} selected — reorder available",
"미리보기 불가":"Preview unavailable",
"오류":"Error",
"재생 시간을 확인하세요.":"Check the duration.",
"사진 배치":"Photo layout",
"사진을 하나 이상 선택하세요.":"Select at least one photo.",
"자막 배치":"Caption layout",
"기존 오버레이":"Overlay",
"별도 하단 영역":"Separate lower band",
"자막 위치":"Caption position",
"상단":"Top",
"중앙":"Center",
"하단":"Bottom",
"사진 크기 (%)":"Photo scale (%)",
"사진 위치":"Photo position",
"자막 크기 (FHD 기준)":"Caption size (FHD)",
"자막 배경 불투명도 (%)":"Caption background opacity (%)",
"사진 {count}장 선택 · 체크한 항목만 적용":"{count} photos selected · Apply checked fields only",
"설정 오류":"Settings error",
"숫자 범위를 확인하세요.":"Check the numeric range.",
"별도 하단 영역은 자막 위치를 하단으로 고정합니다.":"A separate lower band fixes captions to the bottom.",
"적용":"Apply",
"취소":"Cancel",
"기준 장면 하나만 선택하세요.":"Select only one reference scene.",
"메시지 장면을 선택하세요.":"Select a text card scene.",
"기존 메시지 수정":"Edit text card",
"메시지 추가":"Add text card",
"메인 메시지":"Main text",
"보조 메시지 (선택)":"Subtitle (optional)",
"표시 시간 (초)":"Duration (sec)",
"메인 글자 크기":"Main font size",
"보조 글자 크기":"Subtitle font size",
"배경색":"Background color",
"메인 글자색":"Main text color",
"보조 글자색":"Subtitle color",
"페이드 효과":"Fade",
"시간 또는 글자 크기를 확인하세요.":"Check the duration or font size.",
"메시지를 입력하세요.":"Enter text for the card.",
"수정 적용":"Apply changes",
"추가":"Add",
"이 장면에 이전 버전 시간 지정 자막이 없습니다.":"This scene has no legacy timed captions.",
"이전 버전 자막 수정":"Edit legacy captions",
"저장":"Save",
"삭제 확인":"Confirm removal",
"선택한 {count}개 장면을 목록에서 삭제할까요? 원본 파일은 유지됩니다.":"Remove {count} selected scenes from the list? Original files will be kept.",
"원본 열기 오류":"Could not open original",
"BGM 설정":"Music settings",
"인터뷰 중 볼륨 비율 %":"Interview volume ratio %",
"시간/볼륨 값을 확인하세요.":"Check timing and volume values.",
"음악":"Audio",
"프로젝트":"Project",
"기존 프로젝트 보존을 위해 새 파일명을 지정하세요.":"Choose a new filename to preserve the existing project.",
"저장 오류":"Save error",
"프로젝트 V1.7 / V2":"Project V1.7 / V2",
"확인":"Confirm",
"현재 편집 내용을 교체할까요?":"Replace the current project?",
"이전 프로젝트 변환":"Legacy project conversion",
"메시지와 시간 지정 자막을 장면별로 변환했습니다. 자막은 목록에 표시되며 기존 위치와 시간을 유지합니다. 새 이름으로 저장하세요.":"Text cards and timed captions were converted to individual scenes. Caption positions and times are preserved. Save under a new name.",
"파일 누락":"Missing files",
"원래 위치에 파일을 복원하세요.":"Restore the files to their original locations.",
"아래 미디어 파일을 찾을 수 없습니다. 프로젝트 폴더 또는 원래 위치를 확인하세요.":"The following media files are missing. Check the project folder or original locations.",
"불러오기 오류":"Open project error",
"출력":"Export",
"장면을 추가하세요.":"Add at least one scene.",
"고화질 MP4 출력 설정":"MP4 export settings",
"최고화질 (CRF 14)":"Very high (CRF 14)",
"표준 (CRF 19)":"Standard (CRF 19)",
"고화질 (CRF 16)":"High (CRF 16)",
"초고화질 (CRF 10)":"Maximum (CRF 10)",
"출력 해상도":"Resolution",
"압축 품질":"Quality",
"인코딩 프리셋":"Encoding preset",
"Lanczos 리사이징 · H.264 · 30fps\n4K 및 slow는 처리 시간과 임시 디스크 사용량이 증가합니다.":"Lanczos scaling · H.264 · 30 fps\n4K and slow encoding increase render time and temporary disk usage.",
"출력 파일 선택":"Choose output file",
"MP4 출력 준비 중…":"Preparing MP4 export…",
"출력 중…":"Exporting…",
"MP4 파일 저장 완료":"MP4 file saved",
"MP4 출력 완료":"MP4 export complete",
"MP4 출력 실패":"MP4 export failed",
"출력 완료":"Export complete",
"출력 오류":"Export error",
"영상":"Video",
"모든 파일":"All files",
"안내":"Information",
"영상을 선택하세요":"Select videos",
"설정 범위를 확인하세요":"Check the settings range",
"AI 설정":"AI settings",
"deep-filter.exe 파일을 선택하세요. 공식 다운로드 버튼을 이용하세요.":"Select deep-filter.exe. Use the official download button.",
"모델 파일 경로를 확인하세요.":"Check the model file path.",
"적용할 기능을 선택하세요":"Select at least one editing feature",
"결과 저장 폴더":"Output folder",
"완료":"Complete",
"일괄 처리 종료. 결과와 실패 로그를 확인하세요.":"Batch processing finished. Review the results and error log.",
"인터뷰 영상 편집":"Interview Editor",
"침묵 제거 · 배속 · 잡음 제거 · 음량":"Silence removal · Speed · Denoise · Volume",
"선택 영상 일괄 편집":"Process selected",
"영상 목록":"Videos",
"＋ 영상 추가":"+ Add videos",
"전체 선택":"Select all",
"NG 제외":"Exclude NG",
"처리 로그":"Processing log",
"편집 설정":"Edit settings",
"침묵 제거 적용":"Remove silence",
"배속 적용":"Change speed",
"두 항목을 해제하면 기존 길이를 유지합니다.":"Uncheck both to keep the original duration.",
"침묵 기준 dB (-80~-10)":"Silence threshold dB (-80 to -10)",
"최소 침묵 초 (0.2~10)":"Minimum silence (0.2–10 s)",
"앞뒤 유지 초 (0~2)":"Padding (0–2 s)",
"배속 (1~1.5)":"Speed (1–1.5×)",
"보통":"Medium",
"잡음 제거 강도":"Denoise strength",
"끄기":"Off",
"약하게":"Light",
"강하게":"Strong",
"자동 평준화":"Normalize",
"잡음 제거 후 음량 조절":"Volume after denoise",
"원본 유지":"Keep original",
"기존 FFmpeg":"FFmpeg",
"잡음 제거 방식":"Denoise method",
"AI 일반":"AI standard",
"AI 강력":"AI strong",
"복합":"Hybrid",
"공식 AI 다운로드":"Official AI download",
"AI 실행 파일":"AI executable",
"실행 파일":"Executable",
"AI 모델 (선택)":"AI model (optional)",
"모델":"Model",
"찾기":"Browse",
"AI 모드는 음성을 모노로 처리합니다. 복합은 AI + 약한 FFmpeg 필터입니다.":"AI modes process speech in mono. Hybrid uses AI plus a light FFmpeg filter.",
"처리 중":"Processing",
"편집 완료 후 닫아 주세요.":"Please wait for editing to finish before closing.",
"AI 인터뷰 축약":"AI Interview Shortening",
"로컬 음성 인식 · 발언 내용 기반 편집":"Local speech recognition · Content-aware cuts",
"인터뷰 목록":"Interviews",
"등록 영상 {count}개":"{count} videos added",
"목록 비우기":"Clear list",
"등록 목록만 비울까요? 실제 영상은 삭제되지 않습니다.":"Clear the list only? Actual video files will not be deleted.",
"＋ 인터뷰 추가":"+ Add interviews",
"선택 제거":"Remove selected",
"축약 설정":"Shortening settings",
"반복 발언 제거":"Remove repeated statements",
"불필요한 추임새 제거":"Remove unnecessary fillers",
"서론 및 부연 설명 제거":"Remove digressions",
"편집 강도":"Editing strength",
"균형":"Balanced",
"적극적으로":"Aggressive",
"로컬 LLM 모델":"Local LLM model",
"제외할 주제 (선택)":"Topics to exclude (optional)",
"발언의 내용으로 축약하며 길이를 강제하지 않습니다. 음성 인식 캐시 및 편집 보고서는 PC에 저장됩니다.":"Cuts are based on content, not a fixed target length. Transcripts and reports are stored on your computer.",
"영상 선택":"Select videos",
"편집할 인터뷰를 선택하거나 전체 영상 편집을 사용하세요.":"Select interviews or use Edit all videos.",
"전체 편집":"Edit all",
"{count}개 영상을 같은 설정으로 편집할까요?":"Edit {count} videos with the same settings?",
"{count}개 영상 처리 중…":"Processing {count} videos…",
"선택 영상 AI 편집":"AI edit selected",
"전체 영상 AI 편집":"AI edit all",
"작업 종료":"Finished",
"작업 종료 · 로그 확인":"Finished · Review log",
"작업 종료 후 닫아 주세요.":"Please wait for processing to finish before closing.",
"자막이 너무 깁니다. 글자 크기를 줄이세요.":"Caption is too long. Reduce its font size.",
"지원하지 않는 프로젝트 형식":"Unsupported project format",
"선택된 사진이 없습니다.":"No photos selected.",
"영상 길이가 너무 짧습니다.":"Video duration is too short.",
"출력 설정 오류":"Invalid export settings",
"새 출력 파일명을 지정하세요.":"Choose a new output filename.",
"BGM 시간 또는 볼륨 오류":"Invalid music timing or volume",
"영상 길이 확인 실패":"Could not determine video duration",
"남은 영상이 너무 짧습니다":"Remaining video is too short",
"길이 확인 실패":"Could not determine duration",
"Whisper 캐시 사용":"Using Whisper cache",
"음성 인식 결과 없음":"No speech recognized",
"로컬 LLM 주제별 편집 분석 중":"Local LLM is analyzing topics",
"구간 형식 오류":"Invalid cut range format",
"제외 주제 미지정":"Excluded topic not specified",
"AI 분석 실패: 원본 유지":"AI analysis failed: original retained",
"삭제할 발언 없음: 원본 유지":"No speech to remove: original retained",
"영상 연결 중":"Joining video",
"장면 연결 중":"Joining scenes",
"BGM 믹싱 중":"Mixing music",
"로컬 Whisper 모델 로딩 중":"Loading the local Whisper model",
" / README.md의 AI 설치 안내 확인":" / See the AI setup section in README.md",
"한글 지원 글꼴을 설치하거나 fonts/caption.ttf에 복사하세요.":"Install a compatible font or copy it to fonts/caption.ttf.",
"LOCALCUT_FONT 경로의 글꼴 파일을 찾을 수 없습니다.":"Font file not found at LOCALCUT_FONT.",
"언어 / Language":"Language / 언어",
"언어 설정":"Language settings",
"언어 변경을 저장했습니다. 현재 프로젝트를 저장한 뒤 앱을 다시 실행하면 적용됩니다.":"Language preference saved. Save your current project and restart the app to apply it.",
"언어 설정 저장 실패":"Could not save language preference",
}

def tr(text, **values):
    """Translate interface-owned labels only, never user captions or paths."""
    if not isinstance(text,str):return text
    translated=EN.get(text,text) if LANGUAGE=="en" else text
    return translated.format(**values) if values else translated

# Known application event prefixes; keep following filenames, errors and transcript
# content verbatim. No locale changes to the engine's event codes.
_PREFIX={
    "파일 없음: ":"Missing file: ",
    "재생 시간 오류: ":"Invalid duration: ",
    "AI 처리 실패: ":"AI processing failed: ",
    "처리 중: ":"Processing: ",
    "실패: ":"Failed: ",
    "완료: ":"Complete: ",
    "음성 인식/캐시: ":"Speech recognition/cache: ",
    "LLM 분석: ":"LLM analysis: ",
    "AI 구간 재검증: ":"Revalidating AI ranges: ",
    "후보 [":"Candidate [",
    "제거 [":"Removed [",
    "예상 길이: ":"Estimated duration: ",
    "삭제할 발언 없음: 원본 유지 / 보고서 ":"No cuts: original retained / Report ",
    "모델 미설치: ollama pull ":"Missing model: ollama pull ",
    "설치/실행 오류: ":"Setup/runtime error: ",
}
def event_text(text):
    if LANGUAGE!="en" or not isinstance(text,str):return text
    match=re.fullmatch(r"장면 (\d+)/(\d+) 변환 중",text)
    if match:return f"Rendering scene {match[1]}/{match[2]}"
    if text in EN:return EN[text]
    for prefix in sorted(_PREFIX,key=len,reverse=True):
        if text.startswith(prefix):
            # Translate only app-defined structural words in known events.
            suffix=text[len(prefix):]
            if prefix in ("완료: ","음성 인식/캐시: ","LLM 분석: ","예상 길이: "):
                suffix=re.sub(r"(?<=\d)초(?=\s|$)","s",suffix)
                suffix=suffix.replace(" / 전체 "," / Total ")
            if suffix.endswith(" / README.md의 AI 설치 안내 확인"):
                suffix=suffix[:-len(" / README.md의 AI 설치 안내 확인")]+EN[" / README.md의 AI 설치 안내 확인"]
            return _PREFIX[prefix]+suffix
    return text

def filetypes(types):
    return [(tr(label),pattern) for label,pattern in types]

class Choice:
    """A display StringVar that returns the unchanged canonical model value."""
    def __init__(self,master,choices,value):
        self.choices=tuple(choices)
        self.display=tuple(tr(value) for value in self.choices)
        if len(set(self.display))!=len(self.display):
            raise ValueError("Translated choice labels must be unique")
        self.var=tk.StringVar(master=master)
        self.set(value)
    def get(self):
        value=self.var.get()
        return self.choices[self.display.index(value)] if value in self.display else value
    def set(self,value):
        self.var.set(self.display[self.choices.index(value)] if value in self.choices else value)
