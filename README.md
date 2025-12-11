# VS Code 확장 프로그램 다운로더 (Extension Downloader)

이 프로젝트는 현재 VS Code에 설치된 확장 프로그램들을 감지하여, 최신 버전의 `.vsix` 파일로 다운로드하고 백업하는 Python 스크립트입니다.

## 주요 기능

1.  **정확한 목록 감지**: `code` CLI 명령어를 사용하여 현재 설치된 확장 프로그램 목록을 정확하게 가져옵니다.
2.  **최신 버전 자동 확인**:
    - 설치된 확장 프로그램이 구버전이더라도, Visual Studio Marketplace API를 조회하여 **최신 버전**을 찾아 다운로드합니다.
3.  **스마트 필터링**:
    - 마켓플레이스에 등록되지 않은 **내부용/기본/비공개 확장 프로그램** (예: Cursor 내장 확장 등)은 자동으로 다운로드 대상에서 제외합니다.
4.  **자동 정리 (Cleanup)**:
    - 다운로드 폴더에 구버전 파일이 존재할 경우 자동으로 삭제하고, 항상 **최신 버전 파일 1개만 유지**합니다.
5.  **한글 로그**: 모든 진행 과정과 오류 메시지가 한글로 출력되어 상태를 쉽게 확인할 수 있습니다.

## 사용 방법

### 1. 사전 요구 사항
- Python 3.x 가 설치되어 있어야 합니다.
- VS Code의 `code` 명령어가 터미널 환경 변수(PATH)에 등록되어 있어야 합니다. (Command Palette -> `Shell Command: Install 'code' command in PATH` 실행)

### 2. 실행
터미널에서 아래 명령어를 실행합니다.

```bash
python3 vscode_extension_downloader.py
```

### 3. 결과 확인
스크립트가 실행되면 `downloaded_extensions` 폴더가 생성되고, 그 안에 `.vsix` 파일들이 저장됩니다.

```
downloaded_extensions/
├── ecmel.vscode-html-css-2.0.13.vsix
├── google.gemini-cli-vscode-ide-companion-0.19.1.vsix
├── ...
```
