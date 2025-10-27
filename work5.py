from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr, field_validator
from functools import wraps
import logging
from time import perf_counter

# ----------------- Настройка логгера -----------------
logger = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('[%(asctime)s] %(levelname)s: %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# ----------------- Декоратор логирования -----------------
def safe_repr(arg):
    try:
        if hasattr(arg, "model_dump"):  # Pydantic v2
            return arg.model_dump()
        if hasattr(arg, "dict"):  # Pydantic v1
            return arg.dict()
        return repr(arg)
    except Exception:
        return "<unserializable>"

def log_operation(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = perf_counter()
        func_name = func.__name__
        safe_args = [safe_repr(a) for a in args]
        safe_kwargs = {k: safe_repr(v) for k, v in kwargs.items()}
        logger.info("Calling %s; args=%s; kwargs=%s", func_name, safe_args, safe_kwargs)
        try:
            result = func(*args, **kwargs)
            duration = perf_counter() - start
            logger.info("Completed %s in %.4f sec; result=%s", func_name, duration, safe_repr(result))
            return result
        except Exception as e:
            duration = perf_counter() - start
            logger.exception("Error in %s after %.4f sec: %s", func_name, duration, str(e))
            raise
    return wrapper


class BookNotAvailable(Exception):
    pass


class Book(BaseModel):

    title: str
    author: str
    year: int
    available: bool = True
    categories: List[str] = Field(default_factory=list)

    @field_validator("categories", mode="after")
    def check_categories(cls, v: List[str]) -> List[str]:
        cleaned = []
        for categori in v:
            categori = categori.strip().title()
            if not categori:
                raise ValueError("Категория не может быть пустой строкой")
            cleaned.append(categori)
        return cleaned

class User(BaseModel):

    name: str
    email: EmailStr
    membership_id: str

@log_operation
def add_book(books: List[Book], book: Book) -> None:
    books.append(book)

@log_operation
def find_book(books: List[Book], title: str) -> Optional[Book]:

    for book in books:
        if book.title == title:
            return book
    return None

@log_operation
def is_book_borrow(books: List[Book], title:str, user: User) -> bool:

    find = find_book(books, title)
    if find and find.available:
        print(f"Можно взять книгу {find.title}, ее взял: {user.name}")
        find.available = False
        return True
    raise BookNotAvailable(f"Книга {find.title}, недоступна для выдачи")

@log_operation
def return_book(books: List[Book], title: str) -> Optional[Book]:

    find = find_book(books, title)
    if find:
        print(f"Книгу: {find.title} вернули.")
        find.available = True
        return True
    return False


class Library(BaseModel):
    books: List[Book] = Field(default_factory=list)
    users: List[User] = Field(default_factory=list)

    def total_book(self) -> int:
        return len(self.books)


def log_operation(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

if __name__ == "__main__":
    # Создаём пустую библиотеку
    library = Library()

    # Создаём книги
    b1 = Book(title="Python 101", author="Ivanov", year=2024, available=True, categories=["programming", "python"])
    b2 = Book(title="War and Peace", author="Tolstoy", year=1869, available=True, categories=["classic", "novel"])

    # Добавляем книги в библиотеку
    add_book(library.books, b1)
    add_book(library.books, b2)

    # Проверяем total_book
    print("Всего книг в библиотеке:", library.total_book())  # должно быть 2

    # Создаём пользователя
    user = User(name="Alice", email="alice@example.com", membership_id="A001")
    library.users.append(user)

    # Ищем книгу
    found = find_book(library.books, "Python 101")
    print("Найдена книга:", found)

    # Берём книгу
    try:
        is_book_borrow(library.books, "Python 101", user)
    except BookNotAvailable as e:
        print("Ошибка:", e)

    # Пытаемся взять ту же книгу ещё раз
    try:
        is_book_borrow(library.books, "Python 101", user)
    except BookNotAvailable as e:
        print("Ошибка при повторной выдаче:", e)

    # Возврат книги
    return_book(library.books, "Python 101")

    # Проверяем снова выдачу после возврата
    try:
        is_book_borrow(library.books, "Python 101", user)
    except BookNotAvailable as e:
        print("Ошибка:", e)