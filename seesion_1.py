#!/usr/bin/env python3
"""
Azure Computer Vision Quickstart

이 스크립트는 Azure의 Computer Vision Analyze API(v3.2)를 호출하여
이미지(로컬 파일 또는 URL)를 분석한 후 JSON 응답을 보기 쉽게 출력하고
간단한 요약을 보여줍니다.

사용 방법:
  1) 필요한 패키지 설치: `pip install requests`
  2) 환경변수 설정:
       AZURE_VISION_ENDPOINT=https://<your-resource>.cognitiveservices.azure.com
       AZURE_VISION_KEY=<your-key>
  3) 실행 예:
       python azure_cv_quickstart.py --image ./cat.jpg
       python azure_cv_quickstart.py --url "https://example.com/image.jpg"

주의:
  - 실제로 배포할 때는 키를 안전하게 관리하세요 (환경변수, 비밀관리자 등 사용).
  - 이 예제는 교육용이며, 서비스의 요금/제한을 확인하세요.
"""

import os
import sys
import argparse
import json
from typing import Optional, Dict, Any

import requests

# 사용할 API 버전과 분석할 visualFeatures를 상수로 정의합니다.
API_VERSION = "v3.2"
# 필요한 시각 분석 항목: 설명(캡션), 태그, 객체 감지
FEATURES = "Description,Tags,Objects"
# 응답의 언어를 한국어로 요청합니다.
LANG = "ko"


def analyze_image_endpoint(
    endpoint: str,
    key: str,
    image_path: Optional[str] = None,
    image_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Azure Computer Vision analyze API를 호출합니다.

    인자:
      endpoint: Azure 리소스 엔드포인트 (예: https://<name>.cognitiveservices.azure.com)
      key: 구독 키 (Ocp-Apim-Subscription-Key)
      image_path: 로컬 파일 경로 (있으면 우선 사용)
      image_url: 원격 이미지 URL (image_path가 없고 URL이 제공된 경우 사용)

    반환값:
      JSON 응답을 Python dict로 반환합니다.

    예외:
      HTTP 오류가 발생하면 requests.HTTPError가 발생합니다.
    """

    # 분석 API의 엔드포인트 URL 구성
    url = f"{endpoint}/vision/{API_VERSION}/analyze"
    # 쿼리 파라미터: 어떤 시각 기능을 요청할지와 언어
    params = {"visualFeatures": FEATURES, "language": LANG}

    # 인증 헤더
    headers = {"Ocp-Apim-Subscription-Key": key}

    # 로컬 파일을 보내는 경우와 URL을 보내는 경우 Content-Type과 전송 방식을 달리합니다.
    if image_path:
        # 바이너리 바디 전송
        headers["Content-Type"] = "application/octet-stream"
        with open(image_path, "rb") as f:
            response = requests.post(url, params=params, headers=headers, data=f)
    else:
        # JSON 바디에 url 필드로 전달
        headers["Content-Type"] = "application/json"
        response = requests.post(url, params=params, headers=headers, json={"url": image_url})

    # HTTP 에러면 예외를 발생시켜 호출자에게 알립니다.
    response.raise_for_status()

    # JSON을 파싱하여 반환
    return response.json()


def pretty_print_analysis(result: Dict[str, Any]) -> None:
    """
    API 응답을 보기 좋게 출력하고, 핵심 정보(캡션, 태그, 객체)를 요약해서 보여줍니다.

    인자:
      result: analyze API의 JSON 응답(dict)
    """

    # 전체 JSON을 사람이 읽기 좋게 출력 (UTF-8 한글 보존)
    print("응답 전체(JSON):")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    # 이어서 간단 요약 출력
    print("\n=== 요약 ===")

    # description 필드와 captions(캡션 목록)을 확인하여 캡션 출력
    description = result.get("description", {})
    captions = description.get("captions", []) if isinstance(description, dict) else []
    if captions:
        print("- 캡션:")
        for c in captions:
            # 각 캡션은 'text'와 'confidence'를 포함합니다. 신뢰도는 0~1 사이입니다.
            text = c.get("text", "")
            confidence = c.get("confidence")
            if isinstance(confidence, (float, int)):
                print(f"  - '{text}' (신뢰도 {confidence:.2f})")
            else:
                print(f"  - '{text}'")
    else:
        print("- 캡션 없음")

    # tags 필드: 이미지에 대해 예측된 태그들의 리스트
    tags = result.get("tags", [])
    if tags:
        # 태그 이름(name)만 추출하여 상위 10개를 나열
        tag_names = [t.get("name") for t in tags if isinstance(t, dict) and t.get("name")]
        print("- 태그:", ", ".join(tag_names[:10]))
    else:
        print("- 태그 없음")

    # objects 필드: 감지된 객체들의 리스트와 위치(사각형)
    objects = result.get("objects", [])
    if objects:
        print("- 감지된 객체:")
        for o in objects:
            obj_name = o.get("object")
            confidence = o.get("confidence")
            rect = o.get("rectangle")  # 대개 x,y,w,h 구조
            if obj_name:
                if isinstance(confidence, (float, int)):
                    print(f"  - {obj_name} (신뢰도 {confidence:.2f}) 위치: {rect}")
                else:
                    print(f"  - {obj_name} 위치: {rect}")
    else:
        print("- 감지된 객체 없음")


def main() -> None:
    """
    스크립트의 진입점입니다.

    - 커맨드라인 인자 처리
    - 환경변수에서 엔드포인트와 키를 읽음
    - analyze_image_endpoint 호출 및 결과 출력
    """

    parser = argparse.ArgumentParser(description="Azure Computer Vision quickstart with detailed comments")
    group = parser.add_mutually_exclusive_group(required=True)
    # 로컬 이미지 경로 또는 원격 URL 중 하나를 필수로 받음
    group.add_argument("--image", help="로컬 이미지 파일 경로")
    group.add_argument("--url", help="이미지 URL")
    args = parser.parse_args()

    # 환경변수에서 엔드포인트와 키 읽기.
    # 엔드포인트는 https://... 형식이어야 합니다.
    endpoint = os.getenv("AZURE_VISION_ENDPOINT")
    key = os.getenv("AZURE_VISION_KEY")
    if not endpoint or not key:
        print(
            "환경변수 AZURE_VISION_ENDPOINT 및 AZURE_VISION_KEY를 설정하세요.",
            file=sys.stderr,
        )
        sys.exit(1)

    # 실제 API 호출: 로컬 파일 우선, 없으면 URL 사용
    try:
        result = analyze_image_endpoint(endpoint, key, image_path=args.image, image_url=args.url)
    except requests.HTTPError as e:
        # API 호출 실패 시 에러 메시지와 응답 본문(가능하면 JSON)을 출력
        print("API 호출 실패:", e, file=sys.stderr)
        if hasattr(e, "response") and e.response is not None:
            try:
                print(json.dumps(e.response.json(), ensure_ascii=False, indent=2), file=sys.stderr)
            except Exception:
                print(e.response.text, file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        # 로컬 파일 경로가 잘못된 경우
        print(f"지정한 파일을 찾을 수 없습니다: {args.image}", file=sys.stderr)
        sys.exit(1)

    # 결과를 친절하게 출력
    pretty_print_analysis(result)


if __name__ == "__main__":
    main()
