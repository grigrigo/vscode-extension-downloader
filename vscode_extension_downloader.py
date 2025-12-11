import os
import json
import urllib.request
import urllib.error
import subprocess
from pathlib import Path

def get_vscode_extensions_dir():
    """macOS의 기본 VS Code 확장 프로그램 디렉토리를 반환합니다."""
    return Path.home() / ".vscode" / "extensions"

def get_installed_extensions_via_cli():
    """
    'code' CLI를 사용하여 설치된 확장 프로그램과 버전을 나열합니다.
    반환값: 딕셔너리 리스트 [{'publisher': '...', 'name': '...', 'version': '...'}]
    """
    try:
        # code 명령어 실행 시도.
        # 참고: 'code'가 PATH에 있어야 합니다. macOS에서는 Command Palette를 통해 설치하면 보통 PATH에 추가됩니다.
        result = subprocess.run(
            ["code", "--list-extensions", "--show-versions"], 
            capture_output=True, 
            text=True, 
            check=True
        )
        extensions = []
        for line in result.stdout.splitlines():
            if "@" in line:
                id_part, version = line.split("@")
                if "." in id_part:
                    publisher, name = id_part.split(".", 1)
                    extensions.append({
                        "publisher": publisher,
                        "name": name,
                        "version": version
                    })
        return extensions
    except FileNotFoundError:
        print("오류: 'code' 명령어를 찾을 수 없습니다. VS Code CLI가 PATH에 있는지 확인해주세요.")
        return None
    except subprocess.CalledProcessError as e:
        print(f"'code' 명령어 실행 중 오류 발생: {e}")
        return None

def parse_extension_info(extension_dir):
    """package.json을 파싱하여 확장 프로그램 세부 정보를 가져옵니다."""
    package_json_path = extension_dir / "package.json"
    if not package_json_path.exists():
        return None

    try:
        with open(package_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {
                "publisher": data.get("publisher"),
                "name": data.get("name"),
                "version": data.get("version"),
                "displayName": data.get("displayName", data.get("name"))
            }
    except Exception as e:
        print(f"{package_json_path} 파싱 중 오류 발생: {e}")
        return None

def filter_obsolete_extensions(extensions_dir, extensions_list):
    """
    .obsolete 파일에 나열된 확장 프로그램을 필터링합니다.
    이 함수는 폴백(fallback) 방식에 사용됩니다.
    """
    obsolete_path = extensions_dir / ".obsolete"
    if not obsolete_path.exists():
        return extensions_list
    
    try:
        with open(obsolete_path, "r", encoding="utf-8") as f:
            obsolete_data = json.load(f)
    except:
        pass
    return extensions_list

def get_latest_version(publisher, name):
    """
    Visual Studio Marketplace API를 통해 최신 버전을 확인합니다.
    """
    url = "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json;api-version=3.0-preview.1"
    }
    payload = {
        "filters": [
            {
                "criteria": [
                    {"filterType": 7, "value": f"{publisher}.{name}"}
                ]
            }
        ],
        "flags": 0x200 # IncludeLatestVersionOnly
    }
    
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                result = json.load(response)
                results = result.get("results", [])
                if results and results[0].get("extensions"):
                    extension = results[0]["extensions"][0]
                    versions = extension.get("versions", [])
                    if versions:
                        return versions[0].get("version")
    except Exception as e:
        print(f"최신 버전 확인 중 오류 발생 ({publisher}.{name}): {e}")
    
    return None

def compare_versions(v1, v2):
    """
    두 버전을 비교합니다. v1이 v2보다 크면 1, 같으면 0, 작으면 -1을 반환합니다.
    """
    def normalize(v):
        return [int(x) for x in v.split(".") if x.isdigit()]
    
    try:
        parts1 = normalize(v1)
        parts2 = normalize(v2)
        
        # 튜플 비교 사용
        if parts1 > parts2: return 1
        if parts1 < parts2: return -1
        return 0
    except:
        return 0

def cleanup_old_versions(publisher, name, target_version, output_dir):
    """
    대상 디렉토리에서 동일한 패키지의 다른 버전 파일을 찾아 삭제합니다.
    """
    # 기본 패턴: publisher.name-*.vsix
    # 주의: glob을 사용할 때 파일명 규칙에 유의해야 합니다.
    # 여기서는 좀 더 안전하게 iterdir로 검사합니다.
    
    prefix = f"{publisher}.{name}-"
    suffix = ".vsix"
    
    target_filename = f"{publisher}.{name}-{target_version}.vsix"

    for file in output_dir.iterdir():
        if file.name.startswith(prefix) and file.name.endswith(suffix):
            if file.name != target_filename:
                try:
                    print(f"구버전 파일 삭제 중: {file.name}")
                    file.unlink()
                except Exception as e:
                    print(f"파일 삭제 실패 ({file.name}): {e}")

def download_vsix(publisher, name, version, output_dir):
    """Visual Studio Marketplace에서 .vsix 파일을 다운로드합니다."""
    # 다운로드 전 구버전 정리
    cleanup_old_versions(publisher, name, version, output_dir)

    # 표준 마켓플레이스 형식을 기반으로 URL 구성
    url = f"https://marketplace.visualstudio.com/_apis/public/gallery/publishers/{publisher}/vsextensions/{name}/{version}/vspackage"
    filename = f"{publisher}.{name}-{version}.vsix"
    output_path = output_dir / filename

    if output_path.exists():
        print(f"이미 다운로드됨, 건너뜀: {filename}")
        return

    print(f"다운로드 중: {filename}...")
    try:
        with urllib.request.urlopen(url) as response:
            if response.status == 200:
                with open(output_path, "wb") as f:
                    f.write(response.read())
                print(f"다운로드 성공: {filename}")
            else:
                print(f"{filename} 다운로드 실패. 상태 코드: {response.status}")
    except urllib.error.HTTPError as e:
        print(f"{filename} 다운로드 중 HTTP 오류 발생: {e.code} {e.reason}")
    except Exception as e:
        print(f"{filename} 다운로드 중 예외 발생: {e}")

def process_extension(publisher, name, installed_version, output_dir, progress_prefix=""):
    """단일 확장 프로그램을 처리하고 버전을 확인하여 다운로드합니다."""
    print(f"{progress_prefix} 확인 중: {publisher}.{name} (설치된 버전: {installed_version})")
    
    latest_version = get_latest_version(publisher, name)
    target_version = installed_version

    if latest_version:
        comparison = compare_versions(latest_version, installed_version)
        if comparison > 0:
            print(f"  -> 최신 버전 발견: {latest_version}")
            target_version = latest_version
        else:
            print(f"  -> 현재 버전이 최신입니다.")
        
        # 최신 버전 정보가 있다는 것은 마켓플레이스에 존재한다는 의미이므로 다운로드 진행
        download_vsix(publisher, name, target_version, output_dir)
    else:
        # 최신 버전을 찾을 수 없는 경우 (마켓플레이스 미등록, 비공개, 내부 확장 등)
        print(f"  -> 마켓플레이스에서 정보를 찾을 수 없습니다. (기본/내부 확장 프로그램일 수 있음). 다운로드를 건너뜁니다.")

def main():
    # 출력 디렉토리 생성
    output_dir = Path("downloaded_extensions")
    output_dir.mkdir(exist_ok=True)
    print(f"확장 프로그램 저장 위치: {output_dir.resolve()}")

    # CLI 방식 먼저 시도
    print("'code' CLI를 통해 확장 프로그램 목록 가져오기 시도 중...")
    extensions = get_installed_extensions_via_cli()

    if extensions is not None:
        total = len(extensions)
        print(f"CLI를 통해 {total}개의 확장 프로그램을 찾았습니다.")
        
        for i, ext in enumerate(extensions, 1):
            percent = int((i / total) * 100)
            prefix = f"[{i}/{total} {percent}%]"
            process_extension(ext["publisher"], ext["name"], ext["version"], output_dir, prefix)
    else:
        print("디렉토리 스캔 방식으로 전환합니다...")
        extensions_dir = get_vscode_extensions_dir()
        if not extensions_dir.exists():
            print(f"VS Code 확장 프로그램 디렉토리를 찾을 수 없습니다: {extensions_dir}")
            return
        
        # .obsolete 파일 확인
        obsolete_keys = set()
        obsolete_path = extensions_dir / ".obsolete"
        if obsolete_path.exists():
            try:
                with open(obsolete_path, "r") as f:
                    obsolete_keys = set(json.load(f).keys())
            except Exception as e:
                print(f"경고: .obsolete 파일을 읽을 수 없습니다: {e}")

        # 디렉토리 모드에서는 미리 리스트를 만들어야 진행률 계산 가능
        valid_items = []
        for item in extensions_dir.iterdir():
            if item.is_dir() and not item.name.startswith(".") and item.name not in obsolete_keys:
                valid_items.append(item)
        
        total = len(valid_items)
        count = 0
        print(f"디렉토리 스캔을 통해 {total}개의 확장 프로그램을 찾았습니다.")

        for i, item in enumerate(valid_items, 1):
            info = parse_extension_info(item)
            if info and info["publisher"] and info["name"] and info["version"]:
                percent = int((i / total) * 100)
                prefix = f"[{i}/{total} {percent}%]"
                
                process_extension(
                    info["publisher"],
                    info["name"],
                    info["version"],
                    output_dir,
                    prefix
                )
                count += 1
        print(f"처리 완료. {count}개의 확장 프로그램 다운로드 시도됨.")

if __name__ == "__main__":
    main()
