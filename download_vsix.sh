#!/bin/bash

# 설치된 확장 프로그램 목록 가져오기
extensions=$(code --list-extensions)

echo "Downloading extensions..."

for ext in $extensions; do
    # Publisher와 Name 분리
    publisher=$(echo $ext | cut -d. -f1)
    name=$(echo $ext | cut -d. -f2)

    echo -n "Processing: $ext ... "

    # 1. 최신 버전 조회 (Marketplace API)
    # jq가 설치되어 있지 않아도 동작하도록 grep/sed로 파싱합니다.
    json_data='{"filters":[{"criteria":[{"filterType":7,"value":"'$ext'"}]}],"flags":914}'
    
    version=$(curl -s -X POST -H "Content-Type: application/json" \
        -d "$json_data" \
        "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery" \
        | grep -o '"version":"[^"]*"' | head -n 1 | cut -d'"' -f4)

    if [ -z "$version" ]; then
        echo "[Error] Could not find version."
        continue
    fi

    # 2. 다운로드 URL 생성 및 다운로드
    url="https://marketplace.visualstudio.com/_apis/public/gallery/publishers/$publisher/vsextensions/$name/$version/vspackage"
    filename="$publisher.$name-$version.vsix"

    curl -s -L -o "$filename" "$url"
    
    if [ $? -eq 0 ]; then
        echo "[OK] -> $filename"
    else
        echo "[Failed]"
    fi
done

echo "All done."

