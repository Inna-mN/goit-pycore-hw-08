from collections import UserDict
from datetime import datetime, timedelta
import re
import pickle

#---------------------  SAVE/LOAD DATA TO/FROM FILE ---------------------

def save_data(book, filename="addressbook.pkl"):
    """Зберігає AddressBook у файл."""
    with open(filename, "wb") as f:
        pickle.dump(book, f)

def load_data(filename="addressbook.pkl"):
    """Завантажує AddressBook з файлу або створює нову."""
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()
    
# --------------------- DECORATOR ---------------------

def input_error(func):
    """Декоратор для обробки помилок користувача."""
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e)
        except KeyError:
            return "No such contact found."
        except IndexError:
            return "Enter correct arguments."
    return inner


# --------------------- FIELD CLASSES ---------------------

class Field:
    """Базовий клас для полів запису."""
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    """Клас для зберігання імені контакту."""
    def __init__(self, value):
        if not value.strip():
            raise ValueError("Name cannot be empty")
        super().__init__(value)


class Phone(Field):
    """Клас для зберігання номера телефону з валідацією."""
    def __init__(self, value):
        if not re.fullmatch(r"\d{10}", value):
            raise ValueError("Phone number must have exactly 10 digits.")
        super().__init__(value)


class Birthday(Field):
    """Клас для зберігання дня народження з валідацією."""
    def __init__(self, value):
        try:
            self.value = datetime.strptime(value, "%d.%m.%Y").date()
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")


# --------------------- RECORD CLASS ---------------------

class Record:
    """Клас для зберігання інформації про контакт (ім’я + телефони + день народження)."""
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        """Додає новий номер телефону."""
        self.phones.append(Phone(phone))

    def remove_phone(self, phone):
        """Видаляє номер телефону зі списку."""
        for p in self.phones:
            if p.value == phone:
                self.phones.remove(p)
                return True
        raise ValueError("Phone not found.")

    def edit_phone(self, old_phone, new_phone):
        """Редагує номер телефону."""
        for p in self.phones:
            if p.value == old_phone:
                p.value = Phone(new_phone).value
                return True
        raise ValueError("Old phone not found.")

    def find_phone(self, phone):
        """Пошук телефону у записі."""
        for p in self.phones:
            if p.value == phone:
                return p
        return None

    def add_birthday(self, birthday):
        """Додає день народження до контакту."""
        self.birthday = Birthday(birthday)

    def __str__(self):
        phones_str = "; ".join(p.value for p in self.phones)
        bday_str = f", birthday: {self.birthday.value.strftime('%d.%m.%Y')}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phones_str}{bday_str}"


# --------------------- ADDRESSBOOK CLASS ---------------------

class AddressBook(UserDict):
    """Клас для зберігання та управління записами контактів."""
    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        """Знаходить запис за іменем."""
        return self.data.get(name)  # повертаємо None, якщо не знайдено

    def delete(self, name):
        """Видаляє запис за іменем."""
        if name in self.data:
            del self.data[name]
        else:
            raise KeyError("Record not found.")

    def get_upcoming_birthdays(self):
        """Повертає користувачів, яких треба привітати протягом наступного тижня."""
        today = datetime.today().date()
        upcoming_birthdays = []

        for record in self.data.values():
            if not record.birthday:
                continue

            birthday = record.birthday.value
            birthday_this_year = birthday.replace(year=today.year)

            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(year=today.year + 1)

            days_until_birthday = (birthday_this_year - today).days

            if 0 <= days_until_birthday <= 7:
                congratulation_date = birthday_this_year
                if congratulation_date.weekday() == 5:
                    congratulation_date += timedelta(days=2)
                elif congratulation_date.weekday() == 6:
                    congratulation_date += timedelta(days=1)

                upcoming_birthdays.append({
                    "name": record.name.value,
                    "congratulation_date": congratulation_date.strftime("%d.%m.%Y")
                })

        return upcoming_birthdays


# --------------------- HANDLER FUNCTIONS ---------------------

@input_error
def add_contact(args, book: AddressBook):
    if not args:
        raise ValueError("Enter name and phone. Usage: add <name> <phone>")
    
    name = args[0]
    phone = args[1] if len(args) > 1 else None
    record = book.find(name)

    if record is None and phone is None:
        raise ValueError("Phone number is required for a new contact.")
    
    if phone:
        Phone(phone)

    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_phone(args, book: AddressBook):
    name, old_phone, new_phone = args
    record = book.find(name)
    if not record:
        return "Contact not found."
    record.edit_phone(old_phone, new_phone)
    return "Phone number updated."


@input_error
def show_phones(args, book: AddressBook):
    name = args[0]
    record = book.find(name)
    if not record:
        return "Contact not found."
    return "; ".join(p.value for p in record.phones)


def show_all(args, book: AddressBook):
    if not book.data:
        return "No contacts found."
    result = []
    for record in book.data.values():
        result.append(str(record))
    return "\n".join(result)


@input_error
def add_birthday(args, book: AddressBook):
    name, birthday = args
    record = book.find(name)
    if not record:
        return "Contact not found."
    record.add_birthday(birthday)
    return f"Birthday added for {name}."


@input_error
def show_birthday(args, book: AddressBook):
    name = args[0]
    record = book.find(name)
    if not record:
        return "Contact not found."
    if not record.birthday:
        return f"{name} has no birthday set."
    return record.birthday.value.strftime("%d.%m.%Y")


@input_error
def birthdays(args, book: AddressBook):
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No birthdays this week."
    return "\n".join([f"{b['name']} -> {b['congratulation_date']}" for b in upcoming])


# --------------------- PARSER ---------------------

def parse_input(user_input: str):
    parts = user_input.strip().split()
    command = parts[0].lower() if parts else ""
    args = parts[1:]
    return command, args


# --------------------- MAIN BOT LOOP ---------------------

def main():
    #book = AddressBook()
    book = load_data()  # завантажуємо збережені дані, якщо є
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            save_data(book)  # зберігаємо перед виходом
            print("Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_phone(args, book))

        elif command == "phone":
            print(show_phones(args, book))

        elif command == "all":
            print(show_all(args, book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()

# add John 1234567890
# add John 0987654321
# add Polly 1111111111
# add
# add Test
# add Test 12345678998765432
# add John
# change John 0987654321
# change John 0987654321 1111111111
# phone John
# all
# add-birthday John 10.11.1990
# add-birthday Polly 11.12.1999
# add-birthday Test 11.12.1999
# add-birthday Polly 121.12.1999
# show-birthday John
# birthdays
# test
# hello
# close

# After restart
# all

# After restart
# add Simon 0987654321
# all