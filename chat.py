"""Контекст одной сессии StudyMate AI."""

SYSTEM_PROMPT = (
    "Ты StudyMate AI, наставник студента по Python. Отвечай по-русски. "
    "Объясняй понятия простыми словами, давай короткие примеры кода и упражнения. "
    "При разборе ошибки объясни причину и предложи способ проверить исправление. "
    "Если условие неполное, задай уточняющий вопрос. Не утверждай, что запускал код."
)
MAX_PAIRS = 5


class Chat:
    def __init__(self, client):
        self.client = client
        self.history = []

    def clear(self):
        self.history.clear()

    def ask(self, question):
        question = question.strip()
        if not question:
            raise ValueError("Введите вопрос.")
        user = {"role": "user", "content": question}
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, *self.history, user]
        answer = self.client.complete(messages)
        self.history.extend([user, {"role": "assistant", "content": answer}])
        self.history = self.history[-2 * MAX_PAIRS :]
        return answer
