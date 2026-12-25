"""글 본문 글자 수를 센다. 사용법: python3 scripts/count-body.py <글.md>

제외: frontmatter, 코드 블록, 표, 제목 줄, 그림 쇼트코드와 자리 표시, '## 참고 자료' 이후.
분량 기준(STYLE.md 4절)은 공백 포함 2,500~3,500자, 내용에 따라 ±300자 허용.
"""
import re
import sys

text = open(sys.argv[1], encoding="utf-8").read()
text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)
text = text.split("## 참고 자료")[0]
text = re.sub(r"```.*?```", "", text, flags=re.S)
text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
lines = [
    line for line in text.split("\n")
    if line.strip() and not line.startswith(("|", "#")) and not line.lstrip().startswith("{{<")
]
body = "".join(lines)
no_space = re.sub(r"\s", "", body)
print(f"본문 {len(body)}자 (공백 제외 {len(no_space)}자)")
