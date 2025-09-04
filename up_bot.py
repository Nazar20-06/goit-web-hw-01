import pickle
from datetime import datetime, date, timedelta
from collections import UserDict
from abc import ABC, abstractmethod
from typing import Iterable, Optional

PICKLE_FILE = "addressbook.pkl"


def save_data(book: "AddressBook", filename: str = PICKLE_FILE) -> None:
    with open(filename, "wb") as f:
        pickle.dump(book, f, protocol=pickle.HIGHEST_PROTOCOL)

def load_data(filename: str = PICKLE_FILE) -> "AddressBook":
    try:
        with open(filename, "rb") as f:
            data = pickle.load(f)
            return data if isinstance(data, AddressBook) else AddressBook()
    except (FileNotFoundError, EOFError):
        return AddressBook()


class Field:
    def __init__(self, value):
        self.value = value

class Name(Field):
    pass  

class Phone(Field):
    def __init__(self, value):
        if not isinstance(value, str):
            raise TypeError("Телефон повинен бути рядком з 10 цифр.")
        if not value.isdigit() or len(value) != 10:
            raise ValueError("Номер телефону має складатися з 10 цифр.")
        super().__init__(value)

class Birthday(Field):
    def __init__(self, value: str):
        self.validate(value)
        super().__init__(value)

    @staticmethod
    def validate(value: str):
        if not isinstance(value, str):
            raise TypeError("Дата народження повинна бути у форматі DD.MM.YYYY.")
        try:
            parsed_date = datetime.strptime(value, "%d.%m.%Y").date()
        except ValueError:
            raise ValueError("Невірний формат дати. Використовуйте DD.MM.YYYY.")
        if parsed_date > date.today():
            raise ValueError("Дата народження не може бути в майбутньому.")

    @staticmethod
    def to_date(value: str) -> date:
        return datetime.strptime(value, "%d.%m.%Y").date()

class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones: list[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone):
        self.phones.append(Phone(phone))

    def change_phone(self, old, new):
        for i, p in enumerate(self.phones):
            if p.value == old:
                self.phones[i] = Phone(new)
                return
        raise ValueError("Старий номер не знайдено.")

    def add_birthday(self, birthday_str):
        if self.birthday is not None:
            raise ValueError("День народження вже додано.")
        self.birthday = Birthday(birthday_str)

    def __str__(self):
        phones = ", ".join(p.value for p in self.phones) if self.phones else "—"
        birthday = self.birthday.value if self.birthday else "Немає"
        return f"{self.name.value}: {phones}; День народження: {birthday}"

class AddressBook(UserDict):
    def add_record(self, record: Record):
        self.data[record.name.value] = record

    def find(self, name) -> Optional[Record]:
        return self.data.get(name)

    def get_upcoming_birthdays(self):
        today = date.today()
        upcoming = []
        for record in self.data.values():
            if record.birthday:
                bday_date = Birthday.to_date(record.birthday.value).replace(year=today.year)
                if bday_date < today:
                    bday_date = bday_date.replace(year=today.year + 1)
                delta = (bday_date - today).days
                if 0 <= delta <= 7:
                    if bday_date.weekday() == 5:
                        bday_date += timedelta(days=2)
                    elif bday_date.weekday() == 6:
                        bday_date += timedelta(days=1)
                    upcoming.append({
                        "name": record.name.value,
                        "birthday": bday_date.strftime("%d.%m.%Y")
                    })
        return upcoming

class UserView(ABC):
    """Абстрактний базовий клас представлень (UI)."""

    @abstractmethod
    def show_greeting(self) -> None: ...
    @abstractmethod
    def show_prompt(self) -> str: ...
    @abstractmethod
    def show_message(self, text: str) -> None: ...
    @abstractmethod
    def show_contact(self, record: Record) -> None: ...
    @abstractmethod
    def show_contacts(self, records: Iterable[Record]) -> None: ...
    @abstractmethod
    def show_birthdays(self, upcoming: list[dict]) -> None: ...
    @abstractmethod
    def show_help(self) -> None: ...

class ConsoleView(UserView):
    """Консольна реалізація представлення."""

    def show_greeting(self) -> None:
        print("Вітаю у помічнику! Наберіть 'help' для списку команд.")

    def show_prompt(self) -> str:
        return input("Введіть команду: ").strip()

    def show_message(self, text: str) -> None:
        print(text)

    def show_contact(self, record: Record) -> None:
        print("—" * 50)
        print(f"Ім'я: {record.name.value}")
        phones = ", ".join(p.value for p in record.phones) if record.phones else "—"
        print(f"Телефони: {phones}")
        print(f"День народження: {record.birthday.value if record.birthday else 'Немає'}")
        print("—" * 50)

    def show_contacts(self, records: Iterable[Record]) -> None:
        records = list(records)
        if not records:
            print("Адресна книга порожня.")
            return
        print(f"Усього контактів: {len(records)}")
        for rec in records:
            self.show_contact(rec)

    def show_birthdays(self, upcoming: list[dict]) -> None:
        if not upcoming:
            print("Немає днів народження цього тижня.")
            return
        print("Найближчі дні народження (з перенесенням на понеділок, якщо вихідні):")
        for item in upcoming:
            print(f"- {item['name']}: {item['birthday']}")

    def show_help(self) -> None:
        print(
            "Доступні команди:\n"
            "  привіт | hello                  — привітання\n"
            "  додати <ім'я> <телефон>         — додати контакт або номер\n"
            "  змінити <ім'я> <старий> <новий> — змінити номер\n"
            "  телефон <ім'я>                  — показати телефони контакту\n"
            "  всі                              — показати всі контакти (картками)\n"
            "  додати-дн <ім'я> <ДД.ММ.РРРР>   — додати день народження\n"
            "  показати-дн <ім'я>              — показати день народження контакту\n"
            "  дні-народження                   — показати найближчі (на тиждень)\n"
            "  зберегти | save                  — зберегти книгу\n"
            "  help                             — показати цю підказку\n"
            "  закрити | вийти | close | exit   — вихід"
        )


def input_error(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AttributeError:
            return "Помилка: Контакт не знайдено."
        except IndexError:
            return "Помилка: Недостатньо аргументів."
        except KeyError:
            return "Помилка: Ключ не знайдено."
        except TypeError as e:
            return f"Помилка: {e}"
        except ValueError as e:
            return f"Помилка: {e}"
    return wrapper


def parse_input(user_input):
    parts = user_input.strip().split()
    command = parts[0].lower() if parts else ""
    args = parts[1:]
    return command, args


@input_error
def add_contact(args, book: AddressBook):
    name, phone, *_ = args
    record = book.find(name)
    message = "Контакт оновлено."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Контакт додано."
    record.add_phone(phone)
    return message  

@input_error
def change_contact(args, book: AddressBook):
    name, old, new = args
    record = book.find(name)
    record.change_phone(old, new)
    return "Номер змінено." 

@input_error
def get_phones(args, book: AddressBook):
    name = args[0]
    record = book.find(name)
    if not record or not record.phones:
        return "У цього контакту немає номерів."
    return ", ".join(p.value for p in record.phones)  

@input_error
def show_all(book: AddressBook):
    return list(book.data.values())

@input_error
def add_birthday(args, book: AddressBook):
    name, bday = args
    record = book.find(name)
    record.add_birthday(bday)
    return f"День народження для {name} додано."

@input_error
def show_birthday(args, book: AddressBook):
    name = args[0]
    record = book.find(name)
    if record and record.birthday:
        return f"День народження {name}: {record.birthday.value}"
    raise ValueError("День народження не знайдено.")

@input_error
def birthdays(args, book: AddressBook):
    return book.get_upcoming_birthdays()

@input_error
def save_command(args, book: AddressBook):
    save_data(book)
    return "Адресну книгу збережено."

def main():
    book = load_data()
    view: UserView = ConsoleView()  

    view.show_greeting()
    try:
        while True:
            user_input = view.show_prompt()
            command, args = parse_input(user_input)

            if command in ["закрити", "вийти", "close", "exit"]:
                view.show_message("До побачення!")
                break

            elif command in ["привіт", "hello"]:
                view.show_message("Чим можу допомогти?")

            elif command == "help":
                view.show_help()

            elif command == "додати":
                result = add_contact(args, book)
                view.show_message(result)

            elif command == "змінити":
                result = change_contact(args, book)
                view.show_message(result)

            elif command == "телефон":
                result = get_phones(args, book)
                view.show_message(result)

            elif command == "всі":
                result = show_all(book)
                if isinstance(result, str):
                    view.show_message(result)
                else:
                    view.show_contacts(result)

            elif command == "додати-дн":
                result = add_birthday(args, book)
                view.show_message(result)

            elif command == "показати-дн":
                result = show_birthday(args, book)
                view.show_message(result)

            elif command == "дні-народження":
                result = birthdays(args, book)
                if isinstance(result, str):
                    view.show_message(result)
                else:
                    view.show_birthdays(result)

            elif command in ["зберегти", "save"]:
                result = save_command(args, book)
                view.show_message(result)

            else:
                view.show_message("Невідома команда. Введіть 'help' для списку команд.")
    except KeyboardInterrupt:
        view.show_message("\nЗавершення роботи...")
    finally:
        save_data(book)

if __name__ == "__main__":
    main()
