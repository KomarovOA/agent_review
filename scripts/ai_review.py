import os
import subprocess
import sys

from openai import OpenAI

ROUTERAI_BASE_URL = "https://routerai.ru/api/v1"
MODEL = os.environ.get("ROUTERAI_MODEL", "claude-haiku-5-5")
MAX_DIFF_CHARS = 150_000

SYSTEM_PROMPT = """Ты опытный ревьюер кода. Тебе дают diff Pull Request.
Смотри в первую очередь на добавленные строки (начинаются с «+»).
Ищи:
- ошибки логики и возможные падения;
- уязвимости (инъекции, утечки секретов, небезопасная работа с данными);
- пропущенные обработки ошибок.
Не придирайся к стилю без реальной причины.
Отвечай по-русски, коротким списком. Для каждой проблемы укажи файл и строку.
Если серьёзных проблем нет, так и напиши."""


def main() -> None:
    diff_path = sys.argv[1]
    with open(diff_path, encoding="utf-8") as f:
        diff = f.read()

    if not diff.strip():
        print("Diff пустой, ревью не нужно.")
        return

    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS] + "\n\n[diff обрезан из-за размера]"

    client = OpenAI(
        api_key=os.environ["ROUTERAI_API_KEY"],
        base_url=ROUTERAI_BASE_URL,
    )
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=2000,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Вот diff:\n\n{diff}"},
        ],
    )
    review_text = response.choices[0].message.content

    body = "## 🤖 AI-ревью\n\n" + review_text
    subprocess.run(
        ["gh", "pr", "comment", os.environ["PR_NUMBER"], "--body", body],
        check=True,
    )


if __name__ == "__main__":
    main()
