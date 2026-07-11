from collections import defaultdict, deque


conversation_memory = defaultdict(
    lambda: deque(maxlen=10)
)

def add_message(user_id,role,content):
    conversation_memory[user_id].append(
        {
            "role": role,
            "content": content
        }
    )

def get_conversation(user_id):
    return list(conversation_memory[user_id])