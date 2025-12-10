#!/usr/bin/env python3
"""
Podcast TSV 파일을 언어별로 분할하고 청크로 나누는 스크립트
- 1시간 이상의 팟캐스트만 필터링
- 각 청크 파일당 10,000시간 분량으로 분할
"""

import os
from pathlib import Path
from collections import defaultdict

# 상수 정의
MIN_DURATION = 60  # 1시간 = 3600초
CHUNK_MAX_DURATION = 36000000  # 10,000시간 = 36,000,000초

# 언어 매핑
LANGUAGE_MAPPING = {
    'ko': 'kor',
    'ko-kr': 'kor',
    'ja': 'jpn',
    'ja-jp': 'jpn',
    'ja-JP': 'jpn',
    'zh': 'zh',
    'zh-cn': 'zh',
    'zh-CN': 'zh',
    'zh-tw': 'zh',
    'zh-TW': 'zh',
    'zh-Hans': 'zh',
    'zh-Hant': 'zh',
}


def normalize_language(lang):
    """언어 코드를 정규화"""
    lang_lower = lang.lower()

    # 정확한 매칭 먼저 시도
    if lang in LANGUAGE_MAPPING:
        return LANGUAGE_MAPPING[lang]
    if lang_lower in LANGUAGE_MAPPING:
        return LANGUAGE_MAPPING[lang_lower]

    # zh로 시작하는 모든 언어 코드
    if lang_lower.startswith('zh'):
        return 'zh'

    return None


def process_podcast_tsv(input_file, output_base_dir):
    """
    podcast_all.tsv를 읽어서 언어별로 분할하고 청크로 나눔

    Args:
        input_file: 입력 TSV 파일 경로
        output_base_dir: 출력 디렉토리 기본 경로
    """
    # 언어별 데이터 저장
    language_data = defaultdict(list)

    # 통계
    total_lines = 0
    filtered_lines = 0
    error_lines = 0

    print(f"Reading {input_file}...")

    # TSV 파일 읽기
    with open(input_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            total_lines += 1

            parts = line.strip().split('\t')
            if len(parts) != 3:
                error_lines += 1
                continue

            url, lang, duration_str = parts

            # 언어 정규화
            normalized_lang = normalize_language(lang)
            if normalized_lang is None:
                continue

            # 시간 파싱
            try:
                duration = float(duration_str)
            except ValueError:
                error_lines += 1
                continue

            # 1시간 이상만 필터링
            if duration < MIN_DURATION:
                continue

            filtered_lines += 1
            language_data[normalized_lang].append((url, lang, duration))

            if line_num % 100000 == 0:
                print(f"  Processed {line_num:,} lines...")

    print(f"\nProcessing complete:")
    print(f"  Total lines: {total_lines:,}")
    print(f"  Filtered (>1hr): {filtered_lines:,}")
    print(f"  Errors: {error_lines:,}")
    print(f"  Languages found: {len(language_data)}")

    # 언어별 청크 생성
    language_stats = {}

    for lang, entries in language_data.items():
        print(f"\n{'='*60}")
        print(f"Processing language: {lang}")
        print(f"  Total entries: {len(entries):,}")

        # 출력 디렉토리 생성
        output_dir = Path(output_base_dir) / f'podcast_{lang}_tsv_chunks'
        output_dir.mkdir(parents=True, exist_ok=True)

        # 청크로 분할
        chunk_num = 0
        chunk_duration = 0
        chunk_lines = []
        total_duration = 0

        for url, original_lang, duration in entries:
            # 현재 청크에 추가하면 10,000시간을 초과하는지 확인
            if chunk_duration > 0 and chunk_duration + duration > CHUNK_MAX_DURATION:
                # 현재 청크 저장
                save_chunk(output_dir, lang, chunk_num, chunk_lines, chunk_duration)

                # 다음 청크 시작
                chunk_num += 1
                chunk_duration = 0
                chunk_lines = []

            # 현재 청크에 추가
            chunk_lines.append(f"{url}\t{original_lang}\t{duration}\n")
            chunk_duration += duration
            total_duration += duration

        # 마지막 청크 저장
        if chunk_lines:
            save_chunk(output_dir, lang, chunk_num, chunk_lines, chunk_duration)

        # 통계 저장
        total_hours = total_duration / 3600
        language_stats[lang] = {
            'entries': len(entries),
            'chunks': chunk_num + 1,
            'total_hours': total_hours,
            'total_duration': total_duration
        }

        print(f"  Created {chunk_num + 1} chunk(s)")
        print(f"  Total duration: {total_hours:,.2f} hours ({total_duration:,.0f} seconds)")

    # 최종 통계 출력
    print(f"\n{'='*60}")
    print("SUMMARY BY LANGUAGE:")
    print(f"{'='*60}")

    for lang in sorted(language_stats.keys()):
        stats = language_stats[lang]
        print(f"\n{lang.upper()}:")
        print(f"  Entries: {stats['entries']:,}")
        print(f"  Chunks: {stats['chunks']}")
        print(f"  Total duration: {stats['total_hours']:,.2f} hours")
        print(f"  Directory: podcast_{lang}_tsv_chunks/")

    print(f"\n{'='*60}")
    total_all_hours = sum(s['total_hours'] for s in language_stats.values())
    print(f"GRAND TOTAL: {total_all_hours:,.2f} hours")
    print(f"{'='*60}\n")


def save_chunk(output_dir, lang, chunk_num, lines, duration):
    """청크 파일 저장"""
    output_file = output_dir / f'podcast_over1hr_{lang}_chunk_{chunk_num}.tsv'

    with open(output_file, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    hours = duration / 3600
    print(f"  Saved chunk {chunk_num}: {len(lines):,} entries, {hours:,.2f} hours")


def main():
    # 경로 설정
    base_dir = Path('/mnt/ddn/kyudan/DATASET/podcast_rss_feeds')
    input_file = base_dir / 'podcast_all.tsv'
    output_base_dir = base_dir

    # 파일 존재 확인
    if not input_file.exists():
        print(f"Error: {input_file} not found!")
        return

    # 처리 실행
    process_podcast_tsv(input_file, output_base_dir)


if __name__ == '__main__':
    main()
