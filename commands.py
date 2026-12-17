from datetime import datetime

import tasks
import topic_api
from chat import Chat
from llm_api import ChatClient, ChatError


def show_help():
    """Показывает список доступных команд."""
    print("\nДоступные команды:")
    print("add   - добавить задачу")
    print("list  - показать все задачи")
    print("done  - отметить задачу выполненной")
    print("topic - найти информацию по учебной теме")
    print("chat  - открыть чат с наставником по Python (/clear, /exit)")
    print("help  - показать справку")
    print("exit  - завершить программу")


def handle_add():
    """Запрашивает данные и добавляет новую задачу."""
    name = input("Название задачи: ").strip()
    if not name:
        print("Ошибка: название не может быть пустым.")
        return

    subject = input("Предмет: ").strip()
    if not subject:
        print("Ошибка: предмет не может быть пустым.")
        return

    due_date = input("Срок выполнения (ДД.ММ.ГГГГ): ").strip()
    try:
        datetime.strptime(due_date, "%d.%m.%Y")
    except ValueError:
        print("Ошибка: введите дату в формате ДД.ММ.ГГГГ.")
        return

    task = tasks.add_task(name, subject, due_date)
    print(f"Задача добавлена. Её ID: {task['id']}")


def handle_list():
    """Показывает все задачи и их статусы."""
    all_tasks = tasks.get_tasks()
    if not all_tasks:
        print("Список задач пуст.")
        return

    print("\nВаши задачи:")
    for task in all_tasks:
        status = "Выполнено" if task["completed"] else "В процессе"
        print(
            f"ID: {task['id']} | {task['name']} | "
            f"Предмет: {task['subject']} | "
            f"Срок: {task['due_date']} | Статус: {status}"
        )


def handle_done():
    """Отмечает задачу выполненной по её ID."""
    task_id_text = input("Введите ID задачи: ").strip()
    try:
        task_id = int(task_id_text)
    except ValueError:
        print("Ошибка: ID должен быть целым числом.")
        return

    result = tasks.complete_task(task_id)
    if result is True:
        print("Задача отмечена как выполненная.")
    elif result is False:
        print("Эта задача уже выполнена.")
    else:
        print("Задача с таким ID не найдена.")


def handle_topic(query):
    """Ищет информацию по учебной теме через Wikimedia API."""
    try:
        results = topic_api.search_topic(query)
    except topic_api.TopicAPIError as error:
        print(f"Ошибка поиска темы: {error}")
        return

    if not results:
        print("По вашему запросу ничего не найдено.")
        return

    print(f"\nРезультаты поиска по теме: {query}")

    for number, result in enumerate(results, start=1):
        print(f"\n{number}. {result['title']}")

        if result["description"]:
            print(f"Описание: {result['description']}")

        print(f"Информация: {result['excerpt']}")
        print(f"Источник: {result['url']}")


def handle_chat():
    """Ведёт диалог до выхода в главное меню."""
    try:
        dialog = Chat(ChatClient.from_env())
    except ChatError as error:
        print(f"Чат недоступен. {error}")
        return

    print("Чат по Python. /clear — очистить историю, /exit — вернуться в меню.")
    while True:
        try:
            question = input("Вы: ").strip()
        except EOFError:
            return
        if not question:
            continue
        if question == "/exit":
            return
        if question == "/clear":
            dialog.clear()
            print("История чата очищена.")
        elif question.startswith("/"):
            print("Доступные команды чата: /clear и /exit без аргументов.")
        else:
            try:
                print("StudyMate AI:", dialog.ask(question))
            except ChatError as error:
                print(f"Ошибка чата: {error}")


def process_command(command):
    """Обрабатывает введённую пользователем команду."""
    parts = command.strip().split(maxsplit=1)

    if not parts:
        return True

    command_name = parts[0].lower()
    argument = parts[1].strip() if len(parts) > 1 else ""

    if argument and command_name in {"add", "list", "done", "help", "exit", "chat"}:
        print(f"Команда {command_name} не принимает аргументов.")
        return True

    if command_name == "chat":
        handle_chat()
    elif command_name == "add":
        handle_add()
    elif command_name == "list":
        handle_list()
    elif command_name == "done":
        handle_done()
    elif command_name == "topic":
        if not argument:
            print("Использование: topic <название учебной темы>")
        else:
            handle_topic(argument)
    elif command_name == "help":
        show_help()
    elif command_name == "exit":
        return False
    else:
        print("Неизвестная команда. Введите help для просмотра справки.")

    return True
