# Jakeho

[English](README.md) · **한국어**

## 이게 뭐냐면요

Jakeho는 만년필로 쓴 손글씨를 바탕으로 만든 한글 글꼴이에요. **Daily**에는 평소 메모할 때 빠르게 써 내려가는 필체를 담았어요. **Formal**은 좀 더 천천히 바른 글씨를 써야 할 때 사용하는 필체를 담았어요. **Code**는 Daily의 글자 모양을 살리면서 코드를 읽기 편하도록 글자 폭을 일정하게 맞췄어요. 세 글꼴 모두 현대 한글 11,172자를 지원해요.

[0.877 다운로드](https://github.com/jakeho/jakeho-font/releases/tag/0.877) · [SIL 오픈 폰트 라이선스 1.1](LICENSE) · [소스에서 빌드하고 검증하기](#소스에서-빌드하고-검증하기)

![Jakeho Daily와 Formal로 쓴 한글, 영문, 숫자](output/Jakeho%200.877/Screenshots/Letters.png)

## 누가 쓴다고 이 글꼴을 만들었냐고요?

2026년 7월, 교보문고에서 연 손글씨 대회에 참가했었지만 그다지 뛰어나지 못했던 손글씨를 제출한 탓에 입상은 하지 못했어요. 1등 수상작은 손글씨를 글꼴로 만들게 되는데, 대회에 참가했던 이유가 내 손글씨로 만들어진 폰트를 갖고 싶다는 생각이 들어서였어요. 1등은 고사하고 근처도 못갔던 내 손글씨로 만들어진 글꼴이 이제는 누구나 쉽게 만들 수 있는 세상이 되었기에 Astra를 이용해서 직접 만들어봤어요.


## 글꼴 구성

| 글꼴 | 굵기 | 글자 폭 |
| --- | --- | --- |
| Jakeho Daily | Thin 100, Regular 400, Bold 700 | 영문과 숫자는 글자마다 폭이 다르고, 한글은 한 자에 0.904 em |
| Jakeho Formal | Thin 100, Regular 400, Bold 700 | 영문과 숫자는 글자마다 폭이 다르고, 한글은 한 자에 0.904 em |
| Jakeho Code | Regular 400, Bold 700 | 한 칸에 0.500 em, 한글 한 자는 두 칸 |

Daily와 Formal은 굵기를 바꿔도 문장 길이가 그대로예요. Jakeho Code의 Regular와 Bold는 각각 같은 굵기의 Daily를 바탕으로 만들었어요. 두 굵기 모두 D2Coding과 같은 칸 너비를 사용해 굵은 글씨를 섞어 써도 열이 맞아요.

편집기에서 `liga`와 `calt`를 켜면 `=>`, `!=` 같은 연산자 조합 112가지를 한 기호로 이어서 보여 줘요. 숫자 0 가운데에 점을 표시하려면 `cv01`을 켜세요.

[Thin, Regular, Bold 비교하기](output/Jakeho%200.877/Screenshots/Weights.png) · [문단으로 보기](output/Jakeho%200.877/Screenshots/Reading.png)

<details>
<summary>Jakeho Code의 굵기, 열 정렬, 합자 비교하기</summary>

![20 px로 표시한 Jakeho Code Regular와 Bold의 열 정렬 및 연산자 합자 비교](output/Jakeho%200.877/Screenshots/Code.png)

</details>

### 다운로드와 설치

| 다운로드 | 구성 |
| --- | --- |
| [Static ZIP](https://github.com/jakeho/jakeho-font/releases/download/0.877/Jakeho-0.877-Static.zip) | 세 글꼴을 모두 쓰려면 이 파일 하나면 돼요. 굵기별로 나뉜 정적 글꼴 파일 8개가 들어 있어요. |
| [Code ZIP](https://github.com/jakeho/jakeho-font/releases/download/0.877/Jakeho-0.877-Code.zip) | Jakeho Code의 Regular와 Bold만 담았어요. 두 파일은 Static ZIP에도 들어 있어요. |
| [Variable ZIP](https://github.com/jakeho/jakeho-font/releases/download/0.877/Jakeho-0.877-Variable.zip) | Daily와 Formal의 굵기를 100부터 700까지 자유롭게 조절할 수 있는 가변 글꼴이에요. 고정폭 글꼴도 필요하면 Code ZIP을 함께 받으세요. |

압축을 풀고 TTF 파일을 설치한 뒤 사용하던 앱을 다시 열어 주세요. 같은 글꼴을 중복해서 설치하지 않도록 Daily와 Formal은 각각 정적 글꼴과 가변 글꼴 중 한 가지 형식만 선택하세요. 앱에서 굵기를 바꿔도 글자가 똑같이 보인다면 정적 글꼴을 써 보세요.

macOS에서 새 버전을 설치할 때 서체 관리자가 기존 글꼴을 찾으면 새 글꼴로 바꿔 주세요. 이전 버전이 계속 표시되면 **파일 > 중복 해결**에서 **수동으로 해결**을 누르고 새 버전을 선택하세요.

## 빌드와 소스

### 소스에서 빌드하고 검증하기

Python 3.12를 준비하고 프로젝트 최상위 폴더에서 아래 명령을 실행하세요. 필요한 패키지와 버전은 [requirements.txt](requirements.txt)에 명시돼 있어요.

빌드 스크립트는 `sources/`에 있는 편집 가능한 글자 도안과 기본 글꼴을 사용해요. 중간 단계의 글꼴은 메모리에서 만들고, 완성한 글꼴과 배포용 ZIP 파일 3개를 `output/`에 저장해요. 미리 글꼴을 설치하거나 이전 버전을 받아 둘 필요는 없어요.

~~~sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m scripts.build
.venv/bin/python -m scripts.check
~~~

검증 스크립트는 한글 11,172자와 연산자 합자 112종을 확인해요. Code의 글자 폭이 D2Coding과 같은지, Bold의 획이 Regular보다 굵은지도 검사해요. 정적 글꼴과 가변 글꼴의 윤곽선을 비교하고 글꼴 정보, 배포 파일의 구성과 라이선스도 확인해요.

macOS에서는 아래 명령으로 글꼴 파일 10개의 SHA-256 해시가 [0.877 빌드의 해시](scripts/approved-0.877.sha256)와 일치하는지 확인할 수 있어요.

~~~sh
(cd 'output/Jakeho 0.877' && shasum -a 256 -c ../../scripts/approved-0.877.sha256)
~~~

### macOS에서 추가로 확인하기

Chrome, Node.js, Playwright로 이 문서에 쓰인 글꼴 예시 이미지 4장을 다시 만들 수 있어요. 두 번째 명령 끝에 `--installed`를 붙이면 앱이 설치된 정적 글꼴을 이름으로 찾을 수 있는지 확인하고, 설치본과 배포본으로 같은 문장을 표시했을 때 글자 폭과 획이 차지하는 면적을 비교해요.

~~~sh
npm install --prefix .venv --no-save --package-lock=false playwright@1.62.1
NODE_PATH="$PWD/.venv/node_modules" node scripts/family_screens.js
~~~

Apple 명령줄 도구로 굵기별 글자 간격과 Code의 열 정렬을 확인할 수 있어요. 마지막 명령은 글꼴을 새로 등록하지 않고 현재 사용자 계정에 설치된 글꼴과 배포본을 비교해요.

~~~sh
xcrun --sdk macosx clang -fobjc-arc -O2 -framework Foundation -framework AppKit -framework CoreText scripts/measure_mac.m -o .venv/measure_mac
.venv/measure_mac 'output/Jakeho 0.877'
xcrun --sdk macosx clang -fobjc-arc -O2 -framework Foundation -framework AppKit -framework CoreText scripts/check_code_mac.m -o .venv/check_code_mac
.venv/check_code_mac 'output/Jakeho 0.877/Static'
xcrun --sdk macosx clang -fobjc-arc -fblocks -O2 -framework Foundation -framework AppKit -framework CoreText scripts/check_installed_mac.m -o .venv/check_installed_mac
.venv/check_installed_mac 'output/Jakeho 0.877/Static'
~~~

### 소스 파일

| 파일 | 역할 |
| --- | --- |
| [Daily](sources/daily.py), [Formal](sources/formal.py) | 두 필체의 한글 자모와 기본 배치 정의 |
| [Formal 한글](sources/formal_hangul.py), [Formal 영문과 기호](sources/formal_roman.py) | 한글 자모와 영문자, 숫자, 문장 부호의 획 정의 |
| [Upright](scripts/upright.py), [Formal 굵기별 도안](scripts/formal_weights.py), [contours](scripts/contours.py) | 기존 글자 폭에 맞춰 도안을 배치하고 굵기별 곡선을 연결 |
| [Latin](sources/latin.py), [Keyboard](sources/keyboard.py) | 영문자, 기호, 연산자를 그리는 펜의 경로 정의 |
| [Lettering](scripts/lettering.py) | 글자 도안과 숫자 조합 |
| [Geometry](scripts/geometry.py), [axes](scripts/axes.py), [spacing](scripts/spacing.py), [fitting](scripts/fitting.py) | 굵기에 따른 획의 변화 계산과 글자 배치 |
| [Fonts](scripts/fonts.py), [masters](scripts/masters.py) | 여러 글꼴에 공통으로 쓰는 도안을 메모리에서 생성 |
| [Build](scripts/build.py) | 글자별 폭과 코딩용 고정폭 적용, 배포 파일 생성 |
| [Check](scripts/check.py) | 세 글꼴의 동작, 라이선스 정보, 배포 파일 구성 검증 |

## 라이선스와 재배포

Jakeho 글꼴 소프트웨어에는 [SIL 오픈 폰트 라이선스 1.1](LICENSE)이 적용돼요. 적용 대상은 Daily, Formal, Code 글꼴 파일과 `sources/`의 글자 도안, `scripts/`의 빌드·테스트·글꼴 예시 생성 스크립트, 빌드 파일 목록, 프로젝트 문서예요. 외부 도구와 패키지에는 각각의 라이선스가 적용돼요.

세 글꼴 모두 [NAVER D2 Coding Ligature 1.4.0](sources/D2CodingLigature.ttf)의 일부 글자와 OpenType 레이아웃 테이블을 사용해요. [원본 라이선스](https://github.com/naver/d2-coding-font/blob/master/OFL.txt)에서 지정한 예약 글꼴 이름은 `D2Coding`과 `D2Coding-Bold`예요. Jakeho의 세 글꼴은 모두 이와 다른 이름을 사용해요.

글꼴 소프트웨어는 자유롭게 공유하고 수정할 수 있어요. 공개 저장소에 올리거나 다른 방식으로 재배포할 때는 OFL 1.1을 유지하고 각 배포 파일에 들어 있는 [저작권 고지와 라이선스](LICENSE)를 함께 제공해 주세요. 수정한 글꼴의 기본 이름으로 NAVER의 예약 글꼴 이름을 쓰려면 서면 허가가 필요해요. 원저작자가 수정본을 보증하는 것처럼 홍보해서도 안 돼요.

글꼴이나 개별 구성 요소를 따로 판매할 수는 없어요. 개인적으로 수정한 내용을 공개할 의무는 없어요. 자세한 내용은 [SIL의 글꼴 수정 안내](https://openfontlicense.org/how-to-modify-ofl-fonts/)를 참고하세요.

개인용으로도 상업용으로도 사용할 수 있어요. Jakeho로 만든 문서나 작품에는 OFL이 적용되지 않아요. [SIL의 글꼴 사용 안내](https://openfontlicense.org/how-to-use-ofl-fonts/)에서 더 알아보세요.
