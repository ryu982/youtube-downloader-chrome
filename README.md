![영상 저장 · YouTube, Shorts, Threads, X용 Chrome 확장 프로그램](docs/banner.svg)

<p align="center">
  <strong>Chrome이나 Aside에서 보고 있는 영상을 내 컴퓨터에 저장하세요.</strong><br>
  팝업을 닫아도 브라우저가 열려 있으면 다운로드가 계속됩니다.
</p>

<p align="center">
  <a href="https://github.com/ryu982/youtube-downloader-chrome/archive/refs/heads/main.zip"><strong>프로젝트 ZIP 다운로드 ↓</strong></a>
  &nbsp; · &nbsp; <a href="#설치하기">설치하기</a>
  &nbsp; · &nbsp; <a href="#영상-저장하기">사용 방법</a>
  &nbsp; · &nbsp; <a href="#문제-해결">문제 해결</a>
</p>

## 어디에 저장되나요?

| 사이트 | 저장할 영상 | 다운로드 폴더 내 위치 |
| --- | --- | --- |
| **YouTube** | 일반 영상, Shorts, 방송이 끝난 뒤 공개된 다시보기 | 📁 `YouTube` |
| **Threads** | 게시물의 첫 번째 영상. 게시물에 영상이 없으면 연결된 Instagram 영상이나 인용한 글의 영상 | 📁 `Threads` |
| **X (트위터)** | 게시물의 첫 번째 영상 또는 개별 주소로 연 영상 | 📁 `X` |

> 게시물에 영상이 여러 개면 첫 번째 영상을 저장합니다. X에서는 주소가 `/video/2`로 끝나는 개별 영상 페이지를 열면 두 번째 영상도 저장할 수 있습니다.

## 설치하기

브라우저는 [Google Chrome](https://www.google.com/chrome/) 안정 버전이나 Windows용 [Aside](https://aside.com)를 사용하세요. [Python 3.11 이상](https://www.python.org/downloads/)과 [Node.js 22 이상](https://nodejs.org/)도 필요합니다.

### 1. 다운로드 도우미 설치

[프로젝트 ZIP](https://github.com/ryu982/youtube-downloader-chrome/archive/refs/heads/main.zip)을 내려받아 계속 사용할 위치에 압축을 풉니다. **`extension` 폴더가 보이는 위치**에서 운영체제에 맞는 설치 파일을 실행하세요.

| 운영체제 | 설치 방법 |
| --- | --- |
| **Windows** | `win` 폴더에서 `install.cmd`를 두 번 클릭합니다. |
| **macOS** | 터미널에서 `sh mac/install.sh`를 실행합니다. |
| **Linux** | 터미널에서 `sh linux/install.sh`를 실행합니다. |

설치 파일은 운영체제별 폴더의 `.runtime`에 yt-dlp와 FFmpeg를 설치하고 현재 사용자의 Chrome에 도우미를 등록합니다. Windows에서는 Aside도 같은 등록 정보를 사용하므로 한 번만 설치하면 됩니다. macOS와 Linux에서는 Chrome만 지원하며, 터미널에서 `python3`와 `node`를 실행할 수 있어야 합니다.

### 2. 브라우저에 확장 추가

1. Chrome 또는 Aside 주소창에 `chrome://extensions`를 입력합니다.
2. 오른쪽 위 **개발자 모드**를 켜고 **압축해제된 확장 프로그램을 로드합니다**를 선택합니다.
3. 압축을 푼 프로젝트 안의 **`extension`** 폴더를 선택합니다.

> 설치 후에도 프로젝트 폴더를 그대로 두세요. 폴더를 옮겼다면 새 위치에서 도우미 설치와 확장 추가를 다시 진행하세요.

## 영상 저장하기

1. 로그인 없이 재생할 수 있는 영상이나 동영상 게시물을 엽니다. Threads와 X는 피드에서 게시물을 눌러 개별 페이지로 들어가세요.
2. 브라우저 도구 모음에서 **확장 프로그램 → 영상 저장**을 선택합니다.
3. 제목과 저장 위치를 확인한 뒤 **영상 다운로드 ↓**를 누릅니다.

한 번에 한 편씩 저장합니다. 팝업을 다시 열면 진행 상태와 완료된 파일의 경로를 확인할 수 있습니다.

<details>
<summary><strong>파일 이름과 영상 형식</strong></summary>

파일 이름은 `제목 [영상 ID].확장자`입니다. 같은 이름으로 저장이 끝난 파일은 그대로 유지합니다.

MP4 영상과 M4A 오디오를 우선 선택해 하나로 합칩니다. 원본에서 제공하는 형식에 따라 최종 파일의 확장자가 달라질 수 있습니다.

</details>

## 문제 해결

| 증상 | 해결 방법 |
| --- | --- |
| 도우미에 연결할 수 없어요 | 운영체제에 맞는 설치 파일을 다시 실행해 도우미를 등록하세요. |
| Threads 게시물에서 동영상을 찾지 못해요 | 로그인하지 않은 창에서도 영상이 보이는지 확인하세요. 로그인해야 볼 수 있는 게시물은 저장할 수 없습니다. |
| 이전에 되던 사이트에서 다운로드가 멈춰요 | 설치 파일을 다시 실행해 다운로드 엔진을 업데이트하세요. Windows에서 확장도 업데이트했다면 `chrome://extensions`에서 **영상 저장**을 새로고침하세요. |
| 실시간 방송을 저장할 수 없어요 | 방송이 끝나고 다시보기가 공개된 뒤 시도하세요. |
| Debian 또는 Ubuntu에서 가상환경 생성에 실패해요 | 설치한 Python 버전에 맞는 `python3-venv` 패키지를 설치하세요. |

<details>
<summary><strong>확장 프로그램과 도우미의 작동 방식</strong></summary>

Chrome 확장이 [Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)으로 현재 영상 또는 게시물 주소를 컴퓨터의 도우미에 전달합니다. 도우미가 [yt-dlp](https://github.com/yt-dlp/yt-dlp)로 영상을 내려받고 필요할 때 FFmpeg로 영상과 음성을 합칩니다.

</details>
