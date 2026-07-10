from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:1234/v1",
    api_key="lm-studio"
)

with open("personality.txt", "r", encoding="utf-8") as f:
    personality = f.read()


def ask_ai(message):

    response = client.chat.completions.create(
        model="google/gemma-4-e4b",   
        messages=[
            {
                "role": "system",
                "content": personality
            },
            {
                "role": "user",
                "content": message
            }
        ]
    )

    print(response)

    return response.choices[0].message.content