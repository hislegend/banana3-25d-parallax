# banana3-25d-parallax (클로드 코드·코덱스용 판)

[简体中文](README.md) | [English](README_en.md) | **한국어**

> 원작: [@maobao_ai](https://x.com/maobao_ai) 의 [maobao-ai/banana3-25d-parallax](https://github.com/maobao-ai/banana3-25d-parallax) (MIT)
> 이 포크는 Antigravity 없이도 돌아가게 구글 API로 층을 나누는 스크립트 하나를 더했습니다. 영상으로 합치는 코드는 원작 그대로입니다.

그림 한 장을 나노 바나나 3로 투명한 층 여러 장으로 나누고, 그 층을 겹쳐 카메라만 움직여 60fps 2.5D 시차 영상을 만듭니다. 매 장면을 새로 그리지 않고 원본 그림을 그대로 움직이므로 얼굴과 그림체가 바뀌지 않습니다.

![판타지 예시: 5층 분리와 다시 겹친 모습](assets/example_fantasy_layers.png)

예시 영상: [assets/example_fantasy_parallax.mp4](assets/example_fantasy_parallax.mp4) (8초 · 5층 · 요정빛 효과)

## 이 포크에서 더한 것

- `scripts/split_layers_api.py`: `prompts.json` 을 읽어 `gemini-nano-banana-3` 를 직접 부르고 `layers/L1.png ~ LN.png` 를 씁니다. 한 번에 3장까지만 부르고, API가 돌려준 크기가 원본과 다르면 원본 크기로 맞춥니다.
- `SKILL.md` 에 «Step 3 (alternative)» 를 넣었습니다. 클로드 코드·코덱스 같은 에이전트는 이 단계를 따르면 됩니다.

## 준비

```bash
pip install -r requirements.txt   # pillow, numpy, opencv-python
# ffmpeg 가 PATH 에 있어야 합니다
export GEMINI_API_KEY=...         # 본인 구글 AI Studio 키
```

## 클로드 코드에 설치

```bash
git clone https://github.com/hislegend/banana3-25d-parallax.git ~/.claude/skills/banana3-25d-parallax
```

그다음 그림을 주고 «이 그림을 2.5D 영상으로 만들어 줘» 라고 하면 됩니다.

## 손으로 돌리기

```bash
python scripts/init_task.py --image my.png --base-dir ./25d-tasks        # task_dir·aspect_ratio 출력
# task_dir/prompts.json 에 층별 지시문 작성 (첫 층 = 불투명 배경)
python scripts/split_layers_api.py --task-dir <task_dir> --aspect-ratio 9:16
python scripts/verify_layers.py --task-dir <task_dir>
# task_dir/scene_config.json 작성 (SKILL.md Step 5 참고)
python scripts/render_25d_parallax.py --config <task_dir>/scene_config.json
```

## 알아 둘 점

- 사람이 걷거나 입을 움직이지는 않습니다. 카메라와 가벼운 흔들림만 있습니다.
- 사람을 지운 자리는 AI가 새로 채웁니다. 그래서 뒷배경 일부가 원본과 조금 달라질 수 있습니다.
- 카메라를 세게 움직이면 화면 가장자리의 앞쪽 층이 밖으로 밀려납니다. 앞쪽에 중요한 것이 있으면 `low`·`medium` 을 쓰세요.

## 라이선스

MIT. 원작 저작권 표시(© 2026 @maobao_ai)를 그대로 둡니다. [LICENSE](LICENSE)
