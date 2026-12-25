from enum import Enum
from typing import Any

class tokentype(Enum):
    # Special Tokens
    EOF = "EOF"
    ILLEGAL = "ILLEGAL"

    #Data types
    IDENT = "IDENT"
    INT = "INT"
    FLOAT = "FLOAT"
    STRING = "STRING"

    #Arithemetic symbols
    PLUS = "PLUS"
    MINUS = "MINUS"
    ASTERISK = "ASTERISK"
    SLASH = "SLASH"
    POW = "POW"
    MODULUS = "MODULUS"
    
    #assigment symbols

    EQ = "EQ"
    PLUS_EQ = "PLUS_EQ"
    MINUS_EQ = "MINUS_EQ"
    MUL_EQ = "MUL_EQ"
    DIV_EQ = "DIV_EQ"
    AND = "AND"
    OR = "OR"
    
    Lt = '<'
    GT = '>'
    EQ_EQ = '=='
    NOT_EQ = '!='
    LT_EQ = '<='
    GT_EQ = '>=' 
    COMMENT = "COMMENT"
    
    #SYMBOLS
    COLON = "COLON"
    COMMA = "COMMA"    
    SEMICOLON = "SEMICOLON"
    ARROW = "ARROW"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    LBRACE = "Lbrace"
    RBRACE = "Rbrace"
    BANG = "BANG"
    LBRACKET = "LBRACKET" 
    RBRACKET = "RBRACKET"

    PLUS_PLUS = "PLUS_PLUS"
    MINUS_MINUS = "MINUS_MINUS"
    
    # Keywords (token names follow unistack's language vocabulary)
    LOCAL = "LOCAL"
    DEF_KW = "DEF"
    EXPORT = "EXPORT"
    RETURN = "RETURN"
    IF = "IF"
    ELSE = "ELSE"
    TRUE = "TRUE"
    FALSE = "FALSE"
    NULL = "NULL"
    WHILE = "WHILE"
    CONTINUE = "CONTINUE"
    BREAK = "BREAK"
    FOR = "FOR"
    IN = "IN"
    TRY = "TRY"
    CATCH = "CATCH"
    IMPORT = "IMPORT"
    EXTERN = "EXTERN"
    ARRAY = "ARRAY"
    LEN = "LEN"
    TYPE_KW = "TYPE_KW"
    STRUCT = "STRUCT"
    DOT = "DOT"

    #Typing
    TYPE = "TYPE"   

class Token:
    def __init__(self, type: tokentype, literal: Any, line_no: int, position: int):
        self.type = type
        self.literal = literal
        self.line_no = line_no
        self.position = position
    
    def __str__(self) -> str:
        return f"Token(type={self.type} : {self.literal}:{self.line_no} : position {self.position})"
    
    def __repr__(self) -> str:
        return str(self)
    
KEYWORDS: dict[str, tokentype] = {
    "local":    tokentype.LOCAL,
    "متغير":   tokentype.LOCAL,
    "محلي":    tokentype.LOCAL,
    "def":      tokentype.DEF_KW,
    "دالة":    tokentype.DEF_KW,
    "export":   tokentype.EXPORT,
    "صدّر":    tokentype.EXPORT,
    "صدر":     tokentype.EXPORT,
    "return":   tokentype.RETURN,
    "ارجع":    tokentype.RETURN,
    "أرجع":    tokentype.RETURN,
    "if":       tokentype.IF,
    "اذا":     tokentype.IF,
    "إذا":     tokentype.IF,
    "elif":     tokentype.ELSE,
    "else":     tokentype.ELSE,
    "وإلا":    tokentype.ELSE,
    "وإلا_إذا": tokentype.ELSE,
    "true":     tokentype.TRUE,
    "صحيح":    tokentype.TRUE,
    "false":    tokentype.FALSE,
    "خطأ":     tokentype.FALSE,
    "null":     tokentype.NULL,
    "nullptr":  tokentype.NULL,
    "لاشيء":   tokentype.NULL,
    "لا_شيء":  tokentype.NULL,
    "while":    tokentype.WHILE,
    "طالما":   tokentype.WHILE,
    "continue": tokentype.CONTINUE,
    "استمر":   tokentype.CONTINUE,
    "break":    tokentype.BREAK,
    "اكسر":    tokentype.BREAK,
    "توقف":    tokentype.BREAK,
    "for":      tokentype.FOR,
    "لكل":     tokentype.FOR,
    "in":       tokentype.IN,
    "في":      tokentype.IN,
    "try":      tokentype.TRY,
    "حاول":    tokentype.TRY,
    "catch":    tokentype.CATCH,
    "التقط":   tokentype.CATCH,
    "import":   tokentype.IMPORT,
    "استورد":  tokentype.IMPORT,
    "extern":    tokentype.EXTERN,
    "خارجي":   tokentype.EXTERN,
    "ARRAY":     tokentype.ARRAY,
    "len":      tokentype.LEN,
    "طول":     tokentype.LEN,
    "type":     tokentype.TYPE_KW,
    "نوع":     tokentype.TYPE_KW,
    "struct":   tokentype.STRUCT,
    "هيكل":    tokentype.STRUCT,
}

TYPE_KEYWORD: list[str] = [
    "int", "float", "str", "bool", "void", "list", "array",
    "number", "string", "boolean", "table", "file", "FILE",
    "i8", "i32", "i64", "f32", "f64", "pointer", "cstring", "value", "map", "object",
    "callback", "function", "result", "Result",
    "عدد", "عشري", "نص", "منطقي", "فارغ", "قائمة",
    "عدد8", "عدد32", "عدد64", "عشري32", "عشري64", "مؤشر", "مؤشر_نصي",
    "رقم", "سلسلة", "جدول", "ملف", "مصفوفة", "خريطة", "كائن", "قيمة", "دالة_استدعاء",
    "نتيجة",
]

BUILTIN_ALIASES: dict[str, str] = {
    "اطبع": "print",
    "أطبع": "print",
    "نظام": "system",
    "نسق": "sprint",
    "احجز": "malloc",
    "خصص": "alloc",
    "حرر": "free",
    "افتح_ملف": "fopen",
    "اغلق_ملف": "fclose",
    "اكتب_نص": "fputs",
    "اقرأ_بايت": "fgetc",
    "اكتب_بايت": "fputc",
    "مرجع": "ref",
    "عنوان": "address",
    "فك_مرجع": "deref",
    "هل_فارغ": "is_null",
    "دمج": "concat",
    "قص": "slice",
    "ابحث": "find",
    "حرف_عند": "char_at",
    "بايت_عند": "byte_at",
    "طول_يوتي": "utf8_length",
    "طول_النص": "utf8_length",
    "اقرأ_ملف": "read_file",
    "حول_لنص": "to_string",
    "نوع_القيمة": "type_of",
    "أصغر": "min",
    "أكبر": "max",
    "مطلق": "abs",
    "قرب": "round",
    "أرضية": "floor",
    "سقف": "ceil",
    "قائمة_جديدة": "list_new",
    "ادفع": "push",
    "اسحب": "pop",
    "اجلب": "get",
    "ضع": "set",
    "طول_قائمة": "list_length",
    "خريطة_جديدة": "map_new",
    "ضع_قيمة": "map_set",
    "اجلب_قيمة": "map_get",
    "تحتوي": "map_has",
    "كائن_جديد": "object_new",
    "ضع_خاصية": "object_set",
    "اجلب_خاصية": "object_get",
    "اربط_ابن": "object_add_child",
    "اربط_أب": "object_set_parent",
    "ترميز_جيسون": "json_encode",
    "فك_ترميز_جيسون": "json_decode",
    "نجاح": "result_ok",
    "فشل": "result_err",
    "هل_نجح": "is_ok",
    "استخرج": "unwrap",
}

TYPE_ALIASES: dict[str, str] = {
    "عدد": "int",
    "عشري": "float",
    "نص": "str",
    "منطقي": "bool",
    "فارغ": "void",
    "قائمة": "list",
    "خريطة": "map",
    "كائن": "object",
    "قيمة": "value",
    "دالة_استدعاء": "callback",
    "نتيجة": "result",
    "خريطة": "map",
    "كائن": "object",
    "قيمة": "value",
    "دالة_استدعاء": "callback",
    "رقم": "number",
    "سلسلة": "string",
    "جدول": "table",
    "ملف": "file",
    "مصفوفة": "array",
    "عدد8": "i8",
    "عدد32": "i32",
    "عدد64": "i64",
    "عشري32": "f32",
    "عشري64": "f64",
    "مؤشر": "pointer",
    "مؤشر_نصي": "cstring",
}

def lookup_indent(ident: str) -> tokentype:
    keyword = KEYWORDS.get(ident)
    if keyword is not None:
        return keyword

    if ident in TYPE_KEYWORD:
        return tokentype.TYPE

    return tokentype.IDENT
