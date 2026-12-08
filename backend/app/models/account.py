from enum import Enum


class Role(str, Enum):
    PARENT = "parent"
    STUDENT = "student"
    ADMINISTRATOR = "administrator"
