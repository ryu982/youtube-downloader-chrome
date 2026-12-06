# 영상 저장

Windows·macOS·Linux용 Chrome 확장입니다. YouTube 영상이나 Shorts, Threads 또는 X(트위터)의 동영상 게시물을 열고 **영상 다운로드**를 누르면 PC의 다운로드 폴더 아래의 `YouTube`, `Threads`, `X`에 각각 저장됩니다. 팝업을 닫아도 Chrome이 열려 있으면 다운로드가 계속됩니다. 다시 열면 진행 상태와 저장된 파일 경로를 확인할 수 있습니다.

## 처음 설치할 때

1. PC에 Python 3.11 이상과 Node.js 22 이상이 설치되어 있어야 합니다. [Python](https://www.python.org/downloads/) · [Node.js](https://nodejs.org/)
2. 설치 스크립트를 실행합니다. 전용 Python 환경에 yt-dlp와 FFmpeg를 설치한 뒤 현재 사용자의 Chrome에 도우미를 등록합니다.
   - **Windows**: 이 폴더의 `install.cmd`를 실행합니다.
   - **macOS·Linux**: 터미널을 열고 `sh `(뒤에 공백 한 칸)를 입력한 다음, 이 폴더의 `install.sh` 파일을 터미널 창에 끌어다 놓고 Enter를 누릅니다. `Ready.`가 표시되면 완료입니다.
3. Chrome 주소창에 `chrome://extensions`를 입력하고 **개발자 모드 → 압축해제된 확장 프로그램을 로드합니다**를 선택합니다. 이 프로젝트 안의 **extension** 폴더를 지정합니다.
4. 영상 또는 동영상 게시물을 열고 Chrome 도구 모음의 **확장 프로그램 → 영상 저장 → 영상 다운로드**를 누릅니다. 이미 설치했다면 `chrome://extensions`에서 이 확장 프로그램을 새로고침합니다.

## 저장 방식

- 한 번에 영상 한 편을 저장합니다. Threads·X 게시물에 영상이 여러 개 있으면 첫 번째 영상을 저장하고, X에서 개별 영상 주소(`/video/2` 등)를 열면 해당 영상을 저장합니다.
- MP4 영상과 M4A 오디오가 있으면 우선 선택해 병합합니다. 제공 형식에 따라 다른 컨테이너로 저장될 수 있습니다.
- 파일명은 `제목 [영상 ID].확장자`입니다. 같은 이름의 완성 파일은 유지합니다.
- 로그인 없이 재생 가능한 영상과 게시된 다시보기를 대상으로 합니다. 진행 중인 방송은 종료 후 다시보기가 준비되면 저장할 수 있습니다.
- macOS에서 다운로드 폴더 접근 허용을 묻는 창이 뜨면 **허용**을 선택합니다. Linux는 Google Chrome 공식 패키지(.deb·.rpm) 기준이며, 다운로드 폴더는 데스크톱 설정(XDG)을 따릅니다.
- 연결 실패가 표시되거나 사이트 변경으로 다운로드가 중단되면 설치 스크립트(`install.cmd` 또는 `install.sh`)를 다시 실행해 도우미를 등록하고 다운로드 엔진을 업데이트할 수 있습니다. 프로젝트 위치를 옮기면 새 위치에서 설치와 확장 로드를 다시 진행합니다.

도우미는 Chrome의 Native Messaging으로 현재 영상 또는 게시물 주소를 받아 yt-dlp로 파일을 PC에 저장합니다. [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) · [yt-dlp](https://github.com/yt-dlp/yt-dlp)
